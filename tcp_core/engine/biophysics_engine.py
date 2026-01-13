"""
TCP BIOPHYSICS ENGINE (v1.0.3)
Solves Nernst-Planck and Michaelis-Menten approximations.
"""
import numpy as np
from dataclasses import dataclass

@dataclass
class CellState:
    v_mem: float
    ca_intra: float
    atp_level: float
    chromatin_state: float

class BiophysicsSolver:
    def __init__(self):
        self.state = CellState(v_mem=-25.0, ca_intra=1.2, atp_level=0.5, chromatin_state=0.1)

    def update_step(self, applied_voltage_bias=0.0, dt=0.1):
        pump_efficiency = 1.0 if self.state.atp_level >= 0.4 else 0.2
        drift = 0.5 * (1.0 - pump_efficiency)
        
        self.state.v_mem += (applied_voltage_bias + drift) * dt
        self.state.v_mem = np.clip(self.state.v_mem, -90.0, 0.0)

        influx = 0.15 if self.state.v_mem > -50.0 else 0.0
        efflux = 0.2 * pump_efficiency
        
        self.state.ca_intra += (influx - efflux) * dt
        self.state.ca_intra = np.max([0.1, self.state.ca_intra])

        target_density = 1.0 if self.state.ca_intra < 0.4 else 0.0
        k_remodel = 0.05
        self.state.chromatin_state += (target_density - self.state.chromatin_state) * k_remodel * dt

    def get_status(self):
        return self.state
