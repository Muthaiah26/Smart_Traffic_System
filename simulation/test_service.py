import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from simulation.services.simulation_service import SimulationService

service = SimulationService()

service.initialize(
    city="chennai",
    junction="gemini"
)

service.start()

for i in range(20):

    state = service.run_step()

    print("=" * 80)

    print(f"Step : {i+1}")

    print(f"Simulation Time : {state['metrics']['simulation_time']}")

    print(f"Vehicles : {state['metrics']['vehicle_count']}")

    print(f"Average Speed : {state['metrics']['average_speed']}")

    print(f"Congestion : {state['decision']['Predicted_Congestion']}")

    print(f"Signal Time : {state['decision']['Recommended_Signal_Time']}")

service.stop()