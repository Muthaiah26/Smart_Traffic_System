# AI-Powered Smart Traffic Management System — Final Year Phase 2 Preparation Report

> [!NOTE]
> This report is designed for **your Phase 2 review/viva preparation** and **team-wide onboarding**. Every file path, architecture detail, parameter, and metric below is verified directly against the current codebase.

---

## 1. What This Project Is Working On & Its Purpose

### Problem Statement
Conventional urban traffic signals operate on **static, fixed-time cycles** (e.g., 40s green regardless of whether a lane is empty or gridlocked). In Indian metropolitan cities like **Chennai**, traffic is further complicated by:
- **Heterogeneous vehicle mixes** (cars, yellow auto-rickshaws, MTC buses, motorcycles, trucks, and emergency ambulances).
- **Sharp diurnal peaks** (morning/evening rush hours vs. late-night free flow).
- **Adverse weather** (monsoon rain reducing road friction and increasing vehicle headways).
- **Unplanned road incidents** and **emergency vehicle delays**.

### Purpose of the Project
The **AI Smart Traffic Management System** builds a **real-time 3D Digital Twin & Autonomous Signal Control Center** for **4 major Chennai junctions** (`gemini`, `central`, `kathipara`, `saidapet`). Its core purpose is to:
1. **Predict** short-term traffic flow and congestion levels using historical + weather data (**LSTM + XGBoost**).
2. **Optimize** traffic signal green-phase timings dynamically using both **AI Decision Rules** and **Deep Reinforcement Learning (PPO)** in a physics-accurate **Eclipse SUMO** micro-simulation.
3. **Empower** human Traffic Management Center (TMC) operators with a **live 3D control room** featuring emergency preemption, incident injection, manual overrides, and strict **safety interlocks**.
4. **Benchmark** multiple signal controllers side-by-side (**Fixed-Time**, **SUMO Actuated**, **Current AI**, and **RL Agent**) across 5 real-world scenarios.

---

## 2. End-to-End Architecture & How the Flow Works

The system has **two main pipelines** (an **Offline Predictive ML Pipeline** and a **Live Simulation + Control Loop**) plus an **RL Training & Evaluation Pipeline**.

```mermaid
flowchart TD
    subgraph Offline["1. Offline Predictive ML Pipeline"]
        D["data/traffic_weather_full2020.csv"] --> NB["notebooks/ (LSTM, GRU, XGBoost, Engine)"]
        NB --> M1["models/lstm_model.keras"]
        NB --> M2["models/xgboost_congestion_model.pkl"]
        M1 & M2 --> CSV["outputs/traffic_decision_output.csv"]
    end

    subgraph Live["2. Live Digital Twin & Control Loop (250ms Polling)"]
        UI["dashboard/app.py (Streamlit + PyDeck 3D)"] --> API["dashboard/utils/api_client.py"]
        API --> SVC["simulation/services/simulation_service.py"]
        SVC --> CTRL["simulation/controller/simulation_controller.py"]
        CSV -.->|"Time-of-Day Lookup"| CTRL
        CTRL -->|"AI ADAPTIVE"| TRACI["simulation/controller/traci_controller.py"]
        CTRL -->|"RL_AGENT Mode"| RLC["simulation/controller/rl_controller.py"]
        RLC -->|"Fallback if model missing/error"| CTRL
        RLC -->|"Target Green Phase"| TRACI
        TRACI <-->|"TraCI Subscriptions (0.25s physics)"| SUMO["Eclipse SUMO (Chennai Networks)"]
        TRACI --> MET["simulation/metrics/metrics.py"]
        MET --> UI
    end
```

### Step-by-Step Execution Flow (When You Click "Start")
1. **Frontend Trigger ([`dashboard/app.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/app.py))**:
   - The user selects a **City** (`chennai`), **Junction** (`gemini`, `central`, `kathipara`, or `saidapet`), **Scenario Clock**, **Rain toggle**, and **Playback Speed** in [`dashboard/components/sidebar.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/sidebar.py).
   - Clicking **Start** calls [`api_client.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/utils/api_client.py) (the *only* frontend module allowed to talk to the backend).
2. **Service Initialization ([`simulation_service.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/services/simulation_service.py))**:
   - Thread-safe (`_step_lock`) initialization tears down any old SUMO process, loads `simulation.sumocfg` for the chosen junction, and caches [`outputs/traffic_decision_output.csv`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/outputs/traffic_decision_output.csv) in memory.
   - `start(use_warmstart=True)` boots headless Eclipse SUMO using pre-populated **warmstart XML snapshots** (`warmstart_<junction>.xml`) so traffic is already flowing at $t=0$.
