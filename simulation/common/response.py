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

        "simulation": simulation_state["stats"],

        "decision": simulation_state["decision"],

        "metrics": simulation_state["metrics"],

        "vehicles": simulation_state["vehicles"],

        "traffic_lights": simulation_state["traffic_lights"]

    }


def error_response(message):

    return {

        "success": False,

        "message": message
    }