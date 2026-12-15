"""Run a submitted controller against RGB observations without host bindings."""

import json
from base64 import b64encode
from pathlib import Path
from time import process_time

import quickjs

from nes import ACTIONS, InvalidActions, read_submission, validate_hold

MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_MEMORY_BYTES = 64 * 1024 * 1024
STARTUP_SECONDS = 2.0
DECISION_SECONDS = 0.10
TOTAL_DECISION_SECONDS = 30.0

# Capture engine functions before loading the policy and send only primitives to
# the host. Policy code runs without Python callbacks, filesystem or network APIs.
LOAD_POLICY = """
((evaluate, decode, parse, stringify, isArray) => (source, maxActionLength) => {
    try {
        const decide = evaluate(source + "\\n;typeof decide === 'function' ? decide : null;");
        if (typeof decide !== "function") return null;
        return (rgb, state) => {
            try {
                const decision = decide(decode(rgb), parse(state));
                if (!isArray(decision) || decision.length !== 2) return null;
                const action = decision[0];
                const frames = decision[1];
                if (typeof action !== "string" || action.length > maxActionLength || typeof frames !== "number") {
                    return null;
                }
                return "[" + stringify(action) + "," + stringify(frames) + "]";
            } catch {
                return null;
            }
        };
    } catch {
        return null;
    }
})(eval, Uint8Array.fromBase64.bind(Uint8Array), JSON.parse, JSON.stringify, Array.isArray)
"""


class PolicyError(ValueError):
    pass


class Policy:
    """Stateful JavaScript inference for one episode. Create a new instance to reset."""

    def __init__(self, path):
        source = read_submission(Path(path), MAX_SOURCE_BYTES).decode("utf-8")
        self.context = quickjs.Context()
        self.context.set_memory_limit(MAX_MEMORY_BYTES)
        self.context.set_max_stack_size(512 * 1024)
        self.context.set_time_limit(STARTUP_SECONDS)
        try:
            self.call = self.context.eval(LOAD_POLICY)(source, max(map(len, ACTIONS)))
        except quickjs.JSException as error:
            raise PolicyError("policy initialization exceeded its resource limits") from error
        if self.call is None:
            raise PolicyError("policy.js must load and define a synchronous decide(rgb, state) function")
        self.remaining_seconds = TOTAL_DECISION_SECONDS

    def decide(self, rgb, state):
        if self.remaining_seconds <= 0:
            raise PolicyError("policy exceeded the episode inference CPU budget")
        self.context.set_time_limit(min(DECISION_SECONDS, self.remaining_seconds))
        pixels = b64encode(rgb.tobytes()).decode("ascii")
        started = process_time()
        try:
            response = self.call(pixels, json.dumps(state, separators=(",", ":")))
        except quickjs.JSException as error:
            raise PolicyError("policy decision exceeded its resource limits") from error
        finally:
            self.remaining_seconds -= process_time() - started
        if response is None:
            raise PolicyError("decide did not return [action, frames]")
        action, frames = json.loads(response)
        try:
            validate_hold(action, frames)
        except InvalidActions as error:
            raise PolicyError(str(error)) from error
        return action, frames
