"""
Simulation Service
------------------
Central service that orchestrates the complete
AI Traffic Management System.
"""

import os
import threading

from ..controller.simulation_controller import SimulationController
from ..common.response import success_response, error_response


class SimulationService:

    def __init__(self):
        self.controller = None
        self.running = False
        self._step_lock = threading.Lock()

    def initialize(self, city="chennai", junction="gemini", use_warmstart=True):
        with self._step_lock:
            # Force stop and destroy any existing SUMO / TraCI instance
            if self.controller is not None:
                try:
                    self.controller.stop()
                except Exception:
                    pass
                self.controller = None
            self.running = False

            BASE_DIR = os.path.dirname(os.path.dirname(__file__))

            config_path = os.path.join(
                BASE_DIR,
                "networks",
                city,
                junction,
                "simulation.sumocfg"
            )

            decision_path = os.path.join(
                os.path.dirname(BASE_DIR),
                "outputs",
                "traffic_decision_output.csv"
            )

            self.controller = SimulationController(config_path)
            self.controller.load_decision_file(decision_path)

    def start(self, use_warmstart=True):
        with self._step_lock:
            if self.controller is None:
                raise Exception("Simulation not initialized.")
            self.controller.start(use_warmstart=use_warmstart)
            self.running = True
            print("Simulation Service Started")

    def run_step(self, num_steps=1, scenario_time=None, rain_flag=0):
        with self._step_lock:
            try:
                if not self.running or self.controller is None:
                    return error_response("Simulation Not Running")
                state = self.controller.run_step(
                    num_steps=num_steps,
                    scenario_time=scenario_time,
                    rain_flag=rain_flag
                )
                return success_response(state)
            except Exception as e:
                self.running = False
                return error_response(str(e))

    def inject_emergency_vehicle(self, vtype="ambulance"):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.inject_emergency_vehicle(vtype)
            return False

    def inject_incident(self, edge_id=None, duration=90):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.inject_incident(edge_id, duration)
            return False

    def clear_incident(self, edge_id=None):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.clear_incident(edge_id)
            return {"success": False, "message": "Simulation not initialized."}

    def set_signal_mode(self, tl_id, mode):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.set_signal_mode(tl_id, mode)
            return {"success": False, "message": "Simulation not initialized."}

    def force_phase(self, tl_id, target_phase):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.force_phase(tl_id, target_phase)
            return {"success": False, "message": "Simulation not initialized."}

    def extend_green(self, tl_id, delta_seconds):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.extend_green(tl_id, delta_seconds)
            return {"success": False, "message": "Simulation not initialized."}

    def release_control(self, tl_id):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.release_control(tl_id)
            return {"success": False, "message": "Simulation not initialized."}

    def trigger_preemption(self, tl_id, approach_lane=None):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.trigger_preemption(tl_id, approach_lane)
            return {"success": False, "message": "Simulation not initialized."}

    def get_audit_log(self):
        with self._step_lock:
            if self.controller is not None:
                return self.controller.get_audit_log()
            return []

    def run(self, steps=100):
        history = []
        for _ in range(steps):
            history.append(self.run_step())
        return history

    def stop(self):
        with self._step_lock:
            self.running = False
            if self.controller is not None:
                try:
                    self.controller.stop()
                except Exception as e:
                    print(f"Error stopping controller: {e}")
                self.controller = None
            print("Simulation Service Stopped & Cleaned")
