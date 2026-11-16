"""
Simulation Controller
Responsible for connecting:
LSTM -> XGBoost -> Decision Engine -> TraCI -> SUMO
"""

import os
import datetime
import pandas as pd

from .traci_controller import TraciController
from ..metrics.metrics import MetricsEngine

# Global in-memory cache for decision CSV to avoid repeated disk reads
_DECISION_CACHE = {}


class SimulationController:

    def __init__(self, config_path):
        self.traci = TraciController(config_path)
        self.metrics_engine = MetricsEngine()
        self.decision_data = None
        self.current_step = 0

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
        return self.traci.start(use_warmstart=use_warmstart)

    def apply_ai_decision(self, scenario_time=None):
        decision = self.get_current_decision(self.current_step, scenario_time)
        if decision is None:
            return

        traffic_lights = self.traci.get_traffic_light_ids()
        if len(traffic_lights) == 0:
            return

        signal_time = decision.get("Recommended_Signal_Time", 55)
        # Apply to primary traffic light
        primary_tl = traffic_lights[0]
        self.traci.set_signal_duration(primary_tl, signal_time)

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
        Runs one or more simulation steps (for 1x, 2x, 5x, 10x simulation speed).
        Intermediary steps advance TraCI physics; only the final frame performs full serialization.
        """
        scenario_hour = 12.0
        if scenario_time is not None and hasattr(scenario_time, "hour"):
            scenario_hour = scenario_time.hour + (scenario_time.minute / 60.0)

        rain_factor = 1.0 if rain_flag else 0.0

        # Execute skipped steps for speed multipliers
        for _ in range(max(0, num_steps - 1)):
            self.traci.step(scenario_hour=scenario_hour, rain_factor=rain_factor)
            self.current_step += 1

        # Final active step
        self.apply_ai_decision(scenario_time)
        self.traci.step(scenario_hour=scenario_hour, rain_factor=rain_factor)

        simulation_state = self.traci.get_simulation_state()
        dec = self.get_current_decision(self.current_step, scenario_time)
        simulation_state["decision"] = dec.to_dict() if dec is not None else {}
        simulation_state["metrics"] = self.metrics_engine.calculate_metrics(simulation_state)
        self.current_step += 1

        return simulation_state

    def inject_emergency_vehicle(self, vtype="ambulance"):
        return self.traci.inject_emergency_vehicle(vtype)

    def inject_incident(self, edge_id=None, duration=90):
        return self.traci.inject_incident(edge_id, duration)

    def get_audit_log(self):
        return self.traci.get_audit_log()

    def stop(self):
        self.traci.stop()
