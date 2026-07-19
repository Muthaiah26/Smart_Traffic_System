import os
import sys
import traci
import traci.constants as tc
import sumolib


_VEHICLE_VARS = [
    tc.VAR_POSITION,
    tc.VAR_SPEED,
    tc.VAR_ROAD_ID,
    tc.VAR_LANE_ID,
    tc.VAR_ANGLE,
    tc.VAR_TYPE,
]


class TraciController:

    def __init__(self, config_path):

        self.config_path = config_path
        self.sumoBinary = "sumo"
        self.started = False

        # Vehicles we've already subscribed. Once subscribed, TraCI
        # attaches this vehicle's requested values to every future
        # simulationStep() reply automatically -- reading them back is
        # then a single batched call with NO extra per-vehicle
        # round-trip, and we never need to re-subscribe an existing
        # vehicle on later steps.
        self._subscribed_vehicles = set()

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

        # Subscribe any newly-departed vehicle we haven't seen yet. This
        # is the ONLY per-vehicle call left in the whole pipeline, and it
        # only fires once per vehicle for its entire lifetime -- new
        # vehicles are a small fraction of total count each frame, unlike
        # before where EVERY vehicle needed 6 calls EVERY step.
        current_ids = set(traci.vehicle.getIDList())
        for vehicle_id in current_ids - self._subscribed_vehicles:
            traci.vehicle.subscribe(vehicle_id, _VEHICLE_VARS)

        # Drop bookkeeping for vehicles that have left so this set
        # doesn't grow unbounded over a long run.
        self._subscribed_vehicles = current_ids

    def get_vehicle_data(self):
        vehicles = []

        # ONE call returns cached values for every subscribed vehicle --
        # this replaces what used to be 6 round-trips PER vehicle PER step.
        results = traci.vehicle.getAllSubscriptionResults()

        for vehicle_id, data in results.items():
            try:
                x, y = data[tc.VAR_POSITION]
                lon, lat = traci.simulation.convertGeo(x, y)
                vehicle = {
                    "id": vehicle_id,
                    "x": x,
                    "y": y,
                    "latitude": lat,
                    "longitude": lon,
                    "speed": data.get(tc.VAR_SPEED, 0.0),
                    "road": data.get(tc.VAR_ROAD_ID, ""),
                    "lane": data.get(tc.VAR_LANE_ID, ""),
                    "angle": data.get(tc.VAR_ANGLE, 0.0),
                    "type": data.get(tc.VAR_TYPE, ""),
                }
                vehicles.append(vehicle)
            except (KeyError, traci.exceptions.TraCIException):
                # Subscription data not populated yet for a vehicle that
                # just departed this exact step -- skip it, it'll have
                # data on the next step.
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