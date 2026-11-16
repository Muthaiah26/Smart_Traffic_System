"""
Common Response Object
"""

from datetime import datetime


def success_response(
        simulation_state,
        message="Simulation Running"):

    return {

        "success": True,

        "message": message,

        "timestamp": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "stats": simulation_state.get("stats", {}),

        "simulation": simulation_state.get("stats", {}),

        "decision": simulation_state.get("decision", {}),

        "metrics": simulation_state.get("metrics", {}),

        "vehicles": simulation_state.get("vehicles", []),

        "traffic_lights": simulation_state.get("traffic_lights", [])

    }


def error_response(message):

    return {

        "success": False,

        "message": message
    }
