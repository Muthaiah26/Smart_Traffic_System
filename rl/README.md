# Reinforcement Learning Adaptive Signal Control (PPO)

This package implements a shared-parameter Deep Reinforcement Learning (PPO) signal controller for the AI Smart Traffic Management System across urban Chennai road networks (Gemini, Central, Kathipara, Saidapet).

---

## 1. Architecture Overview

- **Algorithm**: Proximal Policy Optimization (PPO) Actor-Critic via Stable-Baselines3.
- **Environment**: Custom Gymnasium environment wrapping headless Eclipse SUMO with isolated TraCI instances.
- **State Space**: Normalized 64-dimensional observation vector (per-lane queues, waiting times, densities, current phase one-hot, rain factor, emergency flags).
- **Action Space**: Discrete(8) target green phase selection with an **Action Mask** ensuring legal green phases and minimum green safety times.
- **Safety Interlocks**: Enforces 4.0s amber clearance + 2.0s all-red clearance before any phase transition, bounded by [15s min green, 90s max green].

---

## 2. Quick Commands

### A. Pre-training Smoke Test (Verify Pipeline)
Runs environment validation, Random Policy, Fixed-Time baseline, and trains PPO for 2,048 steps:
```bash
.venv\Scripts\python.exe rl\train.py --smoke-test --junction gemini
```

### B. Full PPO Training
Trains across all Chennai networks with progressive curriculum:
```bash
.venv\Scripts\python.exe rl\train.py --steps 100000 --junction all --curriculum
```
Logs are automatically written to `outputs/rl_tensorboard/` (inspect via `tensorboard --logdir outputs/rl_tensorboard`).

### C. Benchmark Evaluation
Compares Fixed-Time, SUMO Actuated, Current AI, and RL Agent across 5 scenarios (Night, Normal, Peak, Rain, Incident):
```bash
.venv\Scripts\python.exe rl\evaluate.py --junction gemini --seeds 5 --steps 100
```
Outputs generated:
- `outputs/benchmark_results.csv`
- `outputs/benchmark_plots/benchmark_comparison.png`

---

## 3. Production Deployment & Live Fallback

In the live Streamlit dashboard, select **"RL AGENT"** from the signal mode dropdown in the sidebar or operator console. If the model file (`models/rl/ppo_traffic.zip`) is unavailable or encounters a runtime exception, the system automatically falls back to **AI ADAPTIVE** without interrupting the simulation.
