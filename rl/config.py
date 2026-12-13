"""
RL Hyperparameters, Paths, and Scenario Configuration
------------------------------------------------------
Central source of truth for RL training, evaluation, observation shapes,
and safety constraints.
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
MODELS_RL_DIR = os.path.join(MODELS_DIR, "rl")

MODEL_PATH = os.path.join(MODELS_RL_DIR, "ppo_traffic.zip")
VEC_NORM_PATH = os.path.join(MODELS_RL_DIR, "vecnormalize.pkl")
CHECKPOINTS_DIR = os.path.join(MODELS_RL_DIR, "checkpoints")
LOGS_DIR = os.path.join(BASE_DIR, "outputs", "rl_tensorboard")

OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
BENCHMARK_RESULTS_PATH = os.path.join(OUTPUTS_DIR, "benchmark_results.csv")
BENCHMARK_PLOTS_DIR = os.path.join(OUTPUTS_DIR, "benchmark_plots")

NETWORKS_BASE_DIR = os.path.join(BASE_DIR, "simulation", "networks", "chennai")
JUNCTIONS = ["gemini", "central", "kathipara", "saidapet"]
DEFAULT_JUNCTION = "gemini"


class RLConfig:
    # --- Observation & Action Dimensions ---
    # Fixed-size padded observation vector for cross-junction generalization
    MAX_INCOMING_LANES = 16
    FEATURES_PER_LANE = 3       # [queue_norm, wait_norm, density_norm]
    PHASE_ONEHOT_DIM = 8        # Up to 8 phases
    EXTRA_FEATURES_DIM = 8      # [time_in_phase_norm, rain_factor, emergency_flag,
                                #  veh_count_norm, avg_speed_norm, queue_sum_norm,
                                #  is_clearing_interval, padding]
    OBS_DIM = (MAX_INCOMING_LANES * FEATURES_PER_LANE) + PHASE_ONEHOT_DIM + EXTRA_FEATURES_DIM # 48 + 8 + 8 = 64
    ACTION_DIM = 8              # Target phase index 0..7

    # --- Pacing & Timings ---
    DECISION_INTERVAL = 5.0     # Step every 5.0 seconds of simulation time
    SIM_STEP_LENGTH = 0.25      # SUMO physics step (0.25s) -> 20 micro-steps per decision
    MICRO_STEPS_PER_DECISION = int(DECISION_INTERVAL / SIM_STEP_LENGTH) # 20

    # --- Safety Bounds (Matching TraciController) ---
    MIN_GREEN = 15.0            # Minimum green duration in seconds
    MAX_GREEN = 90.0            # Maximum green duration in seconds
    AMBER_CLEARANCE = 4.0       # Amber clearance in seconds
    ALL_RED_CLEARANCE = 2.0     # All-red clearance in seconds
    OVERRIDE_AUTO_EXPIRY = 120.0# Auto-expiry in seconds

    # --- Reward Weights ---
    W_WAIT_TIME = 1.0           # Penalty for delta waiting time
    W_QUEUE = 0.10              # Penalty for total queue length
    W_SWITCH_PENALTY = 2.5      # Penalty for phase switching
    W_EMERGENCY_BONUS = 6.0     # Bonus for serving lane with emergency vehicle
    W_THROUGHPUT_BONUS = 0.5    # Bonus for vehicles departing during step

    # --- PPO Hyperparameters ---
    LEARNING_RATE = 3e-4
    N_STEPS = 256
    BATCH_SIZE = 64
    N_EPOCHS = 10
    GAMMA = 0.99
    GAE_LAMBDA = 0.95
    CLIP_RANGE = 0.2
    ENT_COEF = 0.01
    VF_COEF = 0.5
    MAX_GRAD_NORM = 0.5

    # --- Training Durations ---
    SMOKE_TEST_STEPS = 2048
    FULL_TRAINING_STEPS = 100000
    EVAL_INTERVAL = 5000
    CHECKPOINT_INTERVAL = 10000

    # --- Curriculum Stages ---
    CURRICULUM_STAGES = {
        "stage1_low": {"demand": 0.50, "rain": 0.0, "incidents": False, "hour": 2.0},
        "stage2_normal": {"demand": 1.00, "rain": 0.0, "incidents": False, "hour": 14.0},
        "stage3_peak": {"demand": 1.35, "rain": 0.0, "incidents": False, "hour": 9.0},
        "stage4_adverse": {"demand": 1.20, "rain": 1.0, "incidents": True, "hour": 18.0},
    }
