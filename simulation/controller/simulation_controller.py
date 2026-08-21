"""
Simulation Controller

Responsible for connecting:

LSTM
↓

XGBoost
↓

Decision Engine
↓

TraCI
↓

SUMO
"""

import os
import pandas as pd

from .traci_controller import TraciController
from ..metrics.metrics import MetricsEngine


class SimulationController:

    def __init__(self, config_path):

        self.traci = TraciController(config_path)
        self.metrics_engine = MetricsEngine()

        self.decision_data = None

        self.current_step = 0

    def load_decision_file(self, decision_csv):

        self.decision_data = pd.read_csv(decision_csv)

        print("Decision File Loaded")
        print(self.decision_data.head())

    def start(self):

        self.traci.start()

    def apply_ai_decision(self):
        decision = self.get_current_decision(self.current_step)
        if decision is None:
            return
        traffic_lights = self.traci.get_traffic_light_ids()
        if len(traffic_lights) == 0:
            return
        signal_time = decision["Recommended_Signal_Time"]
        traffic_light = traffic_lights[0]
        self.traci.set_signal_duration(
            traffic_light,
            signal_time
        )
        print("=" * 60)
        print("AI Decision Applied")
        print(f"Predicted Flow       : {decision['Predicted_Flow']:.2f}")
        print(f"Congestion          : {decision['Predicted_Congestion']}")
        print(f"Signal Time         : {signal_time} sec")
        print(f"Priority            : {decision['Priority_Level']}")
        print(f"Alert               : {decision['Alert_Level']}")
        print(f"Delay               : {decision['Estimated_Delay_Min']} min")
        print(f"Route               : {decision['Route_Recommendation']}")




    def get_current_decision(self, step=0):
        if self.decision_data is None:
            return None
        return self.decision_data.iloc[step]

    def stop(self):

        self.traci.stop()

    def run_step(self):
        self.apply_ai_decision()
        self.traci.step()
        simulation_state = self.traci.get_simulation_state()
        simulation_state["decision"] = self.get_current_decision(self.current_step).to_dict()
        simulation_state["metrics"] = self.metrics_engine.calculate_metrics(simulation_state)
        self.current_step += 1
        return simulation_state


if __name__ == "__main__":

    BASE_DIR = os.path.dirname(os.path.dirname(__file__))
    

    CONFIG = os.path.join(
        BASE_DIR,
        "networks",
        "chennai",
        "gemini",
        "simulation.sumocfg"
    )

    DECISION = os.path.join(
        os.path.dirname(BASE_DIR),
        "outputs",
        "traffic_decision_output.csv"
    )

    sim = SimulationController(CONFIG)

    sim.load_decision_file(DECISION)

    sim.start()

    for step in range(20):
        state = sim.run_step()
        print("=" * 80)
        print(f"Simulation Time : {state['metrics']['simulation_time']}")
        print(f"Vehicles        : {state['metrics']['vehicle_count']}")
        print(f"Traffic Lights  : {len(state['traffic_lights'])}")
        print(f"Congestion      : {state['decision']['Predicted_Congestion']}")
        print(f"Signal Time     : {state['decision']['Recommended_Signal_Time']} sec")
        print(f"Priority        : {state['decision']['Priority_Level']}")


    sim.stop()