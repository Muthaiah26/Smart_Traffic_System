import os
import sys
import math
import random
import xml.etree.ElementTree as ET
import numpy as np
try:
    import pyproj
except ImportError:
    pyproj = None
import sumolib
import traci
import traci.constants as tc
import shutil


def find_sumo_binary():
    """
    Locate SUMO executable in a platform-independent way.
    Priority:
    1. SUMO_BINARY
    2. SUMO_HOME/bin
    3. system PATH
    """
    configured_binary = os.environ.get("SUMO_BINARY")
    if configured_binary and os.path.isfile(configured_binary):
        binary_dir = os.path.dirname(os.path.dirname(configured_binary))
        os.environ.setdefault("SUMO_HOME", binary_dir)
        return configured_binary

    sumo_home = os.environ.get("SUMO_HOME")
    if sumo_home:
        executable = "sumo.exe" if os.name == "nt" else "sumo"
        candidate = os.path.join(sumo_home, "bin", executable)
        if os.path.isfile(candidate):
            return candidate

    executable = "sumo.exe" if os.name == "nt" else "sumo"
    binary = shutil.which(executable)
    if binary:
        binary_dir = os.path.dirname(binary)
        sumo_home = os.path.dirname(binary_dir)
        os.environ.setdefault("SUMO_HOME", sumo_home)
        return binary

    raise FileNotFoundError(
        "SUMO executable not found. Please install SUMO or set SUMO_HOME/SUMO_BINARY."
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
    """
    TraCI Controller for Eclipse SUMO
    - High performance TraCI subscriptions & vectorized NumPy coordinate transformation
    - 3D Traffic Signal Model with precomputed stop-line geometry
    - Warm start via SUMO state snapshots
    - Continuous demand injector with Chennai vehicle mix and diurnal traffic profiles
    - Emergency vehicle preemption & incident injection
    """

    def __init__(self, config_path):
        self.config_path = os.path.abspath(config_path)
        self.config_dir = os.path.dirname(self.config_path)
        self.sumoBinary = find_sumo_binary()

        print(f"SUMO Binary: {self.sumoBinary}")
        print(f"SUMO Config: {self.config_path}")

        self.started = False
        self.connected = False
        self._subscribed_vehicles = set()

        # Fast Vectorized Geo-Projection
        self._ox = 0.0
        self._oy = 0.0
        self._transformer = None
        self._init_geoprojection()

        # Static 3D Signal Geometry Cache
        self._signal_geometry = {}

        # Continuous Demand Injector Cache
        self._injection_routes = []
        self._load_injection_routes()
        self._injected_count = 0

        # Scenarios: Incidents and Emergency Preemption
        self._active_incidents = {}       # edge_id -> {start_time, duration, orig_speed}
        self._active_emergencies = {}     # veh_id -> {tl_id, start_time}
        self._ai_override_tls = {}        # tl_id -> duration
        self._audit_log = []

        # Operator Signal System & Safety Interlocks
        self.MIN_GREEN = 15.0             # Minimum legal green duration (seconds)
        self.MAX_GREEN = 90.0             # Maximum legal green duration (seconds)
        self.AMBER_CLEARANCE = 4.0        # Fixed amber clearance interval (seconds)
        self.ALL_RED_CLEARANCE = 2.0      # All-red clearance buffer (seconds)
        self.OVERRIDE_AUTO_EXPIRY = 120.0 # Auto-revert manual control to AI after 120s

        self._signal_modes = {}           # tl_id -> "AI ADAPTIVE", "FIXED-TIME", "MANUAL", "FLASHING AMBER", "ALL-RED"
        self._manual_overrides = {}       # tl_id -> state dict

        # Rolling Inflow / Outflow Trackers (last 60 seconds)
        self._inflow_history = []         # [(sim_time, count)]
        self._outflow_history = []        # [(sim_time, count)]
        self._inflow_rate = 0
        self._outflow_rate = 0

    def _init_geoprojection(self):
        """Precomputes pyproj Transformer from network.net.xml for vectorized conversions."""
        if pyproj is None:
            self._transformer = None
            return
        try:
            net_file = os.path.join(self.config_dir, "network.net.xml")
            if os.path.exists(net_file):
                net = sumolib.net.readNet(net_file)
                self._ox, self._oy = net.getLocationOffset()
                crs_from = net.getGeoProj()
                if crs_from and hasattr(crs_from, "crs"):
                    self._transformer = pyproj.Transformer.from_crs(crs_from.crs, "EPSG:4326", always_xy=True)
                print(f"[TraciController] Geo-projection initialized. Offset: ({self._ox:.2f}, {self._oy:.2f})")
        except Exception as exc:
            print(f"[TraciController] Warning initializing pyproj transformer: {exc}")
            self._transformer = None

    def _load_injection_routes(self):
        """Extracts valid route edge sequences from routes.rou.xml for continuous vehicle injection."""
        try:
            routes_file = os.path.join(self.config_dir, "routes.rou.xml")
            if not os.path.exists(routes_file):
                return

            routes = []
            for _, elem in ET.iterparse(routes_file, events=("end",)):
                if elem.tag == "route":
                    edges = elem.attrib.get("edges", "")
                    if edges:
                        routes.append(edges.split())
                    elem.clear()
                    if len(routes) >= 120:
                        break
            self._injection_routes = routes
            print(f"[TraciController] Loaded {len(self._injection_routes)} injection routes for continuous demand.")
        except Exception as exc:
            print(f"[TraciController] Error loading injection routes: {exc}")

    def start(self, use_warmstart=True):
        try:
            if traci.isConnected():
                traci.close()
        except Exception:
            pass

        try:
            cmd = [
                self.sumoBinary,
                "-c", self.config_path,
                "--step-length", "0.25",
                "--max-num-vehicles", "2500",
                "--time-to-teleport", "240",
                "--collision.action", "warn",
                "--collision.mingap-factor", "0.2",
                "--no-step-log", "true",
                "--no-warnings", "true",
                "--duration-log.disable", "true",
            ]

            # Warmstart snapshot support
            junction_name = os.path.basename(self.config_dir)
            warmstart_file = os.path.join(self.config_dir, f"warmstart_{junction_name}.xml")
            if use_warmstart and os.path.exists(warmstart_file):
                cmd.extend(["--load-state", warmstart_file])
                print(f"[TraciController] Loading warmstart state from {warmstart_file}")

            traci.start(cmd)
            self.connected = True
            self.started = True
            print("SUMO Started Successfully")

            # Setup custom vehicle types (e.g. Chennai auto-rickshaw, emergency vehicle)
            self._setup_vehicle_types()

            # Precompute static 3D Signal Head Geometry once at startup
            self._build_signal_geometry()

            # Ensure initial target population (900-1100) if network starts lower
            initial_count = len(traci.vehicle.getIDList())
            if initial_count < 920 and self._injection_routes:
                needed = min(350, 960 - initial_count)
                print(f"[TraciController] Seeding {needed} boundary vehicles to achieve target initial population 900-1100...")
                vtype_pool = (
                    ["motorcycle_motorcycle"] * 40 +
                    ["veh_passenger"] * 25 +
                    ["auto_auto"] * 15 +
                    ["bus_bus"] * 8 +
                    ["truck_truck"] * 6 +
                    ["emergency_ambulance"] * 1
                )
                for _ in range(needed):
                    self._injected_count += 1
                    veh_id = f"seed_{self._injected_count}"
                    route_idx = random.randint(0, len(self._injection_routes) - 1)
                    route_edges = self._injection_routes[route_idx]
                    vtype = random.choice(vtype_pool)
                    route_id = f"seed_route_{route_idx}"
                    try:
                        if route_id not in traci.route.getIDList():
                            traci.route.add(route_id, route_edges)
                        traci.vehicle.add(veh_id, route_id, typeID=vtype, depart="now")
                    except Exception:
                        pass
                # Step once to insert seeded vehicles
                traci.simulationStep()
                print(f"[TraciController] Network population now at {len(traci.vehicle.getIDList())} vehicles.")

            return True

        except Exception as e:
            self.connected = False
            self.started = False
            try:
                if traci.isConnected():
                    traci.close()
            except Exception:
                pass
            print(f"Failed to start SUMO: {e}")
            return False

    def _setup_vehicle_types(self):
        """
        Calibrates vehicle physics parameters to match real urban Chennai traffic flow:
        - Free-flow arterial speed: 30-45 km/h (8.3 - 12.5 m/s)
        - Junction approaches: 15-30 km/h (4.2 - 8.3 m/s)
        - Normal distribution speed factor, realistic acceleration/deceleration,
          minGap, tau, and dimensional bounds for two-wheelers, autos, cars, buses, trucks, emergency.
        """
        try:
            existing = set(traci.vehicletype.getIDList())
            base_type = "veh_passenger" if "veh_passenger" in existing else (list(existing)[0] if existing else None)

            # 1. Two-Wheeler / Motorcycle (agile, filters, lower minGap & tau)
            if "motorcycle_motorcycle" in existing:
                traci.vehicletype.setMaxSpeed("motorcycle_motorcycle", 12.5)    # 45 km/h
                traci.vehicletype.setSpeedFactor("motorcycle_motorcycle", 1.0)
                traci.vehicletype.setSpeedDeviation("motorcycle_motorcycle", 0.15)
                traci.vehicletype.setAccel("motorcycle_motorcycle", 3.2)
                traci.vehicletype.setDecel("motorcycle_motorcycle", 5.0)
                traci.vehicletype.setImperfection("motorcycle_motorcycle", 0.5)
                traci.vehicletype.setMinGap("motorcycle_motorcycle", 0.6)
                traci.vehicletype.setTau("motorcycle_motorcycle", 0.6)
                traci.vehicletype.setLength("motorcycle_motorcycle", 2.0)
                traci.vehicletype.setWidth("motorcycle_motorcycle", 0.9)
                traci.vehicletype.setColor("motorcycle_motorcycle", (168, 85, 247, 255))

            # 2. Chennai Auto-Rickshaw (Yellow three-wheeler)
            if "auto_auto" not in existing and base_type:
                traci.vehicletype.copy(base_type, "auto_auto")
            if "auto_auto" in traci.vehicletype.getIDList():
                traci.vehicletype.setMaxSpeed("auto_auto", 10.0)                # 36 km/h
                traci.vehicletype.setSpeedFactor("auto_auto", 0.95)
                traci.vehicletype.setSpeedDeviation("auto_auto", 0.12)
                traci.vehicletype.setAccel("auto_auto", 2.0)
                traci.vehicletype.setDecel("auto_auto", 4.0)
                traci.vehicletype.setImperfection("auto_auto", 0.6)
                traci.vehicletype.setMinGap("auto_auto", 0.8)
                traci.vehicletype.setTau("auto_auto", 0.8)
                traci.vehicletype.setLength("auto_auto", 2.8)
                traci.vehicletype.setWidth("auto_auto", 1.4)
                traci.vehicletype.setColor("auto_auto", (255, 195, 0, 255))

            # 3. Passenger Car (sedan/hatchback)
            if "veh_passenger" in existing:
                traci.vehicletype.setMaxSpeed("veh_passenger", 12.5)            # 45 km/h
                traci.vehicletype.setSpeedFactor("veh_passenger", 1.0)
                traci.vehicletype.setSpeedDeviation("veh_passenger", 0.12)
                traci.vehicletype.setAccel("veh_passenger", 2.4)
                traci.vehicletype.setDecel("veh_passenger", 4.5)
                traci.vehicletype.setImperfection("veh_passenger", 0.4)
                traci.vehicletype.setMinGap("veh_passenger", 1.5)
                traci.vehicletype.setTau("veh_passenger", 1.0)
                traci.vehicletype.setLength("veh_passenger", 4.5)
                traci.vehicletype.setWidth("veh_passenger", 1.8)
                traci.vehicletype.setColor("veh_passenger", (0, 229, 255, 255))

            # 4. MTC Bus (heavy transit bus)
            if "bus_bus" in existing:
                traci.vehicletype.setMaxSpeed("bus_bus", 9.7)                   # 35 km/h
                traci.vehicletype.setSpeedFactor("bus_bus", 0.85)
                traci.vehicletype.setSpeedDeviation("bus_bus", 0.10)
                traci.vehicletype.setAccel("bus_bus", 1.2)
                traci.vehicletype.setDecel("bus_bus", 3.2)
                traci.vehicletype.setImperfection("bus_bus", 0.3)
                traci.vehicletype.setMinGap("bus_bus", 2.0)
                traci.vehicletype.setTau("bus_bus", 1.3)
                traci.vehicletype.setLength("bus_bus", 11.5)
                traci.vehicletype.setWidth("bus_bus", 2.6)
                traci.vehicletype.setColor("bus_bus", (245, 158, 11, 255))

            # 5. Commercial Truck (heavy freight)
            if "truck_truck" in existing:
                traci.vehicletype.setMaxSpeed("truck_truck", 8.3)               # 30 km/h
                traci.vehicletype.setSpeedFactor("truck_truck", 0.80)
                traci.vehicletype.setSpeedDeviation("truck_truck", 0.10)
                traci.vehicletype.setAccel("truck_truck", 1.0)
                traci.vehicletype.setDecel("truck_truck", 2.8)
                traci.vehicletype.setImperfection("truck_truck", 0.3)
                traci.vehicletype.setMinGap("truck_truck", 2.5)
                traci.vehicletype.setTau("truck_truck", 1.5)
                traci.vehicletype.setLength("truck_truck", 8.5)
                traci.vehicletype.setWidth("truck_truck", 2.5)
                traci.vehicletype.setColor("truck_truck", (239, 68, 68, 255))

            # 6. Emergency Priority Vehicles
            if "emergency_ambulance" not in existing and base_type:
                traci.vehicletype.copy(base_type, "emergency_ambulance")
            if "emergency_ambulance" in traci.vehicletype.getIDList():
                traci.vehicletype.setMaxSpeed("emergency_ambulance", 16.6)      # 60 km/h
                traci.vehicletype.setSpeedFactor("emergency_ambulance", 1.35)
                traci.vehicletype.setAccel("emergency_ambulance", 3.8)
                traci.vehicletype.setDecel("emergency_ambulance", 5.5)
                traci.vehicletype.setMinGap("emergency_ambulance", 1.0)
                traci.vehicletype.setTau("emergency_ambulance", 0.7)
                traci.vehicletype.setLength("emergency_ambulance", 5.6)
                traci.vehicletype.setWidth("emergency_ambulance", 2.2)
                traci.vehicletype.setColor("emergency_ambulance", (255, 30, 30, 255))

            if "emergency_fire" not in existing and base_type:
                traci.vehicletype.copy(base_type, "emergency_fire")
            if "emergency_fire" in traci.vehicletype.getIDList():
                traci.vehicletype.setMaxSpeed("emergency_fire", 15.0)           # 54 km/h
                traci.vehicletype.setSpeedFactor("emergency_fire", 1.25)
                traci.vehicletype.setAccel("emergency_fire", 2.8)
                traci.vehicletype.setDecel("emergency_fire", 5.0)
                traci.vehicletype.setMinGap("emergency_fire", 1.2)
                traci.vehicletype.setTau("emergency_fire", 0.8)
                traci.vehicletype.setLength("emergency_fire", 8.5)
                traci.vehicletype.setWidth("emergency_fire", 2.6)
                traci.vehicletype.setColor("emergency_fire", (220, 38, 38, 255))

            # Calibrate any other existing types to urban bounds
            for vt in traci.vehicletype.getIDList():
                if vt.startswith("DEFAULT_"):
                    try:
                        traci.vehicletype.setMaxSpeed(vt, 11.1)                 # 40 km/h
                    except Exception:
                        pass

            print(f"[TraciController] Calibrated {len(traci.vehicletype.getIDList())} vehicle classes to urban Chennai parameters.")
        except Exception as exc:
            print(f"[TraciController] Setup vehicle types warning: {exc}")

    def _apply_weather_friction(self, rain_factor=0.0):
        """Dynamically adjusts friction, max speeds and headways during rain."""
        if rain_factor <= 0.0:
            return
        try:
            # Wet asphalt reduces speed limit and increases headway
            factor = max(0.70, 1.0 - (rain_factor * 0.25))
            for vt in ["motorcycle_motorcycle", "auto_auto", "veh_passenger", "bus_bus", "truck_truck"]:
                if vt in traci.vehicletype.getIDList():
                    orig_spd = traci.vehicletype.getMaxSpeed(vt)
                    traci.vehicletype.setMaxSpeed(vt, orig_spd * factor)
                    orig_gap = traci.vehicletype.getMinGap(vt)
                    traci.vehicletype.setMinGap(vt, orig_gap * 1.3)
        except Exception:
            pass

    def _build_signal_geometry(self):
        """
        Maps every character of traffic light state strings to its controlled lane's stop-line position.
        Calculates approaching lane heading and curbside pole offset in meters, then converts to lat/lon.
        Cached once per junction at startup for high performance.
        """
        self._signal_geometry.clear()
        try:
            for tl_id in traci.trafficlight.getIDList():
                links = traci.trafficlight.getControlledLinks(tl_id)
                lanes = traci.trafficlight.getControlledLanes(tl_id)
                heads = []

                for idx, link_list in enumerate(links):
                    in_lane = link_list[0][0] if link_list and link_list[0] else (lanes[idx] if idx < len(lanes) else None)
                    if not in_lane:
                        continue

                    try:
                        shape = traci.lane.getShape(in_lane)
                        if not shape:
                            continue
                        p_stop = shape[-1]
                        p_prev = shape[-2] if len(shape) > 1 else shape[-1]
                        dx = p_stop[0] - p_prev[0]
                        dy = p_stop[1] - p_prev[1]

                        # Lane heading in degrees (0 = North, 90 = East)
                        heading = (math.degrees(math.atan2(dx, dy)) + 360) % 360

                        # Curbside pole offset: 2.2m to the right-hand curb of oncoming traffic
                        curb_rad = math.radians((heading + 90) % 360)
                        pole_x = p_stop[0] + 2.2 * math.sin(curb_rad)
                        pole_y = p_stop[1] + 2.2 * math.cos(curb_rad)

                        # Geo-conversion
                        if self._transformer is not None:
                            lon, lat = self._transformer.transform(pole_x - self._ox, pole_y - self._oy)
                        else:
                            lon, lat = traci.simulation.convertGeo(pole_x, pole_y)

                        # Painted Stop Bar segment perpendicular to lane
                        perp_left = math.radians((heading - 90) % 360)
                        perp_right = math.radians((heading + 90) % 360)
                        hw = 1.65
                        sb_lx, sb_ly = p_stop[0] + hw * math.sin(perp_left), p_stop[1] + hw * math.cos(perp_left)
                        sb_rx, sb_ry = p_stop[0] + hw * math.sin(perp_right), p_stop[1] + hw * math.cos(perp_right)

                        # Approach flow lane segment (35m upstream)
                        rad_h = math.radians(heading)
                        app_ux = p_stop[0] - 35.0 * math.sin(rad_h)
                        app_uy = p_stop[1] - 35.0 * math.cos(rad_h)

                        if self._transformer is not None:
                            sblon1, sblat1 = self._transformer.transform(sb_lx - self._ox, sb_ly - self._oy)
                            sblon2, sblat2 = self._transformer.transform(sb_rx - self._ox, sb_ry - self._oy)
                            app_lon1, app_lat1 = self._transformer.transform(app_ux - self._ox, app_uy - self._oy)
                        else:
                            sblon1, sblat1 = traci.simulation.convertGeo(sb_lx, sb_ly)
                            sblon2, sblat2 = traci.simulation.convertGeo(sb_rx, sb_ry)
                            app_lon1, app_lat1 = traci.simulation.convertGeo(app_ux, app_uy)

                        heads.append({
                            "index": idx,
                            "lane_id": in_lane,
                            "x": pole_x,
                            "y": pole_y,
                            "latitude": float(lat),
                            "longitude": float(lon),
                            "heading": round(heading, 1),
                            "stop_bar": [[float(sblon1), float(sblat1)], [float(sblon2), float(sblat2)]],
                            "approach_path": [[float(app_lon1), float(app_lat1)], [float(lon), float(lat)]],
                        })
                    except Exception:
                        continue

                self._signal_geometry[tl_id] = heads
                for h in heads:
                    lid = h.get("lane_id")
                    if lid:
                        try:
                            traci.lane.subscribe(lid, [tc.LAST_STEP_VEHICLE_HALTING_NUMBER, tc.LAST_STEP_MEAN_SPEED])
                        except Exception:
                            pass
            print(f"[TraciController] Cached 3D geometry for {len(self._signal_geometry)} traffic lights.")
        except Exception as exc:
            print(f"[TraciController] Error building signal geometry: {exc}")

    def step(self, scenario_hour=12.0, rain_factor=0.0):
        """
        Advances the simulation by 1 step (0.25s).
        - Manages weather friction
        - Manages active emergency vehicle preemption
        - Manages active incidents
        - Continuously injects vehicles to maintain realistic diurnal traffic volume (~1000 vehicles)
        - Advances TraCI physics
        - Tracks rolling 60s inflow & outflow rates
        """
        sim_time = traci.simulation.getTime()

        # 1. Weather friction
        if rain_factor > 0:
            self._apply_weather_friction(rain_factor)

        # 2. Emergency Preemption Check
        self._process_emergency_preemption()

        # 3. Process Manual Overrides & Safety Clearance Intervals
        self._process_manual_interlocks(sim_time)

        # 4. Active Incidents Check
        self._process_active_incidents(sim_time)

        # 4. Continuous Traffic Injection (Maintains 900-1100 target population)
        self._inject_continuous_traffic(sim_time, scenario_hour, rain_factor)

        # 5. Subscribe to any newly entered vehicles
        current_ids = set(traci.vehicle.getIDList())
        for vehicle_id in current_ids - self._subscribed_vehicles:
            try:
                traci.vehicle.subscribe(vehicle_id, _VEHICLE_VARS)
            except traci.exceptions.TraCIException:
                pass
        self._subscribed_vehicles = current_ids

        # 6. Advance SUMO physics
        traci.simulationStep()

        # 7. Record Inflow and Outflow for rolling 60-second window
        try:
            dep = traci.simulation.getDepartedNumber()
            arr = traci.simulation.getArrivedNumber()
            self._inflow_history.append((sim_time, dep))
            self._outflow_history.append((sim_time, arr))

            cutoff = sim_time - 60.0
            while self._inflow_history and self._inflow_history[0][0] < cutoff:
                self._inflow_history.pop(0)
            while self._outflow_history and self._outflow_history[0][0] < cutoff:
                self._outflow_history.pop(0)

            self._inflow_rate = sum(c for _, c in self._inflow_history)
            self._outflow_rate = sum(c for _, c in self._outflow_history)
        except Exception:
            pass

    def _inject_continuous_traffic(self, sim_time, scenario_hour, rain_factor):
        """Spawns vehicles continuously based on Chennai vehicle mix and time-of-day demand."""
        if not self._injection_routes:
            return

        # Diurnal demand curve for Chennai (peak hours 8-10 AM & 5-8 PM)
        h = float(scenario_hour) % 24.0
        if 0 <= h < 5:
            demand = 0.40  # Late night baseline
        elif 5 <= h < 7:
            demand = 0.70  # Early morning
        elif 7 <= h < 11:
            demand = 1.30  # Morning peak
        elif 11 <= h < 16:
            demand = 0.90  # Midday
        elif 16 <= h < 21:
            demand = 1.35  # Evening peak
        else:
            demand = 0.55  # Night

        # Rain friction: reduces demand and inflow by ~25%
        demand *= max(0.65, 1.0 - (rain_factor * 0.25))

        # Dynamic population balancing around target (~1000 vehicles, 850 - 1250)
        active_count = len(traci.vehicle.getIDList())
        target_pop = int(1000 * (0.85 + 0.3 * (demand - 0.7)))
        deficit = target_pop - active_count

        if deficit > 60:
            spawn_count = 2 if deficit > 180 else 1
            spawn_prob = min(0.95, 0.45 * demand + 0.35)
        elif deficit < -60:
            spawn_count = 1
            spawn_prob = max(0.05, 0.15 * demand - 0.15)
        else:
            spawn_count = 1
            spawn_prob = 0.32 * demand

        if random.random() >= spawn_prob:
            return

        # Calibrated Chennai vehicle mix:
        # Two-wheelers ~40%, Cars ~25%, Autos ~15%, Buses ~8%, Trucks ~6%, Emergency ~1%
        vtype_pool = (
            ["motorcycle_motorcycle"] * 40 +
            ["veh_passenger"] * 25 +
            ["auto_auto"] * 15 +
            ["bus_bus"] * 8 +
            ["truck_truck"] * 6 +
            ["emergency_ambulance"] * 1
        )

        for _ in range(spawn_count):
            self._injected_count += 1
            veh_id = f"inj_{int(sim_time)}_{self._injected_count}"
            route_idx = random.randint(0, len(self._injection_routes) - 1)
            route_edges = self._injection_routes[route_idx]
            vtype = random.choice(vtype_pool)

            route_id = f"inj_route_{route_idx}"
            try:
                if route_id not in traci.route.getIDList():
                    traci.route.add(route_id, route_edges)
                traci.vehicle.add(veh_id, route_id, typeID=vtype, depart="now")
            except traci.exceptions.TraCIException:
                pass

    def inject_emergency_vehicle(self, vtype="ambulance"):
        """
        Injects an ambulance or fire engine with immediate signal preemption.
        """
        if not self._injection_routes:
            return False

        sim_time = traci.simulation.getTime()
        veh_id = f"EV_{vtype.upper()}_{int(sim_time)}"
        type_id = "emergency_ambulance" if "amb" in vtype.lower() else "emergency_fire"
        route_idx = random.randint(0, min(10, len(self._injection_routes) - 1))
        route_edges = self._injection_routes[route_idx]
        route_id = f"ev_route_{route_idx}"

        try:
            if route_id not in traci.route.getIDList():
                traci.route.add(route_id, route_edges)
            traci.vehicle.add(veh_id, route_id, typeID=type_id, depart="now")
            traci.vehicle.setColor(veh_id, (255, 0, 0, 255))
            traci.vehicle.setSpeedFactor(veh_id, 1.5)

            # Find target traffic light on this route
            target_tl = traci.trafficlight.getIDList()[0] if traci.trafficlight.getIDList() else None
            self._active_emergencies[veh_id] = {
                "type": vtype,
                "tl_id": target_tl,
                "injected_at": sim_time,
                "status": "APPROACHING",
            }
            log_msg = f"[EMERGENCY PREEMPTION] {vtype.title()} {veh_id} injected. Approaching corridor to {target_tl}."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "CRITICAL"})
            print(log_msg)
            return True
        except Exception as exc:
            print(f"[TraciController] Emergency injection error: {exc}")
            return False

    def _process_emergency_preemption(self):
        """Forces signals to green for approaching emergency vehicles."""
        if not self._active_emergencies:
            return

        to_remove = []
        active_veh_ids = set(traci.vehicle.getIDList())

        for ev_id, info in self._active_emergencies.items():
            if ev_id not in active_veh_ids:
                to_remove.append(ev_id)
                continue

            tl_id = info.get("tl_id")
            if not tl_id or tl_id not in traci.trafficlight.getIDList():
                continue

            try:
                lane_id = traci.vehicle.getLaneID(ev_id)
                links = traci.trafficlight.getControlledLinks(tl_id)
                target_head_idx = None
                for idx, link_group in enumerate(links):
                    for link in link_group:
                        if link[0] == lane_id:
                            target_head_idx = idx
                            break
                    if target_head_idx is not None:
                        break

                # Switch phase to one that grants green to this head
                if target_head_idx is not None:
                    curr_state = list(traci.trafficlight.getRedYellowGreenState(tl_id))
                    if curr_state[target_head_idx] not in ("g", "G"):
                        curr_state[target_head_idx] = "G"
                        traci.trafficlight.setRedYellowGreenState(tl_id, "".join(curr_state))
                        info["status"] = "PREEMPTION_ACTIVE"
            except Exception:
                pass

        for ev_id in to_remove:
            sim_time = traci.simulation.getTime()
            log_msg = f"[EMERGENCY CLEARED] Emergency vehicle {ev_id} cleared junction. Normal AI signal control restored."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
            del self._active_emergencies[ev_id]

    def inject_incident(self, edge_id=None, duration=90):
        """
        Simulates an incident (stalled vehicle / lane obstruction) reducing capacity on an edge.
        """
        sim_time = traci.simulation.getTime()
        try:
            edges = traci.edge.getIDList()
            if not edge_id or edge_id not in edges:
                # Pick a busy edge
                edge_id = edges[len(edges) // 2]

            lane_id = f"{edge_id}_0"
            orig_speed = traci.lane.getMaxSpeed(lane_id)
            # Reduce speed to simulate heavy choke / obstruction
            traci.lane.setMaxSpeed(lane_id, 0.5)

            self._active_incidents[edge_id] = {
                "lane_id": lane_id,
                "orig_speed": orig_speed,
                "start_time": sim_time,
                "duration": duration,
                "description": f"Vehicle breakdown on {edge_id}",
            }
            log_msg = f"[INCIDENT REPORTED] Stalled vehicle on edge {edge_id}. Lane choked for {duration}s. AI advisory reroute triggered."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "WARNING"})
            print(log_msg)
            return True
        except Exception as exc:
            print(f"[TraciController] Incident injection error: {exc}")
            return False

    def _process_active_incidents(self, sim_time):
        """Restores edge speeds once incident duration elapses."""
        if not self._active_incidents:
            return

        cleared = []
        for edge_id, inc in self._active_incidents.items():
            if sim_time - inc["start_time"] >= inc["duration"]:
                try:
                    traci.lane.setMaxSpeed(inc["lane_id"], inc["orig_speed"])
                    log_msg = f"[INCIDENT RESOLVED] Obstruction cleared on {edge_id}. Full capacity restored."
                    self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
                    print(log_msg)
                except Exception:
                    pass
                cleared.append(edge_id)

        for edge_id in cleared:
            del self._active_incidents[edge_id]

    def get_vehicle_data(self):
        """
        High-speed vectorized coordinate conversion for all subscribed vehicles.
        Uses pyproj Transformer and NumPy array batching instead of individual TraCI round-trips.
        """
        results = traci.vehicle.getAllSubscriptionResults()
        if not results:
            return []

        ids = list(results.keys())
        coords = np.array([results[vid].get(tc.VAR_POSITION, (0.0, 0.0)) for vid in ids], dtype=float)

        if self._transformer is not None:
            proj_xs = coords[:, 0] - self._ox
            proj_ys = coords[:, 1] - self._oy
            lons, lats = self._transformer.transform(proj_xs, proj_ys)
        else:
            # Fallback to single-call convertGeo if transformer is unavailable
            lons = []
            lats = []
            for c in coords:
                lon, lat = traci.simulation.convertGeo(c[0], c[1])
                lons.append(lon)
                lats.append(lat)

        vehicles = []
        for i, vid in enumerate(ids):
            data = results[vid]
            vtype = data.get(tc.VAR_TYPE, "")
            vehicles.append({
                "id": vid,
                "x": float(coords[i, 0]),
                "y": float(coords[i, 1]),
                "latitude": float(lats[i]),
                "longitude": float(lons[i]),
                "speed": float(data.get(tc.VAR_SPEED, 0.0)),
                "road": str(data.get(tc.VAR_ROAD_ID, "")),
                "lane": str(data.get(tc.VAR_LANE_ID, "")),
                "angle": float(data.get(tc.VAR_ANGLE, 0.0)),
                "type": str(vtype),
            })

        return vehicles

    def get_traffic_light_data(self):
        """
        Returns rich traffic light states with 3D signal heads, stop-line positions,
        active lamp illumination, remaining countdown, and AI override highlights.
        """
        lights = []
        sim_time = traci.simulation.getTime()
        try:
            lane_subs = traci.lane.getAllSubscriptionResults() or {}
        except Exception:
            lane_subs = {}

        for light in traci.trafficlight.getIDList():
            try:
                state_str = traci.trafficlight.getRedYellowGreenState(light)
                phase_idx = traci.trafficlight.getPhase(light)
                next_switch = traci.trafficlight.getNextSwitch(light)
                remaining = max(0.0, round(float(next_switch - sim_time), 1))

                is_ai_override = light in self._ai_override_tls
                mode = self._signal_modes.get(light, "AI ADAPTIVE")
                is_manual = (mode == "MANUAL" or light in self._manual_overrides)
                cached_heads = self._signal_geometry.get(light, [])
                heads_payload = []

                for head in cached_heads:
                    idx = head["index"]
                    char = state_str[idx] if idx < len(state_str) else "o"
                    lane_id = head.get("lane_id", "")

                    # Map SUMO states: r/R = red, y/Y = amber, g/G = green, u = red+amber, o/O = off
                    lamp_red = char in ("r", "R", "u")
                    lamp_amber = char in ("y", "Y", "u")
                    lamp_green = char in ("g", "G")

                    if lamp_green:
                        active_color = "green"
                    elif lamp_amber:
                        active_color = "amber"
                    elif lamp_red:
                        active_color = "red"
                    else:
                        active_color = "off"

                    # Real-time approach lane queue & flow metrics (from single batch subscription)
                    lane_data = lane_subs.get(lane_id)
                    if lane_data is not None:
                        queue_len = int(lane_data.get(tc.LAST_STEP_VEHICLE_HALTING_NUMBER, 0))
                        lane_spd = round(float(lane_data.get(tc.LAST_STEP_MEAN_SPEED, 0.0)) * 3.6, 1)
                    else:
                        queue_len = 0
                        lane_spd = 0.0
                        try:
                            queue_len = traci.lane.getLastStepHaltingNumber(lane_id)
                            lane_spd = round(traci.lane.getLastStepMeanSpeed(lane_id) * 3.6, 1)
                        except Exception:
                            pass

                    congestion = "QUEUED" if queue_len >= 3 or (lane_spd < 4.0 and queue_len > 0) else ("DENSE" if queue_len > 0 or lane_spd < 15.0 else "FREE FLOW")

                    heads_payload.append({
                        "index": idx,
                        "lane_id": lane_id,
                        "latitude": head["latitude"],
                        "longitude": head["longitude"],
                        "heading": head["heading"],
                        "state_char": char,
                        "lamp_red": lamp_red,
                        "lamp_amber": lamp_amber,
                        "lamp_green": lamp_green,
                        "active_color": active_color,
                        "countdown": remaining,
                        "is_ai_override": is_ai_override,
                        "is_manual": is_manual,
                        "queue_length": queue_len,
                        "lane_speed_kmh": lane_spd,
                        "congestion": congestion,
                        "stop_bar": head.get("stop_bar", []),
                        "approach_path": head.get("approach_path", []),
                    })

                info = {
                    "id": light,
                    "phase": phase_idx,
                    "next_phase": (phase_idx + 1) % max(1, len(traci.trafficlight.getAllProgramLogics(light)[0].phases) if traci.trafficlight.getAllProgramLogics(light) else 8),
                    "mode": mode,
                    "is_manual": is_manual,
                    "remaining_duration": remaining,
                    "state": state_str,
                    "heads": heads_payload,
                    "is_ai_override": is_ai_override,
                }
                lights.append(info)
            except traci.exceptions.TraCIException:
                continue

        return lights

    def _process_manual_interlocks(self, sim_time):
        """Processes manual phase transitions with enforced amber/all-red clearances and auto-expiry."""
        for tl_id, ov in list(self._manual_overrides.items()):
            # 1. State machine for safe phase forcing
            if ov.get("mode") == "TRANSITION":
                stage = ov.get("stage")
                stage_end = ov.get("stage_end", 0)
                target_p = ov.get("target_phase", 0)
                hold_d = ov.get("hold_duration", 45.0)

                try:
                    curr_state = traci.trafficlight.getRedYellowGreenState(tl_id)
                    if stage == "AMBER" and sim_time >= stage_end:
                        # Switch to ALL-RED clearance interval (2.0s)
                        all_red = "r" * len(curr_state)
                        traci.trafficlight.setRedYellowGreenState(tl_id, all_red)
                        traci.trafficlight.setPhaseDuration(tl_id, self.ALL_RED_CLEARANCE)
                        ov["stage"] = "ALL_RED"
                        ov["stage_end"] = sim_time + self.ALL_RED_CLEARANCE
                    elif stage == "ALL_RED" and sim_time >= stage_end:
                        # Safe clearance completed. Restore default multi-phase program before engaging target green phase
                        try:
                            logics = traci.trafficlight.getAllProgramLogics(tl_id)
                            base_prog = next((lg.programID for lg in logics if getattr(lg, "programID", "") != "online"), "0")
                            traci.trafficlight.setProgram(tl_id, base_prog)
                        except Exception:
                            traci.trafficlight.setProgram(tl_id, "0")
                        traci.trafficlight.setPhase(tl_id, target_p)
                        traci.trafficlight.setPhaseDuration(tl_id, hold_d)
                        ov["mode"] = "HOLD"
                        ov.pop("stage", None)
                        ov.pop("stage_end", None)
                        log_msg = f"[PHASE ENGAGED] Controller {tl_id}: Phase {target_p} engaged safely after clearance."
                        self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
                except Exception:
                    pass

            # 2. Check 120s auto-expiry timer
            expiry = ov.get("expiry_time", float('inf'))
            if sim_time >= expiry:
                self._signal_modes[tl_id] = "AI ADAPTIVE"
                self._manual_overrides.pop(tl_id, None)
                log_msg = f"[SAFETY INTERLOCK] Manual override expired (120s limit). Controller {tl_id} returned to AI ADAPTIVE."
                self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "WARNING"})

    def set_signal_mode(self, tl_id, mode):
        """Sets control mode for a junction controller (AI ADAPTIVE, FIXED-TIME, MANUAL, FLASHING AMBER, ALL-RED, RL_AGENT)."""
        valid_modes = ["AI ADAPTIVE", "FIXED-TIME", "MANUAL", "FLASHING AMBER", "ALL-RED", "RL_AGENT"]
        mode_upper = mode.upper().strip()
        if mode_upper not in valid_modes:
            return {"success": False, "message": f"Invalid mode '{mode}'. Choose from {valid_modes}"}

        sim_time = traci.simulation.getTime()
        self._signal_modes[tl_id] = mode_upper

        try:
            if mode_upper == "FLASHING AMBER":
                curr_state = traci.trafficlight.getRedYellowGreenState(tl_id)
                traci.trafficlight.setRedYellowGreenState(tl_id, "y" * len(curr_state))
                traci.trafficlight.setPhaseDuration(tl_id, 3600.0)
            elif mode_upper == "ALL-RED":
                curr_state = traci.trafficlight.getRedYellowGreenState(tl_id)
                traci.trafficlight.setRedYellowGreenState(tl_id, "r" * len(curr_state))
                traci.trafficlight.setPhaseDuration(tl_id, 3600.0)
            elif mode_upper in ("AI ADAPTIVE", "RL_AGENT"):
                self._manual_overrides.pop(tl_id, None)
                traci.trafficlight.setProgram(tl_id, "0")
            elif mode_upper == "FIXED-TIME":
                self._manual_overrides.pop(tl_id, None)
                self._ai_override_tls.pop(tl_id, None)
                traci.trafficlight.setProgram(tl_id, "0")
            elif mode_upper == "MANUAL":
                self._manual_overrides[tl_id] = {
                    "mode": "MANUAL",
                    "expiry_time": sim_time + self.OVERRIDE_AUTO_EXPIRY,
                }

            log_msg = f"[SIGNAL MODE CHANGE] Controller {tl_id} switched to {mode_upper}."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
            return {"success": True, "message": log_msg, "mode": mode_upper}
        except Exception as exc:
            return {"success": False, "message": f"Mode switch failed: {exc}"}

    def apply_rl_phase(self, tl_id, target_phase):
        """
        Applies RL agent phase selection via strict safety interlocks:
        - If target_phase == current_phase: extends green (up to MAX_GREEN).
        - If target_phase != current_phase: executes 4s Amber -> 2s All-Red -> Target Green.
        """
        sim_time = traci.simulation.getTime()
        try:
            target_phase = int(target_phase)
            curr_phase = traci.trafficlight.getPhase(tl_id)

            if curr_phase == target_phase:
                next_switch = traci.trafficlight.getNextSwitch(tl_id)
                rem = max(0.0, next_switch - sim_time)
                clamped = max(self.MIN_GREEN, min(self.MAX_GREEN, rem + 5.0))
                traci.trafficlight.setPhaseDuration(tl_id, clamped)
                self._ai_override_tls[tl_id] = clamped
                return {"success": True, "message": f"RL extended Phase {curr_phase} to {clamped:.1f}s"}

            # Transitioning to new phase: check if currently clearing
            ov = self._manual_overrides.get(tl_id)
            if ov and ov.get("mode") == "TRANSITION":
                return {"success": False, "message": "Clearance interval active; RL change deferred."}

            # Enforce clearance: 4s Amber -> 2s All-Red -> Target Green
            curr_state = traci.trafficlight.getRedYellowGreenState(tl_id)
            amber_state = "".join(['y' if ch in ('G', 'g') else ('r' if ch in ('y', 'Y', 'r', 'R') else ch) for ch in curr_state])
            traci.trafficlight.setRedYellowGreenState(tl_id, amber_state)
            traci.trafficlight.setPhaseDuration(tl_id, self.AMBER_CLEARANCE)

            self._manual_overrides[tl_id] = {
                "mode": "TRANSITION",
                "target_phase": target_phase,
                "stage": "AMBER",
                "stage_end": sim_time + self.AMBER_CLEARANCE,
                "hold_duration": 45.0,
                "expiry_time": sim_time + self.OVERRIDE_AUTO_EXPIRY
            }

            log_msg = f"[RL AGENT] Controller {tl_id}: Transitioning to Phase {target_phase} via {self.AMBER_CLEARANCE}s safety clearance."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
            return {"success": True, "message": log_msg}
        except Exception as exc:
            return {"success": False, "message": f"RL apply phase failed: {exc}"}

    def force_phase(self, tl_id, target_phase):
        """Forces a specific phase with mandatory safety clearance interlocks: 4s Amber -> 2s All-Red -> Target Green."""
        sim_time = traci.simulation.getTime()
        try:
            target_phase = int(target_phase)
            curr_phase = traci.trafficlight.getPhase(tl_id)
            if curr_phase == target_phase:
                return {"success": True, "message": f"Phase {target_phase} is already active on {tl_id}."}

            self._signal_modes[tl_id] = "MANUAL"
            curr_state = traci.trafficlight.getRedYellowGreenState(tl_id)
            amber_state = "".join(['y' if ch in ('G', 'g') else ('r' if ch in ('y', 'Y', 'r', 'R') else ch) for ch in curr_state])
            traci.trafficlight.setRedYellowGreenState(tl_id, amber_state)
            traci.trafficlight.setPhaseDuration(tl_id, self.AMBER_CLEARANCE)

            self._manual_overrides[tl_id] = {
                "mode": "TRANSITION",
                "target_phase": target_phase,
                "stage": "AMBER",
                "stage_end": sim_time + self.AMBER_CLEARANCE,
                "hold_duration": 45.0,
                "expiry_time": sim_time + self.OVERRIDE_AUTO_EXPIRY
            }

            log_msg = f"[OPERATOR FORCE PHASE] Controller {tl_id}: Transitioning to Phase {target_phase} via {self.AMBER_CLEARANCE}s safety clearance."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "WARNING"})
            return {"success": True, "message": log_msg}
        except Exception as exc:
            return {"success": False, "message": f"Force phase failed: {exc}"}

    def extend_green(self, tl_id, delta_seconds):
        """Adjusts green duration (+/-5s) within safety bounds [15s, 90s]. Rejects adjustment during clearance intervals."""
        sim_time = traci.simulation.getTime()
        try:
            state_str = traci.trafficlight.getRedYellowGreenState(tl_id)
            has_green = 'G' in state_str or 'g' in state_str
            is_yellow = 'y' in state_str.lower() and not has_green

            if not has_green or is_yellow:
                msg = "Safety interlock: Cannot modify duration during amber/red clearance intervals."
                self._audit_log.append({"time": sim_time, "event": f"[REJECTED] {msg}", "severity": "WARNING"})
                return {"success": False, "message": msg}

            next_switch = traci.trafficlight.getNextSwitch(tl_id)
            curr_rem = max(0.0, next_switch - sim_time)
            new_duration = curr_rem + float(delta_seconds)

            # Hard safety limits
            clamped = max(self.MIN_GREEN, min(self.MAX_GREEN, new_duration))
            traci.trafficlight.setPhaseDuration(tl_id, clamped)
            self._ai_override_tls[tl_id] = clamped

            self._signal_modes[tl_id] = "MANUAL"
            self._manual_overrides[tl_id] = {
                "mode": "MANUAL",
                "expiry_time": sim_time + self.OVERRIDE_AUTO_EXPIRY
            }

            diff = clamped - curr_rem
            sign = "+" if diff >= 0 else ""
            log_msg = f"[GREEN ADJUSTMENT] Controller {tl_id}: Adjusted by {sign}{diff:.1f}s (New duration: {clamped:.1f}s, bounds [15s, 90s])."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
            return {"success": True, "message": log_msg, "remaining": clamped}
        except Exception as exc:
            return {"success": False, "message": f"Green adjustment failed: {exc}"}

    def release_control(self, tl_id):
        """Releases manual control back to AI ADAPTIVE mode."""
        sim_time = traci.simulation.getTime()
        self._signal_modes[tl_id] = "AI ADAPTIVE"
        self._manual_overrides.pop(tl_id, None)
        try:
            traci.trafficlight.setProgram(tl_id, "0")
        except Exception:
            pass
        log_msg = f"[CONTROL RELEASED] Controller {tl_id}: Restored AI ADAPTIVE control."
        self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
        return {"success": True, "message": log_msg}

    def trigger_preemption(self, tl_id, approach_lane=None):
        """Triggers emergency priority corridor for approaching emergency vehicles."""
        sim_time = traci.simulation.getTime()
        res = self.force_phase(tl_id, 0)
        log_msg = f"[EMERGENCY CORRIDOR] Preemption engaged for {tl_id} ({approach_lane or 'Main corridor'})."
        self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "CRITICAL"})
        return res

    def clear_incident(self, edge_id=None):
        """Clears an active incident and restores full roadway capacity."""
        sim_time = traci.simulation.getTime()
        if not self._active_incidents:
            return {"success": True, "message": "No active incidents to clear."}
        target = edge_id if (edge_id and edge_id in self._active_incidents) else list(self._active_incidents.keys())[0]
        inc = self._active_incidents.pop(target, None)
        if inc:
            try:
                traci.lane.setMaxSpeed(inc["lane_id"], inc["orig_speed"])
            except Exception:
                pass
            log_msg = f"[INCIDENT CLEARED] Obstruction on edge {target} removed. Full capacity restored."
            self._audit_log.append({"time": sim_time, "event": log_msg, "severity": "INFO"})
            return {"success": True, "message": log_msg}
        return {"success": False, "message": "Incident not found."}

    def get_signal_mode(self, tl_id):
        return self._signal_modes.get(tl_id, "AI ADAPTIVE")

    def get_simulation_stats(self):
        stats = {
            "time": traci.simulation.getTime(),
            "vehicle_count": len(traci.vehicle.getIDList()),
            "arrived": traci.simulation.getArrivedNumber(),
            "departed": traci.simulation.getDepartedNumber(),
            "waiting": traci.simulation.getMinExpectedNumber(),
            "active_incidents": len(self._active_incidents),
            "emergency_vehicles": len(self._active_emergencies),
            "inflow_per_minute": int(self._inflow_rate),
            "outflow_per_minute": int(self._outflow_rate),
            "throughput_per_minute": int(self._outflow_rate),
        }
        return stats

    def get_simulation_state(self):
        state = {
            "stats": self.get_simulation_stats(),
            "vehicles": self.get_vehicle_data(),
            "traffic_lights": self.get_traffic_light_data(),
            "incidents": list(self._active_incidents.values()),
            "emergencies": list(self._active_emergencies.values()),
            "audit_log": list(self._audit_log[-20:]),
        }
        return state

    def set_signal_duration(self, traffic_light_id, duration):
        traci.trafficlight.setPhaseDuration(traffic_light_id, float(duration))
        self._ai_override_tls[traffic_light_id] = float(duration)

    def get_simulation_time(self):
        return traci.simulation.getTime()

    def get_vehicle_ids(self):
        return traci.vehicle.getIDList()

    def get_vehicle_count(self):
        return len(traci.vehicle.getIDList())

    def get_traffic_light_ids(self):
        return traci.trafficlight.getIDList()

    def get_audit_log(self):
        return list(self._audit_log)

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
            self._active_incidents.clear()
            self._active_emergencies.clear()
            self._ai_override_tls.clear()
            print("SUMO Connection Closed Cleanly")
        return True
