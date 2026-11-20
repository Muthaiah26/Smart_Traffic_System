"""
Metrics Engine
AI Powered Smart Traffic Management System
"""

import statistics


class MetricsEngine:

    def __init__(self):
        pass

    def calculate_metrics(self, simulation_state):
        vehicles = simulation_state["vehicles"]
        stats = simulation_state["stats"]
        sim_time = stats.get("time", 0.0) if isinstance(stats, dict) else 0.0

        if len(vehicles) == 0:
            return {
                "simulation_time": sim_time,
                "vehicle_count": 0,
                "average_speed": 0,
                "average_speed_kmh": 0.0,
                "maximum_speed": 0,
                "maximum_speed_kmh": 0.0,
                "minimum_speed": 0,
                "minimum_speed_kmh": 0.0,
                "stopped_vehicles": 0,
                "moving_vehicles": 0,
                "stopped_percent": 0.0,
                "inflow_per_minute": stats.get("inflow_per_minute", 0) if isinstance(stats, dict) else 0,
                "outflow_per_minute": stats.get("outflow_per_minute", 0) if isinstance(stats, dict) else 0,
                "throughput_per_minute": stats.get("throughput_per_minute", 0) if isinstance(stats, dict) else 0,
                "queue_length": 0,
                "average_waiting_time": 0
            }

        speeds = []
        stopped = 0
        moving = 0

        for vehicle in vehicles:
            speed = vehicle["speed"]
            speeds.append(speed)
            if speed < 0.5:
                stopped += 1
            else:
                moving += 1

        mean_spd = statistics.mean(speeds) if speeds else 0.0
        max_spd = max(speeds) if speeds else 0.0
        min_spd = min(speeds) if speeds else 0.0
        inflow = stats.get("inflow_per_minute", 0) if isinstance(stats, dict) else 0
        outflow = stats.get("outflow_per_minute", 0) if isinstance(stats, dict) else 0

        metrics = {
            "simulation_time": sim_time,
            "vehicle_count": len(vehicles),
            "average_speed": round(mean_spd, 2),
            "average_speed_kmh": round(mean_spd * 3.6, 1),
            "maximum_speed": round(max_spd, 2),
            "maximum_speed_kmh": round(max_spd * 3.6, 1),
            "minimum_speed": round(min_spd, 2),
            "minimum_speed_kmh": round(min_spd * 3.6, 1),
            "moving_vehicles": moving,
            "stopped_vehicles": stopped,
            "stopped_percent": round((stopped / len(vehicles) * 100), 1) if vehicles else 0.0,
            "inflow_per_minute": inflow,
            "outflow_per_minute": outflow,
            "throughput_per_minute": outflow,
            "queue_length": stopped,
            "average_waiting_time": 0
        }

        return metrics
