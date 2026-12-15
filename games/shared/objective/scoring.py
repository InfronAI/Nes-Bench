"""Versioned reward for an objective-based NES episode."""

VERSION = "objective-v2"
WEIGHTS = {"completion": 0.50, "progress": 0.35, "efficiency": 0.15}
INVALID_OUTCOMES = {"missing_submission", "invalid_submission", "policy_error"}


def score(scenario, state):
    outcome = state["outcome"]
    if outcome in INVALID_OUTCOMES:
        return 0.0, dict.fromkeys(WEIGHTS, 0.0)
    passed = outcome == "cleared"
    start_delay = scenario.get("start_delay", 0)
    budget = max(1, scenario["frame_budget"])
    elapsed = max(1, state.get("frame", 0) - start_delay)
    progress = 1.0 if passed else min(1.0, max(0.0, float(state.get("progress", 0.0))))
    reference_frames = scenario.get("reference_frames")
    if passed:
        if reference_frames and reference_frames > start_delay:
            reference = max(1, reference_frames - start_delay)
            efficiency_factor = reference / (reference + elapsed)
        else:
            efficiency_factor = max(0.0, 1.0 - elapsed / budget)
    else:
        efficiency_factor = 0.0
    components = {
        "completion": WEIGHTS["completion"] if passed else 0.0,
        "progress": round(WEIGHTS["progress"] * progress, 6),
        "efficiency": round(WEIGHTS["efficiency"] * efficiency_factor, 6),
    }
    return round(sum(components.values()), 6), components
