"""
HARDWARE ABSTRACTION LAYER (Async)
"""
import asyncio
import serial_asyncio
import json
import logging

class SerialProtocol(asyncio.Protocol):
    def __init__(self, queue):
        self.queue = queue
        self.buffer = b""

    def data_received(self, data):
        self.buffer += data
        if b'\n' in self.buffer:
            lines = self.buffer.split(b'\n')
            self.buffer = lines[-1]
            for line in lines[:-1]:
                if line.strip():
                    asyncio.create_task(self.queue.put(line.decode()))

class HardwareInterface:
    def __init__(self, port='/dev/ttyUSB0'):
        self.port = port
        self.transport = None
        self.rx_queue = asyncio.Queue()

    async def connect(self):
        try:
            loop = asyncio.get_running_loop()
            await serial_asyncio.create_serial_connection(
                loop, lambda: SerialProtocol(self.rx_queue), self.port, baudrate=115200)
            return True
        except Exception:
            return False

    async def send_command(self, cmd_dict):
        if self.transport:
            packet = json.dumps(cmd_dict) + '\n'
            self.transport.write(packet.encode())

    async def telemetry_loop(self):
        while True:
            try:
                raw = await self.rx_queue.get()
                data = json.loads(raw)
                if data.get('temp', 0) > 41.5:
                    logging.critical("HARDWARE OVERTEMP! SAFETY CUTOFF.")
            except: pass
