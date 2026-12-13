"""
Reward Function for Adaptive Traffic Signal RL
-----------------------------------------------
Calculates immediate step reward based on waiting time reduction,
queue mitigation, phase switching penalties, and emergency corridor service.
"""

from .config import RLConfig


class RewardCalculator:

    def __init__(self):
        self.prev_total_waiting_time = 0.0

    def reset(self, initial_waiting_time=0.0):
        self.prev_total_waiting_time = float(initial_waiting_time)

    def compute_reward(self, current_waiting_time, total_queue, switched_phase=False,
                       emergency_served=False, departed_count=0):
        """
        r = - W_WAIT_TIME * (current_wait - prev_wait)
            - W_QUEUE * total_queue
            - (W_SWITCH_PENALTY if switched_phase else 0)
            + W_EMERGENCY_BONUS (if emergency vehicle served)
            + W_THROUGHPUT_BONUS * departed_count
        """
        delta_wait = float(current_waiting_time) - self.prev_total_waiting_time
        self.prev_total_waiting_time = float(current_waiting_time)

        # Scale delta_wait to prevent extreme reward spikes
        scaled_delta_wait = delta_wait / 30.0

        reward = 0.0
        # Penalize increase in accumulated waiting time
        reward -= RLConfig.W_WAIT_TIME * scaled_delta_wait

        # Penalize standing queues
        reward -= RLConfig.W_QUEUE * (float(total_queue) / 10.0)

        # Penalize excessive phase switching (discourages signal hunting)
        if switched_phase:
            reward -= RLConfig.W_SWITCH_PENALTY

        # Bonus for clearing emergency vehicles
        if emergency_served:
            reward += RLConfig.W_EMERGENCY_BONUS

        # Small bonus for clearing vehicles through the intersection
        if departed_count > 0:
            reward += min(2.0, RLConfig.W_THROUGHPUT_BONUS * float(departed_count))

        # Clip reward to [-15.0, 10.0] for stable gradient updates
        return max(-15.0, min(10.0, reward))
