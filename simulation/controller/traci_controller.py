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
        """Configures distinct vehicle classes including Chennai auto-rickshaws and emergency vehicles."""
        try:
            existing = set(traci.vehicletype.getIDList())
            base_type = "veh_passenger" if "veh_passenger" in existing else (list(existing)[0] if existing else None)
            if not base_type:
                return

            # Auto-rickshaw (Yellow three-wheeler)
            if "auto_auto" not in existing:
                traci.vehicletype.copy(base_type, "auto_auto")
                traci.vehicletype.setLength("auto_auto", 2.8)
                traci.vehicletype.setWidth("auto_auto", 1.4)
                traci.vehicletype.setColor("auto_auto", (255, 195, 0, 255))

            # Emergency Ambulance (Red priority vehicle)
            if "emergency_ambulance" not in existing:
                traci.vehicletype.copy(base_type, "emergency_ambulance")
                traci.vehicletype.setColor("emergency_ambulance", (255, 30, 30, 255))
                traci.vehicletype.setSpeedFactor("emergency_ambulance", 1.4)

            # Emergency Fire Engine (Heavy red vehicle)
            if "emergency_fire" not in existing:
                traci.vehicletype.copy(base_type, "emergency_fire")
                traci.vehicletype.setLength("emergency_fire", 8.5)
                traci.vehicletype.setWidth("emergency_fire", 2.6)
                traci.vehicletype.setColor("emergency_fire", (220, 38, 38, 255))
                traci.vehicletype.setSpeedFactor("emergency_fire", 1.3)
        except Exception as exc:
            print(f"[TraciController] Setup vehicle types warning: {exc}")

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

                        heads.append({
                            "index": idx,
                            "lane_id": in_lane,
                            "x": pole_x,
                            "y": pole_y,
                            "latitude": float(lat),
                            "longitude": float(lon),
                            "heading": round(heading, 1),
                        })
                    except Exception:
                        continue

                self._signal_geometry[tl_id] = heads
            print(f"[TraciController] Cached 3D geometry for {len(self._signal_geometry)} traffic lights.")
        except Exception as exc:
            print(f"[TraciController] Error building signal geometry: {exc}")

    def step(self, scenario_hour=12.0, rain_factor=0.0):
        """
        Advances the simulation by 1 step.
        - Manages active emergency vehicle preemption
        - Manages active incidents
        - Continuously injects vehicles to maintain realistic diurnal traffic volume
        - Advances TraCI physics
        """
        sim_time = traci.simulation.getTime()

        # 1. Emergency Preemption Check
        self._process_emergency_preemption()

        # 2. Active Incidents Check
        self._process_active_incidents(sim_time)

        # 3. Continuous Traffic Injection (Never ends by itself)
        self._inject_continuous_traffic(sim_time, scenario_hour, rain_factor)

        # 4. Subscribe to any newly entered vehicles
        current_ids = set(traci.vehicle.getIDList())
        for vehicle_id in current_ids - self._subscribed_vehicles:
            try:
                traci.vehicle.subscribe(vehicle_id, _VEHICLE_VARS)
            except traci.exceptions.TraCIException:
                pass
        self._subscribed_vehicles = current_ids

        # 5. Advance SUMO physics
        traci.simulationStep()

    def _inject_continuous_traffic(self, sim_time, scenario_hour, rain_factor):
        """Spawns vehicles continuously based on Chennai vehicle mix and time-of-day demand."""
        if not self._injection_routes:
            return

        # Diurnal demand curve for Chennai
        h = float(scenario_hour) % 24.0
        if 0 <= h < 5:
            demand = 0.25
        elif 5 <= h < 7:
            demand = 0.65
        elif 7 <= h < 11:
            demand = 1.35  # Morning peak
        elif 11 <= h < 16:
            demand = 0.85  # Midday
        elif 16 <= h < 21:
            demand = 1.45  # Evening peak
        else:
            demand = 0.45

        # Rain friction: reduces flow slightly and lowers speeds
        demand *= max(0.6, 1.0 - (rain_factor * 0.3))

        # Injection probability per step: target 1-3 vehicles per second during peak
        spawn_target = int(demand * 2.5)
        if random.random() < (demand * 2.5 - spawn_target):
            spawn_target += 1

        # Vehicle mix: 42% Two-wheelers, 20% Auto-rickshaws, 25% Cars, 8% Buses, 5% Trucks
        vtype_pool = (
            ["motorcycle_motorcycle"] * 42 +
            ["auto_auto"] * 20 +
            ["veh_passenger"] * 25 +
            ["bus_bus"] * 8 +
            ["truck_truck"] * 5
        )

        for _ in range(spawn_target):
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

        for light in traci.trafficlight.getIDList():
            try:
                state_str = traci.trafficlight.getRedYellowGreenState(light)
                phase_idx = traci.trafficlight.getPhase(light)
                next_switch = traci.trafficlight.getNextSwitch(light)
                remaining = max(0.0, round(float(next_switch - sim_time), 1))

                is_ai_override = light in self._ai_override_tls
                cached_heads = self._signal_geometry.get(light, [])
                heads_payload = []

                for head in cached_heads:
                    idx = head["index"]
                    char = state_str[idx] if idx < len(state_str) else "o"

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

                    heads_payload.append({
                        "index": idx,
                        "lane_id": head["lane_id"],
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
                    })

                info = {
                    "id": light,
                    "phase": phase_idx,
                    "remaining_duration": remaining,
                    "state": state_str,
                    "heads": heads_payload,
                    "is_ai_override": is_ai_override,
                }
                lights.append(info)
            except traci.exceptions.TraCIException:
                continue

        return lights

    def get_simulation_stats(self):
        stats = {
            "time": traci.simulation.getTime(),
            "vehicle_count": len(traci.vehicle.getIDList()),
            "arrived": traci.simulation.getArrivedNumber(),
            "departed": traci.simulation.getDepartedNumber(),
            "waiting": traci.simulation.getMinExpectedNumber(),
            "active_incidents": len(self._active_incidents),
            "emergency_vehicles": len(self._active_emergencies),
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