3. **Live Frame Loop (`POLL_INTERVAL_MS = 250` ms)**:
   - `app.py` runs a Streamlit fragment every 250 ms (`live_section()`), calling `SimulationService.run_step(num_steps=speed, scenario_time=..., rain_flag=...)`.
   - [`SimulationController.run_step()`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/controller/simulation_controller.py#L187-L238) synchronizes SUMO's `0.25s` micro-steps to real wall-clock time (1:1 real-time playback at `1x`, scaling smoothly for `0.5x`, `2x`, `5x`).
4. **Signal Decision Actuation**:
   - **If mode is `AI ADAPTIVE`**: `apply_ai_decision()` matches the current **Scenario Clock** hour/minute to `traffic_decision_output.csv`, reads `Recommended_Signal_Time` (clamped to `[15s, 120s]`), and applies it **only on green-phase entry** so countdown timers tick down naturally without resetting.
   - **If mode is `RL_AGENT`**: `apply_rl_decision()` runs every **5.0 seconds** of simulation time (or on phase transition). It builds a **64-dimensional normalized observation vector** and an **action mask**, queries [`RLSignalController.decide()`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/controller/rl_controller.py#L51-L87), and applies the chosen phase. If the PPO model (`models/rl/ppo_traffic.zip`) is missing or raises an error, it **automatically falls back to `AI ADAPTIVE`**.
5. **Telemetry & 3D Rendering**:
   - [`TraciController`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/controller/traci_controller.py) pulls vehicle positions, speeds, angles, and types via fast TraCI subscriptions, converts SUMO coordinates to `EPSG:4326` lat/lon using vectorized `pyproj`, and computes inflow/outflow rates.
   - [`MetricsEngine`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/metrics/metrics.py) computes active vehicles, average/min/max speed (m/s & km/h), stopped vehicles (`speed < 0.5 m/s`), and throughput.
   - The dashboard updates the **KPI cards**, **3D PyDeck Map**, **Operator Status Strip**, **AI/RL Recommendation Panel**, and **2-second Plotly Charts** without flickering.

---

## 3. Module-by-Module Breakdown (For Your Team)

| Team Area | Key Files | What It Does |
| :--- | :--- | :--- |
| **Offline ML & Data** | [`data/traffic_weather_full2020.csv`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/data/traffic_weather_full2020.csv), [`notebooks/`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/notebooks), [`models/`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/models) | Trains `lstm_model.keras` (flow forecasting) and `xgboost_congestion_model.pkl` (congestion classification) and generates [`outputs/traffic_decision_output.csv`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/outputs/traffic_decision_output.csv) with risk scores, priority, recommended green time, and natural-language explanations. |
| **SUMO Backend & Physics** | [`simulation/services/simulation_service.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/services/simulation_service.py), [`simulation/controller/simulation_controller.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/controller/simulation_controller.py), [`simulation/controller/traci_controller.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/controller/traci_controller.py) | Manages SUMO lifecycle, warmstart snapshots, continuous Chennai vehicle injection, monsoon rain physics, emergency preemption, incident blocking, safety interlocks, and audit logging. |
| **Reinforcement Learning (PPO)** | [`rl/config.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/config.py), [`rl/traffic_env.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/traffic_env.py), [`rl/observation.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/observation.py), [`rl/reward.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/reward.py), [`rl/train.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/train.py), [`rl/evaluate.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/evaluate.py) | Custom Gymnasium environment wrapping headless SUMO; trains a shared-parameter **PPO** agent with **curriculum learning** (4 stages), **action masking**, and multi-scenario benchmarking. |
| **3D Dashboard & TMC Console** | [`dashboard/app.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/app.py), [`dashboard/components/map_view.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/map_view.py), [`dashboard/components/operator_panel.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/operator_panel.py), [`dashboard/components/ai_panel.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/ai_panel.py), [`dashboard/components/benchmark_view.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/benchmark_view.py) | Dark-glassmorphism Streamlit UI with PyDeck 3D `.glb` vehicle models, 3D traffic signal masts/lamps, live KPI cards, TMC operator interventions, and an interactive Benchmark & Evaluation tab. |

---

## 4. Features Implemented Till Now

### A. 3D Digital Twin & Live Visualization ([`map_view.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/map_view.py))
- **4 Real Chennai Road Networks**: `gemini`, `central`, `kathipara`, and `saidapet` (dynamically discovered from `simulation/networks/chennai/`).
- **Low-Poly 3D Vehicle Models (`.glb`)**: Custom 3D models in [`static/models/`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/static/models) for `car`, `auto` (Chennai yellow auto-rickshaw), `bus`, `truck`, `motorcycle`, `taxi`, `van`, and `ambulance`, rendered via PyDeck `ScenegraphLayer` with automatic `PolygonLayer` fallback.
- **3D Signal Infrastructure**: Curbside mast poles (`ColumnLayer`), 3-lamp Red/Amber/Green housings with active halos, painted roadway stop-bars, approach lane congestion highlights (`PathLayer`), and per-approach countdown HUDs (`TextLayer`).

### B. TMC Operator Console & Interventions ([`operator_panel.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/operator_panel.py))
- **5 Signal Control Modes**: `AI ADAPTIVE`, `RL_AGENT`, `FIXED-TIME`, `MANUAL`, `FLASHING AMBER`, and `ALL-RED`.
- **Manual Interventions**: Force target phase, extend/reduce green time (`+/- 5s`), trigger emergency corridor preemption, and release control back to AI.
- **Incident & Chaos Simulation**: Inject/clear road incidents (lane/edge blockages) and spawn emergency ambulances on demand.
- **Operator Audit Trail**: Logs every manual and automated override with timestamps.

### C. Predictive AI & Telemetry Panels ([`ai_panel.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/ai_panel.py), [`kpi_cards.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/kpi_cards.py))
- **Live KPI Grid**: Active vehicles, inflow/outflow per minute, average speed (`km/h` & `m/s`), congestion index, recommended signal time, estimated delay, moving vs. stopped vehicles (queue proxy).
- **AI & RL Recommendation Panel**: Shows RL target phase & confidence (or `Standby / AI Fallback`), Priority Level, Alert Level, Predicted Congestion, Predicted Flow, Risk Score, Emergency Response, Route Recommendation, and natural-language `AI_Explanation`.

### D. Reinforcement Learning & Benchmarking ([`rl/`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl), [`benchmark_view.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/dashboard/components/benchmark_view.py))
- **Gymnasium + Stable-Baselines3 PPO Pipeline**: Supports `--smoke-test`, multi-junction `--curriculum` training, and TensorBoard logging (`outputs/rl_tensorboard/`).
- **5-Scenario Comparative Benchmark**: Evaluates **Fixed-Time**, **SUMO Actuated**, **Current AI**, and **RL Agent** across `Night`, `Normal`, `Peak`, `Rain`, and `Incident` scenarios, generating [`outputs/benchmark_results.csv`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/outputs/benchmark_results.csv) and [`outputs/benchmark_plots/benchmark_comparison.png`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/outputs/benchmark_plots/benchmark_comparison.png).

---

## 5. Novelty Features (Key Differentiators for Phase 2 Viva)

1. **Cross-Junction Generalized 64-D RL State Space + Action Masking ([`rl/observation.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/observation.py))**:
   - Different junctions have different numbers of lanes and phases. By padding incoming lanes to `MAX_INCOMING_LANES = 16` (`16 × 3 = 48` features: normalized queue, wait time, density) + `8` phase one-hot features + `8` context features (`time_in_phase`, `rain_factor`, `emergency_flag`, vehicle count, avg speed, total queue, `is_clearing`), **a single shared PPO policy** can control *all 4* Chennai junctions.
   - **Action Masking** guarantees the agent only selects legal green phases and respects minimum green times.
2. **Multi-Objective Reward Shaping ([`rl/reward.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/reward.py))**:
   - Balances waiting-time reduction (`W_WAIT_TIME = 1.0`), queue penalty (`W_QUEUE = 0.10`), phase-switching stability penalty (`W_SWITCH_PENALTY = 2.5` to prevent signal hunting), emergency vehicle service bonus (`W_EMERGENCY_BONUS = 6.0`), and throughput bonus (`W_THROUGHPUT_BONUS = 0.5`), clipped to `[-15.0, 10.0]`.
3. **4-Stage Progressive Curriculum Learning ([`rl/config.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/config.py#L78-L83))**:
   - Trains sequentially from `stage1_low` (50% demand, 2 AM) → `stage2_normal` (100% demand, 2 PM) → `stage3_peak` (135% demand, 9 AM) → `stage4_adverse` (120% demand, monsoon rain + incidents, 6 PM).
4. **Hardware-Grade Legal & Safety Interlocks ([`traci_controller.py`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/simulation/controller/traci_controller.py#L103-L109))**:
   - Even during manual operator overrides or RL switching, the controller strictly enforces **4.0s Amber Clearance**, **2.0s All-Red Clearance**, **`[15s, 90s]` Min/Max Green bounds**, and **120s Auto-Expiry** (reverting forgotten manual overrides back to AI).
5. **Hybrid Failsafe Architecture (RL → AI Adaptive Fallback)**:
   - If the PPO model file is missing or throws a runtime exception, `RLSignalController` sets `fallback_active=True` and hands control back to `AI ADAPTIVE` seamlessly without crashing the live simulation.
6. **Chennai-Localized Digital Twin**:
   - Models Chennai-specific vehicle mix (including yellow auto-rickshaws and MTC buses), monsoon rain friction/headway degradation, warmstart state snapshots for instant non-empty startup, and lane-calibrated 3D `.glb` models.

---

## 6. Current Status & Honest Viva Preparation Notes

> [!IMPORTANT]
> **Check this before your live demo and viva!**

1. **Trained Models Present**:
   - `models/lstm_model.keras` and `models/xgboost_congestion_model.pkl` are present and their precomputed decisions are in `outputs/traffic_decision_output.csv`.
   - **`models/rl/ppo_traffic.zip` is NOT trained/saved yet** in the `models/` folder. Right now, when `RL_AGENT` mode is selected, `RLSignalController` detects that `models/rl/ppo_traffic.zip` is missing and activates **AI ADAPTIVE fallback**.
2. **Existing Benchmark Results ([`outputs/benchmark_results.csv`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/outputs/benchmark_results.csv))**:
   - In the current saved CSV, **SUMO Actuated** achieves **+13.1% to +13.3%** waiting-time improvement over Fixed-Time across all 5 scenarios, and **Current AI** achieves **+10.1%** improvement in **Peak** and **Incident** scenarios.
   - The **RL Agent** currently shows **-15.0% to -15.6%** in that CSV because the PPO policy has not yet completed full training (`--steps 100000 --curriculum`).
   - **Action Item before Demo**: Run the PPO training command from [`rl/README.md`](file:///c:/Users/pandi/Downloads/Main-Projects/Smart_Traffic_System/rl/README.md):
     ```powershell
     .venv\Scripts\python.exe rl\train.py --steps 100000 --junction all --curriculum
     ```
     and then re-run `rl\evaluate.py` (or use the **Autonomous Benchmarks & Evaluation** tab in the dashboard) so your RL Agent metrics reflect a trained policy!

---

## 7. Quick Viva Q&A Cheat Sheet (For All Team Members)

- **Q: Why use both LSTM/XGBoost AND PPO Reinforcement Learning?**
  - **A**: LSTM & XGBoost provide **macro-level predictive analytics** (forecasting flow, congestion level, risk score, and recommended green duration from historical + weather patterns). **PPO RL** provides **micro-level real-time signal control** (reacting every 5 seconds to live lane queues, waiting times, and emergencies in SUMO). Having both gives predictive situational awareness *plus* reactive control with a guaranteed fallback.
- **Q: How does one RL model work on 4 different Chennai junctions?**
  - **A**: Through **fixed-size 64-D observation padding** (`MAX_INCOMING_LANES = 16`) and **action masking** (`ACTION_DIM = 8`), so junctions with fewer lanes or phases are zero-padded and illegal phases are masked out.
- **Q: What happens if an operator forces a red/green switch mid-cycle? Isn't that unsafe?**
  - **A**: `TraciController` enforces mandatory **4.0s Amber + 2.0s All-Red clearance intervals**, `[15s, 90s]` green bounds, and a **120s auto-expiry** timer that returns control to AI if an operator forgets.
- **Q: How is the dashboard kept responsive at 4 FPS without freezing?**
  - **A**: `app.py` uses `@st.fragment` to isolate the 250ms simulation poll, 1000ms header clock, and 2000ms Plotly charts, while `TraciController` uses TraCI variable subscriptions and vectorized NumPy/`pyproj` coordinate transforms.
