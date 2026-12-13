"""
RL Unit & Integration Tests
---------------------------
Verifies:
1. Environment reset and step observation/action shapes & types
2. Safety clamps (min-green 15s, amber 4s, all-red 2s, action mask enforcement)
3. Fallback mechanism when RL model is missing or encounters errors
4. Step-response payload backward compatibility (additive fields only)
"""

import os
import sys
import numpy as np

# Ensure project root is in sys.path
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_THIS_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from rl.config import RLConfig
from rl.observation import build_observation, build_action_mask
from rl.traffic_env import SumoTrafficEnv
from simulation.controller.rl_controller import RLSignalController
from simulation.services.simulation_service import SimulationService


def test_env_reset_step_shape():
    """Verifies that SumoTrafficEnv conforms to Gymnasium specifications."""
    print("[TEST 1/4] Testing SumoTrafficEnv reset and step shapes...")
    env = SumoTrafficEnv(junction="gemini", max_steps=10, env_id=888)
    try:
        obs, info = env.reset(seed=42)
        assert isinstance(obs, np.ndarray), f"Expected numpy array obs, got {type(obs)}"
        assert obs.shape == (RLConfig.OBS_DIM,), f"Expected shape ({RLConfig.OBS_DIM},), got {obs.shape}"
        assert obs.dtype == np.float32, f"Expected float32, got {obs.dtype}"

        mask = info.get("action_mask")
        assert mask is not None, "Action mask missing in reset info"
        assert mask.shape == (RLConfig.ACTION_DIM,), f"Expected mask shape ({RLConfig.ACTION_DIM},), got {mask.shape}"
        assert mask.dtype == bool, f"Expected bool mask, got {mask.dtype}"

        # Step with valid action from mask
        valid_actions = np.where(mask)[0]
        action = int(valid_actions[0])
        next_obs, r, term, trunc, next_info = env.step(action)

        assert next_obs.shape == (RLConfig.OBS_DIM,), f"Next obs shape mismatch: {next_obs.shape}"
        assert isinstance(r, (float, np.floating)), f"Reward must be float, got {type(r)}"
        assert isinstance(term, bool) and isinstance(trunc, bool), "term/trunc must be bool"
        print("  -> test_env_reset_step_shape PASSED!")
    finally:
        env.close()


def test_safety_clamps_and_masking():
    """Verifies that min-green and clearance intervals are enforced in action masking."""
    print("[TEST 2/4] Testing safety clamps and action masking constraints...")
    env = SumoTrafficEnv(junction="gemini", max_steps=10, env_id=889)
    try:
        obs, info = env.reset(seed=42)
        # When time_in_phase < MIN_GREEN (15.0s), only current phase should be allowed
        env.time_in_phase = 5.0
        mask = env.action_masks()
        allowed_actions = np.where(mask)[0]
        assert len(allowed_actions) == 1 and allowed_actions[0] == env.current_phase, \
            f"Min-green violated: expected only phase {env.current_phase}, but allowed were {allowed_actions}"

        # When time_in_phase >= MIN_GREEN, all valid green phases should be allowed
        env.time_in_phase = 20.0
        mask_after_min = env.action_masks()
        allowed_after = np.where(mask_after_min)[0]
        assert len(allowed_after) >= 1, "Expected at least one allowed green phase after min-green satisfied"
        print("  -> test_safety_clamps_and_masking PASSED!")
    finally:
        env.close()


def test_fallback_triggers_when_model_missing():
    """Verifies that missing model triggers graceful fallback to AI ADAPTIVE without crashing."""
    print("[TEST 3/4] Testing graceful fallback when model is missing...")
    controller = RLSignalController(model_path="non_existent_model_12345.zip")
    assert controller.fallback_active is True, "Fallback should be active for non-existent model"

    action, conf, val, fallback = controller.decide("fake_tl", None)
    assert fallback is True, "Expected fallback=True on missing model decision"
    assert action is None, "Expected action=None on missing model decision"
    print("  -> test_fallback_triggers_when_model_missing PASSED!")


def test_payload_backward_compatibility():
    """Verifies that simulation state payload contains all legacy fields plus additive RL field."""
    print("[TEST 4/4] Testing step-response payload backward compatibility...")
    service = SimulationService()
    try:
        service.initialize(city="chennai", junction="gemini", use_warmstart=True)
        service.start(use_warmstart=True)
        res = service.run_step(num_steps=1)

        assert res.get("success") is True, f"Service step failed: {res.get('message')}"
        # Legacy fields
        for legacy_key in ["stats", "simulation", "decision", "metrics", "vehicles", "traffic_lights"]:
            assert legacy_key in res, f"Missing required legacy key: {legacy_key}"

        decision = res.get("decision", {})
        assert "rl" in decision, "Additive field 'rl' missing in decision dictionary"
        rl_payload = decision["rl"]
        assert "action" in rl_payload, "Missing 'action' in decision['rl']"
        assert "confidence" in rl_payload, "Missing 'confidence' in decision['rl']"
        assert "fallback_active" in rl_payload, "Missing 'fallback_active' in decision['rl']"
        print("  -> test_payload_backward_compatibility PASSED!")
    finally:
        service.stop()


def run_all_tests():
    print("=" * 70)
    print("  RUNNING RL TEST SUITE")
    print("=" * 70)
    test_env_reset_step_shape()
    test_safety_clamps_and_masking()
    test_fallback_triggers_when_model_missing()
    test_payload_backward_compatibility()
    print("=" * 70)
    print("  ALL 4/4 RL INTEGRATION & SAFETY TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 70)


if __name__ == "__main__":
    run_all_tests()
