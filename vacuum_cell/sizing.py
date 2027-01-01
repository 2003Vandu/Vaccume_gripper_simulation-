"""Vacuum gripper sizing. Pure Python (no ROS), so it is easy to test."""
import math
from dataclasses import dataclass

G = 9.81

# friction coefficient, fraction of pump vacuum lost through leakage
MATERIALS = {
    'steel':     {'mu': 0.5, 'leak': 0.00},
    'glass':     {'mu': 0.5, 'leak': 0.00},
    'wood':      {'mu': 0.6, 'leak': 0.25},
    'cardboard': {'mu': 0.5, 'leak': 0.45},
    'fabric':    {'mu': 0.5, 'leak': 0.85},
}
CUP_DIAMETERS_MM = (20, 30, 40, 60, 80)
CUP_COUNTS = (1, 2, 4, 6)
PUMP_VACUUM_PA = 60000.0
SAFETY = 1.5


def required_force(mass, mu, accel=5.0, safety=SAFETY):
    """Force in N for a horizontal cup: worst of vertical lift and sideways move."""
    lift = mass * (G + accel)
    move = mass * (G + accel / mu)
    return max(lift, move) * safety


def holding_force(diameter_mm, count, vacuum_pa):
    area = math.pi * (diameter_mm / 1000.0) ** 2 / 4.0
    return vacuum_pa * area * count


def expected_vacuum(material):
    return PUMP_VACUUM_PA * (1.0 - MATERIALS[material]['leak'])


@dataclass
class Plan:
    diameter_mm: int
    count: int
    required_n: float
    available_n: float
    min_vacuum_pa: float


def select_gripper(material, mass):
    """Smallest total cup area that holds the part, or None if none can."""
    need = required_force(mass, MATERIALS[material]['mu'])
    vacuum = expected_vacuum(material)
    options = sorted((d * d * n, n, d) for d in CUP_DIAMETERS_MM for n in CUP_COUNTS)
    for _, n, d in options:
        have = holding_force(d, n, vacuum)
        if have >= need:
            min_vacuum = need / holding_force(d, n, 1.0)
            return Plan(d, n, need, have, min_vacuum)
    return None
