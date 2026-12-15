"""Versioned reward for one final Mario episode."""

VERSION = "mario-weighted-v2"
WEIGHTS = {"completion": 0.50, "progress": 0.30, "efficiency": 0.15, "game_score": 0.05}
INVALID_OUTCOMES = {"missing_submission", "invalid_submission", "policy_error"}


def score(scenario, state):
    outcome = state["outcome"]
    if outcome in INVALID_OUTCOMES:
        return 0.0, dict.fromkeys(WEIGHTS, 0.0)
    reference_x = scenario.get("reference_x")
    reference_frames = scenario.get("reference_frames")
    if not reference_x or not reference_frames:
        raise ValueError("The verifier requires a positive distance and frame reference")

    cleared = outcome == "cleared"
    start_x = state["start_x"]
    distance = max(0, state["max_x"] - start_x)
    progress = 1.0 if cleared else min(1.0, distance / max(1, reference_x - start_x))

    start_delay = scenario.get("start_delay", 0)
    elapsed = max(1, state["frame"] - start_delay)
    reference = max(1, reference_frames - start_delay)
    game_score = max(0, state["score"])
    factors = {
        "completion": cleared,
        "progress": progress,
        "efficiency": reference / (reference + elapsed) if cleared else 0.0,
        "game_score": game_score / (game_score + 1000),
    }
    components = {key: round(weight * factors[key], 6) for key, weight in WEIGHTS.items()}
    return round(sum(components.values()), 6), components
