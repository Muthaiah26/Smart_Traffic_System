"""
RL Signal Controller Service
----------------------------
Loads the trained PPO traffic signal model and VecNormalize once at service startup.
Exposes decide(tl_id, observation) -> (target_phase, confidence, value_estimate)
with automatic fallback to AI ADAPTIVE mode if unavailable.
"""

import os
import pickle
import numpy as np

from rl.config import MODEL_PATH, VEC_NORM_PATH, RLConfig
from rl.observation import build_observation, build_action_mask, get_tl_green_phases


class RLSignalController:
    """
    Inference controller for PPO adaptive traffic light control.
    Thread-safe and failsafe: if model is missing or encounters any exception,
    sets fallback_active=True and returns None to allow seamless AI ADAPTIVE handover.
    """

    def __init__(self, model_path=MODEL_PATH, vec_norm_path=VEC_NORM_PATH):
        self.model_path = model_path
        self.vec_norm_path = vec_norm_path
        self.model = None
        self.vec_normalize = None
        self._obs_mean = None
        self._obs_var = None
        self._obs_eps = 1e-8
        self._clip_obs = 10.0
        self.is_loaded = False
        self.fallback_active = False
        self._load_model()

    def _load_model(self):
        """Loads Stable-Baselines3 PPO model and optional VecNormalize stats if available on disk."""
        if not os.path.exists(self.model_path):
            print(f"[RLSignalController] Notice: Model file not found at {self.model_path}. Fallback active.")
            self.fallback_active = True
            return

        try:
            from stable_baselines3 import PPO
            self.model = PPO.load(self.model_path, device="cpu")

            if self.vec_norm_path and os.path.exists(self.vec_norm_path):
                try:
                    with open(self.vec_norm_path, "rb") as f:
                        vec_norm = pickle.load(f)
                    obs_rms = getattr(vec_norm, "obs_rms", None)
                    if obs_rms is not None:
                        self._obs_mean = np.asarray(obs_rms.mean, dtype=np.float32)
                        self._obs_var = np.asarray(obs_rms.var, dtype=np.float32)
                        self._obs_eps = float(getattr(vec_norm, "epsilon", 1e-8))
                        self._clip_obs = float(getattr(vec_norm, "clip_obs", 10.0))
                        self.vec_normalize = vec_norm
                        print(f"[RLSignalController] Loaded VecNormalize stats from {self.vec_norm_path}")
                except Exception as vn_exc:
                    print(f"[RLSignalController] Warning loading VecNormalize ({vn_exc}); using raw observations.")

            self.is_loaded = True
            self.fallback_active = False
            print(f"[RLSignalController] Successfully loaded PPO signal policy from {self.model_path}")
        except Exception as exc:
            print(f"[RLSignalController] Error loading model ({exc}). Handing over to AI ADAPTIVE.")
            self.model = None
            self.is_loaded = False
            self.fallback_active = True

    def _normalize_obs(self, obs):
        if self._obs_mean is None or self._obs_var is None:
            return obs
        normed = (obs - self._obs_mean) / np.sqrt(self._obs_var + self._obs_eps)
        return np.clip(normed, -self._clip_obs, self._clip_obs).astype(np.float32)

    def decide(self, tl_id, traci_conn, time_in_phase=0.0, rain_factor=0.0,
               emergency_present=False, is_clearing=False):
        """
        Infers next target green phase.
        Returns: (target_phase, confidence, value_estimate, fallback_active)
        """
        if not self.is_loaded or self.model is None:
            return (None, 0.0, 0.0, True)

        try:
            obs = build_observation(
                tl_id, traci_conn, time_in_phase=time_in_phase,
                rain_factor=rain_factor, emergency_present=emergency_present,
                is_clearing=is_clearing
            )
            norm_obs = self._normalize_obs(obs)
            mask = build_action_mask(
                tl_id, traci_conn, time_in_phase, is_clearing=is_clearing
            )

            # Predict action using PPO policy & extract real action probability + value estimate
            action, _ = self.model.predict(norm_obs, deterministic=True)
            action = int(action)

            confidence = 0.85
            value_est = 0.0
            try:
                import torch
                with torch.no_grad():
                    obs_t, _ = self.model.policy.obs_to_tensor(norm_obs)
                    dist = self.model.policy.get_distribution(obs_t)
                    probs = dist.distribution.probs.squeeze(0).cpu().numpy()
                    vals = self.model.policy.predict_values(obs_t)
                    value_est = float(vals.squeeze().item())

                    if not mask[action]:
                        masked_probs = np.where(mask, probs, -1.0)
                        action = int(np.argmax(masked_probs)) if np.any(mask) else 0
                    confidence = float(probs[action]) if 0 <= action < len(probs) else 0.5
            except Exception:
                if not mask[action]:
                    valid_actions = np.where(mask)[0]
                    action = int(valid_actions[0]) if len(valid_actions) > 0 else 0

            return (action, round(confidence, 4), round(value_est, 4), False)

        except Exception as exc:
            print(f"[RLSignalController] Decision exception for {tl_id}: {exc}. Triggering fallback.")
            return (None, 0.0, 0.0, True)
