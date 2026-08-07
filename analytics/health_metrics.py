"""
Health Metrics Analytics
========================
Aggregates individual subsystem states and outputs descriptive performance indexes.
"""

from typing import Dict, Any

class HealthMetricCalculator:
    """
    Computes performance indices for specific system domains (Compute, Memory, Disk, Network).
    """
    def __init__(self):
        pass

    def compute_compute_index(self, cpu_utilization: float, process_count: int) -> float:
        """
        Calculates health index for the compute resources (value range 0.0 to 100.0).
        """
        # Higher CPU utilization and higher process count degrade the compute health index
        base_score = 100.0 - cpu_utilization
        # Simple penalty for extremely large number of processes
        penalty = min(20.0, process_count * 0.05)
        return max(0.0, base_score - penalty)

    def compute_memory_index(self, memory_utilization: float, swap_utilization: float) -> float:
        """
        Calculates health index for the system memory space.
        """
        mem_penalty = memory_utilization
        swap_penalty = swap_utilization * 0.5
        return max(0.0, 100.0 - mem_penalty - swap_penalty)
