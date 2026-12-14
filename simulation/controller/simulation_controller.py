"""
Simulation Controller
Responsible for connecting:
LSTM -> XGBoost -> Decision Engine -> TraCI -> SUMO
"""

import os
import time
import datetime
import pandas as pd
import traci

from .traci_controller import TraciController
from .rl_controller import RLSignalController
from ..metrics.metrics import MetricsEngine

# Global in-memory cache for decision CSV to avoid repeated disk reads
_DECISION_CACHE = {}


class SimulationController:

    def __init__(self, config_path):
        self.traci = TraciController(config_path)
        self.metrics_engine = MetricsEngine()
        self.decision_data = None
        self.current_step = 0
        self._last_tl_phase = {}
        self._tl_phase_start_time = {}
        self._last_step_wall_time = None
        self._sim_accumulator = 0.0
        self.step_length = 0.25
        self.rl_controller = RLSignalController()
        self._last_rl_decision_time = -999.0
        self._latest_rl_info = {
            "action": 0,
            "confidence": 0.0,
            "value_estimate": 0.0,
            "mode": "RL_AGENT",
            "fallback_active": True,
        }

    def load_decision_file(self, decision_csv):
        norm_path = os.path.abspath(decision_csv)
        if norm_path in _DECISION_CACHE:
            self.decision_data = _DECISION_CACHE[norm_path]
            print(f"Decision File Loaded from in-memory cache ({len(self.decision_data)} rows)")
        else:
            self.decision_data = pd.read_csv(norm_path)
            _DECISION_CACHE[norm_path] = self.decision_data
            print(f"Decision File Loaded ({len(self.decision_data)} rows)")

    def start(self, use_warmstart=True):
        self._last_tl_phase.clear()
        self._tl_phase_start_time.clear()
        self._last_step_wall_time = None
        self._sim_accumulator = 0.0
        return self.traci.start(use_warmstart=use_warmstart)

    def apply_ai_decision(self, scenario_time=None):
        """
        Coordinates AI adaptive green phase actuation across network traffic signals.
        Only applies the recommended signal duration upon transition into a green phase,
        preventing repeated timer-resets and allowing countdowns to tick down naturally.
        Preserves standard safety yellow/all-red clearance intervals.
        """
        decision = self.get_current_decision(self.current_step, scenario_time)
        if decision is None:
            return

        traffic_lights = self.traci.get_traffic_light_ids()
        if not traffic_lights:
            return

        rec_time = decision.get("Recommended_Signal_Time", 50)
        try:
            rec_time = max(15.0, min(120.0, float(rec_time)))
        except (TypeError, ValueError):
            rec_time = 50.0

        for tl_id in traffic_lights:
            try:
                # Obey signal mode: AI only actuates when mode is AI ADAPTIVE
                if self.traci.get_signal_mode(tl_id) != "AI ADAPTIVE":
                    continue

                curr_phase = self.traci.traci.trafficlight.getPhase(tl_id) if hasattr(self.traci, 'traci') else traci.trafficlight.getPhase(tl_id)
                prev_phase = self._last_tl_phase.get(tl_id, None)

                # Actuate only when phase transitions to avoid resetting running timers
                if curr_phase != prev_phase:
                    self._last_tl_phase[tl_id] = curr_phase
                    state_str = traci.trafficlight.getRedYellowGreenState(tl_id)

                    has_green = 'G' in state_str or 'g' in state_str
                    is_yellow = 'y' in state_str.lower() and not has_green

                    if has_green and not is_yellow:
                        # Adaptive AI green duration actuation
                        self.traci.set_signal_duration(tl_id, rec_time)
                    else:
                        # Clearance / red hold: restore natural timing
                        if tl_id in self.traci._ai_override_tls:
                            self.traci._ai_override_tls.pop(tl_id, None)
            except Exception:
                continue

    def apply_rl_decision(self, rain_factor=0.0):
        """
        Coordinates RL agent signal actuation.
        Executes only at 5s decision intervals or phase entries.
        Seamlessly falls back to AI ADAPTIVE if model unavailable or throws.
        """
        sim_time = traci.simulation.getTime()
        traffic_lights = self.traci.get_traffic_light_ids()
        if not traffic_lights:
            return

        is_decision_point = (sim_time - self._last_rl_decision_time >= 5.0)

        for tl_id in traffic_lights:
            try:
                mode = self.traci.get_signal_mode(tl_id)
                if mode != "RL_AGENT":
                    continue

                curr_phase = traci.trafficlight.getPhase(tl_id)
                prev_phase = self._last_tl_phase.get(tl_id, None)
                phase_transition = (curr_phase != prev_phase)
                if phase_transition or tl_id not in self._tl_phase_start_time:
                    self._tl_phase_start_time[tl_id] = sim_time

                if is_decision_point or phase_transition:
                    if is_decision_point:
                        self._last_rl_decision_time = sim_time
                    if phase_transition:
                        self._last_tl_phase[tl_id] = curr_phase

                    ov = self.traci._manual_overrides.get(tl_id)
                    is_clearing = bool(ov and ov.get("mode") == "TRANSITION")

                    elapsed_in_phase = max(0.0, sim_time - self._tl_phase_start_time.get(tl_id, sim_time))
                    emergency_present = bool(getattr(self.traci, "_active_emergencies", None))

                    target_phase, conf, val, fallback = self.rl_controller.decide(
                        tl_id, traci, time_in_phase=elapsed_in_phase, rain_factor=rain_factor,
                        emergency_present=emergency_present, is_clearing=is_clearing
                    )

                    self._latest_rl_info = {
                        "action": target_phase if target_phase is not None else curr_phase,
                        "confidence": conf,
                        "value_estimate": val,
                        "mode": "RL_AGENT",
                        "fallback_active": fallback,
                    }

                    if fallback or target_phase is None:
                        # Fallback to AI ADAPTIVE
                        self.apply_ai_decision()
                    else:
                        self.traci.apply_rl_phase(tl_id, target_phase)
            except Exception as exc:
                print(f"[SimulationController] RL decision error for {tl_id}: {exc}. Using AI ADAPTIVE fallback.")
                self.apply_ai_decision()

    def get_current_decision(self, step=0, scenario_time=None):
        """
        Time-of-day aligned decision retrieval with safe wrap-around.
        Aligns with the scenario clock (Hour & minute slot) so decisions reflect real diurnal patterns.
        """
        if self.decision_data is None or len(self.decision_data) == 0:
            return None

        # Scenario clock alignment
        if scenario_time is not None:
            try:
                target_hour = scenario_time.hour if hasattr(scenario_time, "hour") else int(scenario_time)
                target_min = scenario_time.minute if hasattr(scenario_time, "minute") else 0
                matching = self.decision_data[self.decision_data["Hour"] == target_hour]
                if len(matching) > 0:
                    slot = (int(target_min // 5) + (step % len(matching))) % len(matching)
                    return matching.iloc[slot]
            except Exception:
                pass

        # Safe wrap-around fallback
        idx = step % len(self.decision_data)
        return self.decision_data.iloc[idx]

    def run_step(self, num_steps=1, scenario_time=None, rain_flag=0):
        """
        Advances TraCI physics calibrated to wall-clock time for true 1:1 real-time playback:
        - At 1x speed: 1.0 simulated second advances per 1.0 wall-clock second.
        - Speeds 0.5x, 1x, 2x, 5x scale smoothly based on elapsed wall time.
        - Micro-step resolution: 0.25s per SUMO step.
        """
        scenario_hour = 12.0
        if scenario_time is not None and hasattr(scenario_time, "hour"):
            scenario_hour = scenario_time.hour + (scenario_time.minute / 60.0)

        rain_factor = 1.0 if rain_flag else 0.0

        # Calculate steps to run based on elapsed wall-clock time and speed multiplier
        now = time.time()
        if self._last_step_wall_time is None:
            elapsed_wall = 0.25
        else:
            elapsed_wall = min(0.60, max(0.02, now - self._last_step_wall_time))
        self._last_step_wall_time = now

        speed_multiplier = float(num_steps)
        if speed_multiplier <= 0:
            speed_multiplier = 1.0

        # For automated test loops (tight loop with minimal elapsed time), ensure progress
        if elapsed_wall < 0.08:
            steps_to_run = max(1, int(round(speed_multiplier)))
        else:
            target_sim_time = elapsed_wall * speed_multiplier
            self._sim_accumulator += target_sim_time
            steps_to_run = int(self._sim_accumulator / self.step_length)
            self._sim_accumulator -= steps_to_run * self.step_length
            if steps_to_run < 1 and speed_multiplier >= 1.0:
                steps_to_run = 1

        # Advance physics steps
        for s_idx in range(max(1, steps_to_run)):
            if s_idx == steps_to_run - 1:
                self.apply_ai_decision(scenario_time)
                self.apply_rl_decision(rain_factor=rain_factor)
            self.traci.step(scenario_hour=scenario_hour, rain_factor=rain_factor)
            self.current_step += 1

        simulation_state = self.traci.get_simulation_state()
        dec = self.get_current_decision(self.current_step, scenario_time)
        dec_dict = dec.to_dict() if dec is not None else {}
        dec_dict["rl"] = dict(self._latest_rl_info)
        simulation_state["decision"] = dec_dict
        simulation_state["metrics"] = self.metrics_engine.calculate_metrics(simulation_state)

        return simulation_state

    def inject_emergency_vehicle(self, vtype="ambulance"):
        return self.traci.inject_emergency_vehicle(vtype)

    def inject_incident(self, edge_id=None, duration=90):
        return self.traci.inject_incident(edge_id, duration)

    def clear_incident(self, edge_id=None):
        return self.traci.clear_incident(edge_id)

    def set_signal_mode(self, tl_id, mode):
        return self.traci.set_signal_mode(tl_id, mode)

    def force_phase(self, tl_id, target_phase):
        return self.traci.force_phase(tl_id, target_phase)

    def extend_green(self, tl_id, delta_seconds):
        return self.traci.extend_green(tl_id, delta_seconds)

    def release_control(self, tl_id):
        return self.traci.release_control(tl_id)

    def trigger_preemption(self, tl_id, approach_lane=None):
        return self.traci.trigger_preemption(tl_id, approach_lane)

    def get_audit_log(self):
        return self.traci.get_audit_log()

    def stop(self):
        self.traci.stop()
