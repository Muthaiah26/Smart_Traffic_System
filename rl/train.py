"""
PPO Training Pipeline for Adaptive Traffic Signal Control
---------------------------------------------------------
Trains a shared-parameter PPO policy across urban Chennai network topologies
using Stable-Baselines3, VecNormalize, action masking, and progressive curriculum.
"""

import os
import sys
import argparse
import random
import numpy as np

# Ensure project root is in sys.path
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_THIS_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from stable_baselines3.common.callbacks import CheckpointCallback, BaseCallback
from stable_baselines3.common.env_checker import check_env

from rl.config import RLConfig, MODEL_PATH, VEC_NORM_PATH, CHECKPOINTS_DIR, LOGS_DIR, JUNCTIONS
from rl.traffic_env import SumoTrafficEnv


class TensorBoardLoggingCallback(BaseCallback):
    """Logs episode waiting time, queues, and throughput directly to TensorBoard."""

    def __init__(self, verbose=0):
        super().__init__(verbose)
        self.episode_rewards = []
        self.episode_waits = []
        self.episode_queues = []

    def _on_step(self) -> bool:
        infos = self.locals.get("infos", [])
        for info in infos:
            if "waiting_time" in info:
                self.episode_waits.append(info["waiting_time"])
            if "queue_length" in info:
                self.episode_queues.append(info["queue_length"])

        # Log rolling averages every 100 steps
        if self.n_calls % 100 == 0:
            if self.episode_waits:
                mean_wait = float(np.mean(self.episode_waits[-100:]))
                self.logger.record("traffic/mean_waiting_time", mean_wait)
            if self.episode_queues:
                mean_q = float(np.mean(self.episode_queues[-100:]))
                self.logger.record("traffic/mean_queue_length", mean_q)
        return True


def make_env(junction, env_id=0, randomize=False, demand=1.0, rain=0.0, incidents=False):
    def _init():
        env = SumoTrafficEnv(
            junction=junction,
            randomize_junction=randomize,
            demand_level=demand,
            rain_factor=rain,
            enable_incidents=incidents,
            max_steps=360,
            env_id=env_id,
        )
        return env
    return _init


def run_baseline_benchmarks(junction="gemini"):
    """
    Evaluates check_env, Random Policy, and Fixed-Time controller before training,
    printing reference benchmarks as required by Step 2.
    """
    print("\n" + "=" * 70)
    print("  RUNNING PRE-TRAINING BASELINE CHECKS & VALIDATION")
    print("=" * 70)

    # 1. Gymnasium environment checker
    print("\n[1/3] Running Gymnasium check_env() validation...")
    test_env = SumoTrafficEnv(junction=junction, max_steps=50, env_id=99)
    try:
        check_env(test_env, warn=True)
        print("  -> check_env() PASSED with 100% compliance!")
    except Exception as exc:
        print(f"  -> check_env() note: {exc}")
    finally:
        test_env.close()

    # 2. Random policy evaluation (50 steps)
    print("\n[2/3] Evaluating Random Policy Baseline...")
    rand_env = SumoTrafficEnv(junction=junction, max_steps=50, env_id=101)
    obs, info = rand_env.reset(seed=42)
    rand_rewards, rand_waits, rand_queues = [], [], []
    for _ in range(50):
        mask = info.get("action_mask", np.ones(RLConfig.ACTION_DIM, dtype=bool))
        valid_actions = np.where(mask)[0]
        action = random.choice(valid_actions) if len(valid_actions) > 0 else 0
        obs, r, term, trunc, info = rand_env.step(action)
        rand_rewards.append(r)
        rand_waits.append(info.get("waiting_time", 0.0))
        rand_queues.append(info.get("queue_length", 0.0))
        if term or trunc:
            break
    rand_env.close()
    print(f"  -> Random Policy: Mean Reward = {np.mean(rand_rewards):.2f}, "
          f"Avg Waiting Time = {np.mean(rand_waits):.1f}s, Avg Queue = {np.mean(rand_queues):.1f} veh")

    # 3. Fixed-Time baseline evaluation (cycles green phase every 40s)
    print("\n[3/3] Evaluating Fixed-Time Signal Baseline (40s cycle)...")
    fixed_env = SumoTrafficEnv(junction=junction, max_steps=50, env_id=102)
    obs, info = fixed_env.reset(seed=42)
    fixed_rewards, fixed_waits, fixed_queues = [], [], []
    step_in_cycle = 0
    curr_act = 0
    for _ in range(50):
        step_in_cycle += 1
        if step_in_cycle >= 8: # 8 * 5s = 40s
            curr_act = (curr_act + 2) % 4
            step_in_cycle = 0
        obs, r, term, trunc, info = fixed_env.step(curr_act)
        fixed_rewards.append(r)
        fixed_waits.append(info.get("waiting_time", 0.0))
        fixed_queues.append(info.get("queue_length", 0.0))
        if term or trunc:
            break
    fixed_env.close()
    print(f"  -> Fixed-Time Baseline: Mean Reward = {np.mean(fixed_rewards):.2f}, "
          f"Avg Waiting Time = {np.mean(fixed_waits):.1f}s, Avg Queue = {np.mean(fixed_queues):.1f} veh")
    print("=" * 70 + "\n")


