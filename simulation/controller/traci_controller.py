import os
import sys
import traci
import traci.constants as tc
import sumolib
import shutil


def find_sumo_binary():
    """
    Locate SUMO executable in a platform-independent way.

    Priority:
    1. SUMO_BINARY
    2. SUMO_HOME/bin
    3. system PATH
    """

    # --------------------------------------------------
    # 1. Explicit SUMO_BINARY
    # --------------------------------------------------

    configured_binary = os.environ.get("SUMO_BINARY")

    if configured_binary and os.path.isfile(configured_binary):

        binary_dir = os.path.dirname(
            os.path.dirname(configured_binary)
        )

        os.environ.setdefault(
            "SUMO_HOME",
            binary_dir
        )

        return configured_binary

    # --------------------------------------------------
    # 2. SUMO_HOME
    # --------------------------------------------------

    sumo_home = os.environ.get("SUMO_HOME")

    if sumo_home:

        executable = (
            "sumo.exe"
            if os.name == "nt"
            else "sumo"
        )

        candidate = os.path.join(
            sumo_home,
            "bin",
            executable
        )

        if os.path.isfile(candidate):
            return candidate

    # --------------------------------------------------
    # 3. PATH
    # --------------------------------------------------

    executable = (
        "sumo.exe"
        if os.name == "nt"
        else "sumo"
    )

    binary = shutil.which(executable)

    if binary:

        # Derive SUMO_HOME from:
        #
        # /SUMO_HOME/bin/sumo
        #
        binary_dir = os.path.dirname(binary)
        sumo_home = os.path.dirname(binary_dir)

        os.environ.setdefault(
            "SUMO_HOME",
            sumo_home
        )

        return binary

    # --------------------------------------------------
    # Nothing found
    # --------------------------------------------------

    raise FileNotFoundError(
        "SUMO executable not found. "
        "Please install SUMO or set SUMO_HOME/SUMO_BINARY."
    )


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

        self.config_path = os.path.abspath(config_path)

        self.sumoBinary = find_sumo_binary()

        print(f"SUMO Binary: {self.sumoBinary}")
        print(f"SUMO Config: {self.config_path}")

        self.started = False
        self.connected = False
        self._subscribed_vehicles = set()

    def start(self):

        try:

            # Clean up any previous connection
            if traci.isConnected():
                traci.close()

        except Exception:
            pass

        try:

            traci.start([
                self.sumoBinary,
                "-c",
                self.config_path
            ])

            self.connected = True

            print("SUMO Started Successfully")

            return True

        except Exception as e:

            self.connected = False

            try:
                if traci.isConnected():
                    traci.close()
            except Exception:
                pass

            print(f"Failed to start SUMO: {e}")

            return False

    def step(self):
        # 1. Subscribe to new vehicles before the step so data is ready immediately
        current_ids = set(traci.vehicle.getIDList())
        for vehicle_id in current_ids - self._subscribed_vehicles:
            traci.vehicle.subscribe(vehicle_id, _VEHICLE_VARS)
        self._subscribed_vehicles = current_ids

        # 2. Advance the simulation by 1 step
        traci.simulationStep()

    def get_vehicle_data(self):
        vehicles = []

       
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
        try:
            if traci.isLoaded():
                traci.close()
        except Exception as e:
            print(f"TraCI close warning: {e}")
        finally:
            self.connected = False
            self.started = False
            self._subscribed_vehicles.clear()
            print("SUMO Connection Closed Cleanly")
        return True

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