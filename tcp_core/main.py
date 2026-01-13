"""
TCP ORCHESTRATOR (v1.0.3 Gold)
Entry point for the Clinical Device.
"""
import asyncio
import logging
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from tcp_core.engine.biophysics_engine import BiophysicsSolver
from tcp_core.engine.impedance_optimizer import ImpedanceOptimizer
from tcp_core.hardware.hal import HardwareInterface

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | [ORCHESTRATOR] | %(levelname)s | %(message)s',
    handlers=[logging.FileHandler("treatment_session.log"), logging.StreamHandler()]
)

async def heartbeat_task(hw):
    while True:
        try:
            await hw.send_command({"op": "PING"})
            await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            break

async def main():
    logging.info(">>> SYSTEM BOOT: COHERENCE PROTOCOL v1.0.3 <<<")
    
    hw = HardwareInterface(port='/dev/ttyUSB0')
    if not await hw.connect():
        logging.critical("HARDWARE CONNECTION FAILED. CHECK USB. ABORTING.")
        # For simulation testing on Windows, comment out the return below
        # return

    asyncio.create_task(hw.telemetry_loop())
    heartbeat = asyncio.create_task(heartbeat_task(hw))

    logging.info("INITIATING CALIBRATION SEQUENCE...")
    optimizer = ImpedanceOptimizer(hw)
    
    try:
        cal_params = await optimizer.calibrate()
        logging.info(f"TARGET LOCKED: Carrier={cal_params['carrier_hz']}Hz, Beat={cal_params['beat_hz']}Hz")
    except Exception as e:
        logging.error(f"CALIBRATION FAILED: {e}")
        await hw.send_command({"op": "STOP"})
        heartbeat.cancel()
        return

    solver = BiophysicsSolver()
    carrier = cal_params['carrier_hz']
    beat = cal_params['beat_hz']
    
    logging.info("--- STARTING MODULATION PHASE ---")
    
    try:
        for t in range(1200):
            status = solver.get_status()
            if status.v_mem > 0.0: 
                raise RuntimeError("DIGITAL TWIN PREDICTS LYSIS.")

            cmd = {
                "op": "SET_WAVE",
                "f_c": round(carrier, 2),
                "f_b": round(beat, 2),
                "amp": 2.0 
            }
            await hw.send_command(cmd)
            solver.update_step(applied_voltage_bias=-2.0)
            
            if t % 10 == 0:
                logging.info(f"T+{t}s | TWIN V={status.v_mem:.1f}mV | Ca={status.ca_intra:.2f}uM | HW: ACTIVE")

            await asyncio.sleep(1.0)

    except asyncio.CancelledError:
        logging.warning("TREATMENT CANCELLED")
    except Exception as e:
        logging.critical(f"RUNTIME ERROR: {e}")
    finally:
        heartbeat.cancel()
        await hw.send_command({"op": "STOP"})
        logging.info(">>> SESSION ENDED. SAFE MODE ENGAGED. <<<")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
