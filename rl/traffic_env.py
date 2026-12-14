"""
Gymnasium Traffic Environment Wrapping Headless SUMO
----------------------------------------------------
High-performance RL environment with:
- Completely independent TraCI label/port (no collision with dashboard)
- Reuses urban Chennai vehicle mix and diurnal demand profiles
- Action masking for legal green phases and min-green (15s) constraints
- Full safety interlocks: 4s amber + 2s all-red clearance on phase switch
- Cross-junction generalization (Gemini, Central, Kathipara, Saidapet)
"""

import os
import random
import time
import math
import xml.etree.ElementTree as ET
import numpy as np
import gymnasium as gym
from gymnasium import spaces

import traci
from .config import RLConfig, NETWORKS_BASE_DIR, JUNCTIONS, DEFAULT_JUNCTION
from .observation import build_observation, build_action_mask, get_tl_green_phases
from .reward import RewardCalculator
from simulation.controller.traci_controller import find_sumo_binary


class SumoTrafficEnv(gym.Env):
    metadata = {"render_modes": ["human"]}

    def __init__(self, junction=DEFAULT_JUNCTION, randomize_junction=False,
                 demand_level=1.0, rain_factor=0.0, enable_incidents=False,
                 max_steps=720, env_id=0):
        super().__init__()
        self.junction = junction
        self.randomize_junction = randomize_junction
        self.demand_level = demand_level
        self.rain_factor = rain_factor
        self.enable_incidents = enable_incidents
        self.max_steps = max_steps
        self.env_id = env_id

        self.action_space = spaces.Discrete(RLConfig.ACTION_DIM)
        self.observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(RLConfig.OBS_DIM,), dtype=np.float32
        )

        self.conn = None
        self.label = f"rl_env_{os.getpid()}_{id(self)}_{self.env_id}"
        self.sumo_binary = find_sumo_binary()

        self.reward_calculator = RewardCalculator()
        self.current_step = 0
        self.time_in_phase = 0.0
        self.current_phase = 0
        self.target_tl = None
        self._active_incident = None
        self._cached_routes = self._load_routes_for_junction(self.junction)
        self._injected_veh_idx = 0

    def _load_routes_for_junction(self, junction_name):
        routes_file = os.path.join(NETWORKS_BASE_DIR, junction_name, "routes.rou.xml")
        routes = []
        if not os.path.exists(routes_file):
            return routes
        try:
            for _, elem in ET.iterparse(routes_file, events=("end",)):
                if elem.tag == "route":
                    edges = elem.attrib.get("edges", "")
                    if edges:
                        routes.append(edges.split())
                    elem.clear()
                    if len(routes) >= 60:
                        break
        except Exception:
            pass
        return routes

    def _get_sumo_cmd(self, junction_name):
        config_path = os.path.join(NETWORKS_BASE_DIR, junction_name, "simulation.sumocfg")
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"SUMO config not found for junction: {junction_name} at {config_path}")

        cmd = [
            self.sumo_binary,
            "-c", config_path,
            "--no-warnings", "true",
            "--no-step-log", "true",
            "--duration-log.disable", "true",
            "--step-length", str(RLConfig.SIM_STEP_LENGTH),
            "--start", "true",
            "--quit-on-end", "true",
            "--collision.action", "none",
            "--time-to-teleport", "120",
        ]

        warmstart_file = os.path.join(NETWORKS_BASE_DIR, junction_name, f"warmstart_{junction_name}.xml")
        if os.path.exists(warmstart_file):
            cmd.extend(["--load-state", warmstart_file])

        return cmd

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

        self.close()

        # Select junction
        prev_junction = self.junction
        if options and "junction" in options:
            self.junction = options["junction"]
        elif self.randomize_junction:
            self.junction = random.choice(JUNCTIONS)

        if self.junction != prev_junction or not self._cached_routes:
            self._cached_routes = self._load_routes_for_junction(self.junction)

        # Environmental conditions
        if options and "demand" in options:
            self.demand_level = options["demand"]
        if options and "rain" in options:
            self.rain_factor = options["rain"]
        if options and "incidents" in options:
            self.enable_incidents = options["incidents"]

        cmd = self._get_sumo_cmd(self.junction)
        self.label = f"rl_{os.getpid()}_{id(self)}_{random.randint(1000, 999999)}"

        # Preserve any existing active connection label (e.g., dashboard's "default")
        prev_label = None
        try:
            if hasattr(traci, "_connections") and traci._connections:
                # Check if default connection is open
                if "default" in traci._connections:
                    prev_label = "default"
        except Exception:
            prev_label = None

        # Start headless SUMO with unique label
        traci.start(cmd, label=self.label)
        self.conn = traci.getConnection(self.label)

        # Restore global traci default connection if it existed
        if prev_label is not None:
            try:
                traci.switch(prev_label)
            except Exception:
                pass

        # Select primary intersection traffic light (most green phases & controlled lanes)
        tls_list = self.conn.trafficlight.getIDList()
        if tls_list:
            self.target_tl = max(
                tls_list,
                key=lambda tid: (
                    len(get_tl_green_phases(tid, self.conn)),
                    len(self.conn.trafficlight.getControlledLanes(tid)),
                ),
            )
        else:
            self.target_tl = "0"

        # Record base multi-phase program ID before any setRedYellowGreenState switches to 'online'
        try:
            self._base_program_id = self.conn.trafficlight.getProgram(self.target_tl)
            if self._base_program_id == "online":
                logics = self.conn.trafficlight.getAllProgramLogics(self.target_tl)
                non_online = [lg.programID for lg in logics if getattr(lg, "programID", "") != "online"]
                self._base_program_id = non_online[0] if non_online else "0"
        except Exception:
            self._base_program_id = "0"

        # Initialize phase state on a valid green phase
        green_phases = get_tl_green_phases(self.target_tl, self.conn)
        try:
            self.current_phase = self.conn.trafficlight.getPhase(self.target_tl)
            if self.current_phase not in green_phases and green_phases:
                self.current_phase = green_phases[0]
                self.conn.trafficlight.setPhase(self.target_tl, self.current_phase)
        except Exception:
            self.current_phase = green_phases[0] if green_phases else 0
        self.time_in_phase = 0.0
        self.current_step = 0
        self._active_incident = None
        if options and "junction" in options:
            self._cached_routes = self._load_routes_for_junction(self.junction)

        # Apply scenario modifiers (rain speed factor & random incident choke)
        self._apply_scenario_conditions()

        # Reset reward tracking
        init_wait = sum(self.conn.lane.getWaitingTime(l) for l in self.conn.lane.getIDList()[:40])
        self.reward_calculator.reset(init_wait)

        obs = build_observation(
            self.target_tl, self.conn, time_in_phase=self.time_in_phase,
            rain_factor=self.rain_factor, emergency_present=False, is_clearing=False
        )
        mask = build_action_mask(
            self.target_tl, self.conn, self.time_in_phase, is_clearing=False
        )

        info = {
            "action_mask": mask,
            "junction": self.junction,
            "target_tl": self.target_tl,
            "current_phase": self.current_phase,
            "green_phases": green_phases,
        }
        return obs, info

    def action_masks(self):
        """Action mask interface for MaskablePPO."""
        if self.conn is None:
            return np.ones(RLConfig.ACTION_DIM, dtype=bool)
        return build_action_mask(self.target_tl, self.conn, self.time_in_phase, is_clearing=False)

    def step(self, action):
        if self.conn is None:
            raise RuntimeError("Environment step called without active SUMO connection.")

        action = int(action)
        mask = self.action_masks()

        # If action is masked out, fall back to current phase
        if not mask[action]:
            action = self.current_phase

        switched = (action != self.current_phase)
        green_phases = get_tl_green_phases(self.target_tl, self.conn)

        # ── 1. Apply Action with Safety Clearances ──────────────────
        if switched:
            curr_state = self.conn.trafficlight.getRedYellowGreenState(self.target_tl)
            # Stage A: Amber Clearance (4.0s = 16 micro-steps)
            amber_state = "".join(['y' if ch in ('G', 'g') else ('r' if ch in ('y', 'Y', 'r', 'R') else ch) for ch in curr_state])
            self.conn.trafficlight.setRedYellowGreenState(self.target_tl, amber_state)
            self.conn.trafficlight.setPhaseDuration(self.target_tl, RLConfig.AMBER_CLEARANCE)
            for _ in range(int(RLConfig.AMBER_CLEARANCE / RLConfig.SIM_STEP_LENGTH)):
                self.conn.simulationStep()

            # Stage B: All-Red Clearance (2.0s = 8 micro-steps)
            all_red = "r" * len(curr_state)
            self.conn.trafficlight.setRedYellowGreenState(self.target_tl, all_red)
            self.conn.trafficlight.setPhaseDuration(self.target_tl, RLConfig.ALL_RED_CLEARANCE)
            for _ in range(int(RLConfig.ALL_RED_CLEARANCE / RLConfig.SIM_STEP_LENGTH)):
                self.conn.simulationStep()

            # Stage C: Restore multi-phase program (left 'online' after setRedYellowGreenState) and engage target phase
            try:
                self.conn.trafficlight.setProgram(self.target_tl, getattr(self, "_base_program_id", "0"))
            except Exception:
                self.conn.trafficlight.setProgram(self.target_tl, "0")
            self.conn.trafficlight.setPhase(self.target_tl, action)
            self.conn.trafficlight.setPhaseDuration(self.target_tl, RLConfig.MAX_GREEN)
            self.current_phase = action
            self.time_in_phase = 0.0
        else:
            # Phase extended: advance remaining decision interval (20 micro-steps = 5.0s)
            self.time_in_phase += RLConfig.DECISION_INTERVAL
            for _ in range(RLConfig.MICRO_STEPS_PER_DECISION):
                self.conn.simulationStep()

        self.current_step += 1

        # Apply continuous scenario demand injection scaled by demand_level
        self._inject_scenario_demand()

        # ── 2. Collect Metrics for Reward ───────────────────────────
        try:
            lanes = self.conn.trafficlight.getControlledLanes(self.target_tl)
            current_wait = sum(self.conn.lane.getWaitingTime(l) for l in lanes)
            total_queue = sum(self.conn.lane.getLastStepHaltingNumber(l) for l in lanes)
            departed = self.conn.simulation.getDepartedNumber()
        except Exception:
            current_wait, total_queue, departed = 0.0, 0.0, 0

        # Check for emergency vehicles on controlled lanes
        emergency_served = False
        try:
            for lane in lanes[:8]:
                for vid in self.conn.lane.getLastStepVehicleIDs(lane):
                    if "emergency" in self.conn.vehicle.getTypeID(vid).lower():
                        emergency_served = True
                        break
        except Exception:
            pass

        reward = self.reward_calculator.compute_reward(
            current_waiting_time=current_wait,
            total_queue=total_queue,
            switched_phase=switched,
            emergency_served=emergency_served,
            departed_count=departed,
        )

        # ── 3. Termination / Truncation Check ───────────────────────
        terminated = False
        truncated = (self.current_step >= self.max_steps)

        # ── 4. Build Next Observation & Mask ────────────────────────
        obs = build_observation(
            self.target_tl, self.conn, time_in_phase=self.time_in_phase,
            rain_factor=self.rain_factor, emergency_present=emergency_served, is_clearing=False
        )
        next_mask = build_action_mask(
            self.target_tl, self.conn, self.time_in_phase, is_clearing=False
        )

        info = {
            "action_mask": next_mask,
            "waiting_time": current_wait,
            "queue_length": total_queue,
            "switched": switched,
            "current_phase": self.current_phase,
            "time_in_phase": self.time_in_phase,
            "step": self.current_step,
            "green_phases": green_phases,
        }

        return obs, reward, terminated, truncated, info

    def _apply_scenario_conditions(self):
        """Applies weather friction (rain) and incident lane slowdown for the active episode."""
        if self.conn is None:
            return
        try:
            if self.rain_factor > 0.0:
                speed_mult = max(0.65, 1.0 - 0.25 * float(self.rain_factor))
                for lane in self.conn.lane.getIDList()[:40]:
                    base_spd = self.conn.lane.getMaxSpeed(lane)
                    self.conn.lane.setMaxSpeed(lane, base_spd * speed_mult)

            if self.enable_incidents and self.target_tl:
                lanes = list(dict.fromkeys(self.conn.trafficlight.getControlledLanes(self.target_tl)))
                if lanes:
                    choke_lane = random.choice(lanes)
                    self.conn.lane.setMaxSpeed(choke_lane, 2.0)
                    self._active_incident = choke_lane
        except Exception:
            pass

    def _inject_scenario_demand(self):
        """Injects vehicles proportional to demand_level using junction routes."""
        if self.conn is None or not self._cached_routes:
            return
        try:
            # Probability/count scaled by demand_level (e.g. night 0.45 vs peak 1.35)
            n_inject = int(self.demand_level * 2.0)
            if random.random() < (self.demand_level * 2.0 - n_inject):
                n_inject += 1
            existing_vehs = set(self.conn.vehicle.getTypeID(v) for v in self.conn.vehicle.getIDList()[:15])
            vtype = next(iter(existing_vehs), "")
            for _ in range(n_inject):
                self._injected_veh_idx += 1
                r_idx = random.randint(0, len(self._cached_routes) - 1)
                route_id = f"rl_route_{r_idx}"
                if route_id not in self.conn.route.getIDList():
                    self.conn.route.add(route_id, self._cached_routes[r_idx])
                vid = f"rl_dem_{self.env_id}_{self._injected_veh_idx}"
                if vtype:
                    self.conn.vehicle.add(vid, route_id, typeID=vtype, depart="now")
                else:
                    self.conn.vehicle.add(vid, route_id, depart="now")
        except Exception:
            pass

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None
            try:
                if hasattr(traci, "_connections") and "default" in traci._connections:
                    traci.switch("default")
            except Exception:
                pass
