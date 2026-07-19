import os
import sys
import traci
import sumolib


class TraciController:

    def __init__(self, config_path):

        self.config_path = config_path
        self.sumoBinary = "sumo"
        self.started = False

    def start(self):

        traci.start([
            self.sumoBinary,
            "-c",
            self.config_path
        ])

        self.started = True

        print("SUMO Started Successfully")

    def step(self):

        traci.simulationStep()

    def get_vehicle_data(self):
        vehicles = []
        for vehicle_id in traci.vehicle.getIDList():
            try:
                x, y = traci.vehicle.getPosition(vehicle_id)
                lon, lat = traci.simulation.convertGeo(x, y)
                vehicle = {
                    "id": vehicle_id,
                    "x": x,
                    "y": y,
                    "latitude": lat,
                    "longitude": lon,
                    "speed": traci.vehicle.getSpeed(vehicle_id),
                    "road": traci.vehicle.getRoadID(vehicle_id),
                    "lane": traci.vehicle.getLaneID(vehicle_id),
                    "angle": traci.vehicle.getAngle(vehicle_id),
                    "type": traci.vehicle.getTypeID(vehicle_id)
                }
                vehicles.append(vehicle)
            except traci.exceptions.TraCIException:
                # Vehicle departed/arrived between getIDList() and this
                # query (or a concurrent step raced us). Skip it instead
                # of letting one stale ID kill the entire frame.
                continue
        return vehicles


    def get_traffic_light_data(self):
        lights = []
        for light in traci.trafficlight.getIDList():
            try:
                info = {
                    "id": light,
                    "phase": traci.trafficlight.getPhase(light),
                    "remaining_duration":
                        traci.trafficlight.getNextSwitch(light)
                        - traci.simulation.getTime(),
                    "state":
                        traci.trafficlight.getRedYellowGreenState(light)
                }
                lights.append(info)
            except traci.exceptions.TraCIException:
                continue
        return lights

    def get_simulation_stats(self):
        stats = {
            "time":
                traci.simulation.getTime(),
            "vehicle_count":
                len(traci.vehicle.getIDList()),
            "arrived":
                traci.simulation.getArrivedNumber(),
            "departed":
                traci.simulation.getDepartedNumber(),
            "waiting":
                traci.simulation.getMinExpectedNumber()
        }
        return stats

    
    def get_simulation_state(self):
        state = {
            "stats":
                self.get_simulation_stats(),
            "vehicles":
                self.get_vehicle_data(),
            "traffic_lights":
                self.get_traffic_light_data()
        }
        return state

    def set_signal_duration(self, traffic_light_id, duration):
        traci.trafficlight.setPhaseDuration(
            traffic_light_id,
            float(duration)
        )


    def get_simulation_time(self):

        return traci.simulation.getTime()

    def get_vehicle_ids(self):

        return traci.vehicle.getIDList()

    def get_vehicle_count(self):

        return len(traci.vehicle.getIDList())

    def get_traffic_light_ids(self):

        return traci.trafficlight.getIDList()

    def stop(self):

        if self.started:

            traci.close()
            print("SUMO Closed")

if __name__ == "__main__":

    BASE_DIR = os.path.dirname(os.path.dirname(__file__))

    CONFIG = os.path.join(
        BASE_DIR,
        "networks",
        "chennai",
        "gemini",
        "simulation.sumocfg"
    )

    sim = TraciController(CONFIG)

    sim.start()

    for step in range(20):

        sim.step()

        state = sim.get_simulation_state()

        print("="*80)

        print("Simulation Time :", state["stats"]["time"])

        print("Vehicle Count :", state["stats"]["vehicle_count"])

        print("Traffic Lights :", len(state["traffic_lights"]))

        if state["vehicles"]:

            print("\nFirst Vehicle")

            print(state["vehicles"][0])

    sim.stop()