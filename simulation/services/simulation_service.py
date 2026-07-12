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

from ..controller.simulation_controller import SimulationController
from ..common.response import success_response,error_response


class SimulationService:

    def __init__(self):

        self.controller = None

        self.running = False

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