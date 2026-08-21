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

    def initialize(self, city="chennai", junction="gemini"):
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

    def start(self):
        with self._step_lock:
            if self.controller is None:
                raise Exception("Simulation not initialized.")
            self.controller.start()
            self.running = True
            print("Simulation Service Started")

    def run_step(self):
        with self._step_lock:
            try:
                if not self.running or self.controller is None:
                    return error_response("Simulation Not Running")
                state = self.controller.run_step()
                return success_response(state)
            except Exception as e:
                self.running = False
                return error_response(str(e))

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