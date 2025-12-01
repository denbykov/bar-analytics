import asyncio
import logging
import csv

# import psycopg

from dtos.config import Config

logger = logging.getLogger("aggregator")

shutdown_event = asyncio.Event()

per_frame_stats = asyncio.Queue()

class Aggregator:
    def __init__(self, config: Config, port: int):
        self.port = port
        self.config = config
        
    @staticmethod
    def parse_message(message: str):
        return next(csv.reader([message]))
    
    @staticmethod
    async def handle_client(reader, writer):
        logger.info("Client connected")
        
        try:    
            while True:
                data : bytes = await reader.readline()
                if not data:
                    break
                
                message = Aggregator.parse_message(data.decode())
                message_type = message[0]
                
                if message_type == "frame":
                    await per_frame_stats.put(message)
                else:
                    logger.error("Unknown message type: %s", message_type)
                    raise RuntimeError(f"Unknown message type {message_type}")
        except ConnectionResetError as err:
            logger.error("Client unexpectedly closed the connection: %s", err)
            shutdown_event.set()
            return

        writer.close()
        await writer.wait_closed()
        
        logger.info("Client closed the connection")
        shutdown_event.set()
    
    @staticmethod
    async def handle_queue(queue, on_bacth_ready):
        batch = []
        last_flush = asyncio.get_event_loop().time()
        
        batch_size = 1000
        batch_timeout = 0.2

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=batch_timeout)
                batch.append(event)
            except asyncio.TimeoutError:
                if shutdown_event.is_set():
                    break

            now = asyncio.get_event_loop().time()
            timeout_reached = (now - last_flush) >= batch_timeout

            if len(batch) >= batch_size or timeout_reached:
                if batch:
                    await on_bacth_ready(batch)
                    batch.clear()
                    last_flush = now
    
    async def handle_per_frame_stats(self, batch):
        print(len(batch))
    
    async def _run(self):
        logger.info("Starting run")

        server = await asyncio.start_server(self.handle_client, "0.0.0.0", self.port)
        
        async with server:
            await asyncio.gather(
                shutdown_event.wait(),
                Aggregator.handle_queue(per_frame_stats, self.handle_per_frame_stats),
            )
        
        logger.info("Exiting run")
    
    def run(self):
        asyncio.run(self._run())
    
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    aggregator = Aggregator(Config(), 12406)
    aggregator.run()
