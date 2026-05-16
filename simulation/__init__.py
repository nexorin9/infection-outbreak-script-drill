"""仿真模块"""
from simulation.outbreak_simulator import (
    OutbreakSimulator,
    SimulationConfig,
    SimulationResult,
    OutbreakChain,
    PatientState,
    create_simulator,
    run_simulation_demo
)

__all__ = [
    "OutbreakSimulator",
    "SimulationConfig",
    "SimulationResult",
    "OutbreakChain",
    "PatientState",
    "create_simulator",
    "run_simulation_demo"
]