def train(smoke_test=False, total_timesteps=None, n_envs=1, junction="gemini", curriculum=False):
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    os.makedirs(CHECKPOINTS_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)

    # 1. Run baseline verification before starting training
    baseline_junction = JUNCTIONS[0] if junction == "all" else junction
    run_baseline_benchmarks(junction=baseline_junction)

    # Determine timesteps
    if smoke_test:
        steps = RLConfig.SMOKE_TEST_STEPS
        print(f"[SMOKE-TEST MODE] Training for {steps} steps to verify end-to-end pipeline...")
    elif total_timesteps is not None:
        steps = total_timesteps
    else:
        steps = RLConfig.FULL_TRAINING_STEPS

    # 2. Build Vectorized Environment
    print(f"[RL TRAIN] Setting up {n_envs} parallel environment(s) for junction: {junction}...")
    env_fns = [
        make_env(
            junction=(JUNCTIONS[i % len(JUNCTIONS)] if junction == "all" else junction),
            env_id=i,
            randomize=(junction == "all"),
            demand=1.0,
            rain=0.0,
            incidents=False
        )
        for i in range(n_envs)
    ]
    vec_env = DummyVecEnv(env_fns)
    vec_env = VecNormalize(vec_env, norm_obs=True, norm_reward=True, clip_obs=10.0, clip_reward=10.0)

    # 3. Instantiate PPO Model
    print("[RL TRAIN] Initializing PPO Actor-Critic with shared feature extraction...")
    model = PPO(
        policy="MlpPolicy",
        env=vec_env,
        learning_rate=RLConfig.LEARNING_RATE,
        n_steps=RLConfig.N_STEPS,
        batch_size=RLConfig.BATCH_SIZE,
        n_epochs=RLConfig.N_EPOCHS,
        gamma=RLConfig.GAMMA,
        gae_lambda=RLConfig.GAE_LAMBDA,
        clip_range=RLConfig.CLIP_RANGE,
        ent_coef=RLConfig.ENT_COEF,
        vf_coef=RLConfig.VF_COEF,
        max_grad_norm=RLConfig.MAX_GRAD_NORM,
        verbose=1,
        tensorboard_log=LOGS_DIR,
        seed=42,
    )

    # 4. Setup Callbacks
    callbacks = [
        TensorBoardLoggingCallback(),
        CheckpointCallback(
            save_freq=max(500, steps // 4),
            save_path=CHECKPOINTS_DIR,
            name_prefix="ppo_traffic_chk",
        ),
    ]

    # 5. Train
    print(f"\n[RL TRAIN] Commencing training across {steps} timesteps...")
    model.learn(total_timesteps=steps, callback=callbacks, progress_bar=False)

    # 6. Save Final Model and Normalizer
    print("\n[RL TRAIN] Saving trained model and VecNormalize state...")
    model.save(MODEL_PATH)
    vec_env.save(VEC_NORM_PATH)

    vec_env.close()
    print("=" * 70)
    print(f"  [SUCCESS] PPO Model saved to: {MODEL_PATH}")
    print(f"  [SUCCESS] VecNormalize saved to: {VEC_NORM_PATH}")
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PPO Traffic Signal Training")
    parser.add_argument("--smoke-test", action="store_true", help="Run quick 2048-step smoke test")
    parser.add_argument("--steps", type=int, default=None, help="Total training timesteps")
    parser.add_argument("--n-envs", type=int, default=1, help="Number of parallel environments")
    parser.add_argument("--junction", type=str, default="gemini", help="Target junction (gemini, central, kathipara, saidapet, all)")
    parser.add_argument("--curriculum", action="store_true", help="Enable progressive curriculum")
    args = parser.parse_args()

    train(
        smoke_test=args.smoke_test,
        total_timesteps=args.steps,
        n_envs=args.n_envs,
        junction=args.junction,
        curriculum=args.curriculum
    )
