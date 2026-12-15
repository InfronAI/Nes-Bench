"""Replay a submitted NES controller and score its game-specific objective."""

import argparse
import json
import subprocess
from os.path import lexists
from pathlib import Path

from nes import Episode, SUBMISSION, load_scenario, read_actions
from policy import Policy, PolicyError
from scoring import VERSION, score

FPS = 60


def replay(scenario, decide, video=None):
    trace = []
    failure = {}
    if video is not None:
        command = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
            "-pixel_format", "rgb24", "-video_size", "256x240", "-framerate", str(FPS),
            "-i", "pipe:0", "-c:v", "libx264", "-preset", "ultrafast", "-threads", "1",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            def capture(_frame, image):
                encoder.stdin.write(image.tobytes())

            state, trace, failure = _run_episode(scenario, decide, on_frame=capture, overlay=True)
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("ffmpeg failed to encode the replay")
    else:
        state, trace, failure = _run_episode(scenario, decide)
    outcome = state["outcome"] or "actions_exhausted"
    return {**state, "outcome": outcome, **failure}, trace


def _run_episode(scenario, decide, *, on_frame=None, overlay=False):
    trace = []
    failure = {}
    with Episode(scenario, on_frame=on_frame, overlay=overlay) as game:
        start_x = game.state.get("x")
        try:
            while not game.reason:
                decision = decide(game.image, game.state)
                if decision is None:
                    break
                action, hold = decision
                start = game.frame
                game.step(action, hold)
                trace.append({"action": action, "start": start, "end": game.frame})
        except PolicyError as error:
            failure = {"outcome": "policy_error", "detail": f"frame {game.frame}: {error}"}
        result = game.state
    if start_x is not None:
        result = {**result, "start_x": start_x}
    return result, trace, failure


def _episode_scenarios(scenario):
    overrides = scenario.get("eval_episodes")
    if not overrides:
        return [scenario]
    base = {k: v for k, v in scenario.items() if k != "eval_episodes"}
    return [{**base, **item} for item in overrides]


def verify(scenario, submission, output, policy=None):
    output.mkdir(parents=True, exist_ok=True)
    policy = policy or submission.with_name("policy.js")
    summary = {
        "schema_version": 1, "game": scenario["game"], "case": scenario["case"],
        "seed": scenario["seed"], "frame_budget": scenario["frame_budget"],
    }
    try:
        if lexists(policy):
            if lexists(submission):
                raise ValueError("submit exactly one of actions.json or policy.js")
            summary["submission_type"] = "policy"
            first_policy = Policy(policy)

            def make_decider(index):
                return first_policy.decide if index == 0 else Policy(policy).decide
        else:
            submitted_actions = read_actions(submission, scenario["frame_budget"])
            summary["submission_type"] = "actions"

            def make_decider(_index):
                actions = iter(submitted_actions)

                def decide(_rgb, _state):
                    return next(actions, None)

                return decide
    except FileNotFoundError:
        summary["outcome"] = "missing_submission"
        summary.setdefault("passed", False)
        reward, breakdown = score(scenario, summary)
    except (ValueError, OSError) as error:
        summary.update(outcome="invalid_submission", detail=str(error), passed=False)
        reward, breakdown = score(scenario, summary)
    else:
        episode_scenarios = _episode_scenarios(scenario)
        episode_results = []
        primary_state = None
        primary_trace = []
        for index, ep_scenario in enumerate(episode_scenarios):
            video = output / "replay.mp4" if index == 0 else None
            state, trace = replay(ep_scenario, make_decider(index), video)
            ep_passed = state["outcome"] == "cleared"
            ep_reward, ep_breakdown = score(ep_scenario, state)
            if index == 0:
                primary_state = state
                primary_trace = trace
            episode_results.append({
                "seed": ep_scenario["seed"],
                "start_delay": ep_scenario.get("start_delay", 0),
                "frame": state.get("frame", 0),
                "outcome": state["outcome"],
                "passed": ep_passed,
                "progress": round(float(state.get("progress", 0.0)), 6),
                "reward": ep_reward,
                "reward_components": ep_breakdown,
            })

        metrics = {k: v for k, v in primary_state.items()
                   if k not in {"frame", "outcome", "done", "progress", "start_x"}}
        if len(episode_results) == 1:
            passed = episode_results[0]["passed"]
            reward = episode_results[0]["reward"]
            breakdown = episode_results[0]["reward_components"]
            progress = primary_state.get("progress", 0.0)
        else:
            count = len(episode_results)
            passed = all(ep["passed"] for ep in episode_results)
            reward = round(sum(ep["reward"] for ep in episode_results) / count, 6)
            keys = episode_results[0]["reward_components"].keys()
            breakdown = {
                key: round(sum(ep["reward_components"][key] for ep in episode_results) / count, 6)
                for key in keys
            }
            progress = round(sum(ep["progress"] for ep in episode_results) / count, 6)
            pass_rate = round(sum(1 for ep in episode_results if ep["passed"]) / count, 6)
            summary.update(
                evaluation_mode="mean_reward",
                episode_count=count,
                pass_rate=pass_rate,
                episodes=episode_results,
            )
            metrics["episodes"] = count
            metrics["pass_rate"] = pass_rate

        summary.update(
            primary_state,
            outcome=primary_state["outcome"], passed=passed,
            progress=progress,
            replay_fps=FPS, frame_stride=1, controller_overlay=True,
            metrics=metrics,
        )
        if "detail" in primary_state:
            summary["detail"] = primary_state["detail"]
            summary["metrics"].pop("detail", None)
        (output / "trace.json").write_text(json.dumps(primary_trace, separators=(",", ":")) + "\n")
    summary.update(score_version=VERSION, reward_components=breakdown)
    (output / "summary.json").write_text(json.dumps(summary, allow_nan=False) + "\n")
    (output / "reward.txt").write_text(f"{reward:g}\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, default=SUBMISSION)
    parser.add_argument("--policy", type=Path, help="default: policy.js next to actions.json")
    parser.add_argument("--output", type=Path, default=Path("/logs/verifier"))
    args = parser.parse_args()
    verify(load_scenario(), args.submission, args.output,
           args.policy or args.submission.with_name("policy.js"))
