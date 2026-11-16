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
                "maximum_speed": 0,
                "minimum_speed": 0,
                "stopped_vehicles": 0,
                "moving_vehicles": 0,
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

        metrics = {
            "simulation_time": sim_time,
            "vehicle_count": len(vehicles),
            "average_speed": round(statistics.mean(speeds), 2),
            "maximum_speed": round(max(speeds), 2),
            "minimum_speed": round(min(speeds), 2),
            "moving_vehicles": moving,
            "stopped_vehicles": stopped,
            "average_waiting_time": 0
        }

        return metrics
