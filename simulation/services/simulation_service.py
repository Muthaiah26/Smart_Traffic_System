"""
Simulation Service
------------------
Central service that orchestrates the complete
AI Traffic Management System.

Dashboard
    ↓
SimulationService
    ↓
SimulationController
    ↓
TraCIController
    ↓
SUMO
"""

import os
import threading

from ..controller.simulation_controller import SimulationController
from ..common.response import success_response,error_response


class SimulationService:

    def __init__(self):

        self.controller = None

        self.running = False

        # TraCI holds one stateful socket connection and is NOT thread-safe.
        # If this service is called from a multi-threaded web server (Flask's
        # default threaded=True, FastAPI with multiple workers, etc.), two
        # overlapping requests can interleave TraCI calls on the same
        # connection -- one thread's simulationStep() races another thread's
        # in-progress vehicle queries, producing "Vehicle 'X' is not known"
        # errors and dropped/corrupted frames. This lock forces steps to run
        # one at a time no matter how the server is configured.
        self._step_lock = threading.Lock()

    ####################################################################
    # Initialize Simulation
    ####################################################################

    def initialize(self,
                   city="chennai",
                   junction="gemini"):

        BASE_DIR = os.path.dirname(
            os.path.dirname(__file__)
        )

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

        self.controller = SimulationController(
            config_path
        )

        self.controller.load_decision_file(
            decision_path
        )

    ####################################################################
    # Start Simulation
    ####################################################################

    def start(self):

        if self.controller is None:

            raise Exception(
                "Simulation not initialized."
            )

        self.controller.start()

        self.running = True

        print("Simulation Service Started")

    ####################################################################
    # Run One Step
    ####################################################################

    def run_step(self):
        # Only one caller can be inside a step at a time. If a second
        # request arrives while a step is in flight, it waits here rather
        # than interleaving TraCI calls with the first one.
        with self._step_lock:
            try:
                if not self.running:
                    return error_response(
                        "Simulation Not Running"
                    )
                state = self.controller.run_step()
                return success_response(state)
            except Exception as e:
                return error_response(str(e))

    ####################################################################
    # Run Multiple Steps
    ####################################################################

    def run(self, steps=100):

        history = []

        for _ in range(steps):

            history.append(
                self.run_step()
            )

        return history

    ####################################################################
    # Stop Simulation
    ####################################################################

    def stop(self):

        if self.controller:

            self.controller.stop()

        self.running = False

        print("Simulation Service Stopped")