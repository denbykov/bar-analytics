from argparse import ArgumentParser

import asyncio
import selectors
import logging

import psycopg

from dtos.config import Config
from database_funcs import open_db_connection_async

logger = logging.getLogger("aggregator")

shutdown_event = asyncio.Event()

per_frame_stats = asyncio.Queue()

game_id = None

aggregator = None

def rgb_float_to_int(rgb):
    r, g, b = rgb
    
    return (int(r * 255) << 16) | (int(g * 255) << 8) | int(b * 255)

class Aggregator:
    def __init__(self, config: Config, port: int):
        self.port = port
        self.config = config
        self.db_conn: psycopg.AsyncConnection = None
        
        if game_id is None:
            raise RuntimeError("game_id is not set")
        
        
    @staticmethod
    def parse_message(message: str):
        message_type = message[:message.find(",")]
        return message_type, message[message.find(",") + 1:]

    async def handle_players_message(self, message: str):
        parts = message.split(',')
        
        players = []
        for i in range(0, len(parts), 4):
            player_id = int(parts[i])
            r = float(parts[i+1].strip("\n"))
            g = float(parts[i+2].strip("\n"))
            b = float(parts[i+3].strip("\n"))
            players.append({
                "id": player_id,
                "color": rgb_float_to_int((r, g, b))
            })
        
        query = """
            UPDATE game_players
            SET color = %s
            WHERE gameId = %s AND id = %s
        """
        
        async with self.db_conn.cursor() as cur:
            for p in players:
                await cur.execute(
                    query,
                    (p["color"], game_id, p["id"])
                )
        
        await self.db_conn.commit()
    
    @staticmethod
    async def handle_client(reader, writer):
        logger.info("Client connected")
        
        try:    
            while True:
                data : bytes = await reader.readline()
                if not data:
                    break
                
                message_type, csv = Aggregator.parse_message(data.decode())
                
                if message_type == "frame":
                    await per_frame_stats.put(f"{game_id}, {csv}")
                elif message_type == "players":
                    await aggregator.handle_players_message(csv)
                else:
                    logger.error("Unknown message type: %s", message_type)
                    raise RuntimeError(f"Unknown message type {message_type}")
        except ConnectionResetError as err:
            logger.error("Client unexpectedly closed the connection: %s", err)
            shutdown_event.set()
            return
        except Exception as err:
            logger.error("Processing error: %s", err)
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
        query = """
            COPY game_statistics (gameid, frame, "second", playerid,
            m_currentlevel, m_storage, m_pull, m_income, m_expense, m_share, 
            m_sent, m_received, m_excess, 
            e_currentlevel, e_storage, e_pull, e_income, e_expense, 
            e_share, e_sent, e_received, e_excess) FROM STDIN WITH (FORMAT CSV)
        """
        
        async with self.db_conn.cursor() as cur:
            async with cur.copy(query) as copy:
                for line in batch:
                    await copy.write(line)
        
        await self.db_conn.commit()
    
    async def _abort(self):
        logger.error("Aborting run")
        
        if self.db_conn is not None:
            await self.db_conn.close()
        
        logger.error("Abort completed")

    async def _run(self):
        logger.info("Starting run")
        
        self.db_conn, ok = await open_db_connection_async(logger, self.config)
        if not ok:
            return await self._abort()

        server = await asyncio.start_server(self.handle_client, "0.0.0.0", self.port)
        
        async with server:
            await asyncio.gather(
                shutdown_event.wait(),
                Aggregator.handle_queue(per_frame_stats, self.handle_per_frame_stats),
            )
        
        logger.info("Exiting run")
    
    # async def _test_run(self):
    #     logger.info("Starting run")
        
    #     self.db_conn, ok = await open_db_connection_async(logger, self.config)
    #     if not ok:
    #         return await self._abort()
        
    #     batch = ['1,1650,55.0000038,1,953.039551,1100,11.1765957,6.6044302,11.1765957,0.99000001,0,0,0,596.132629,1001.5,120.348099,83.2478867,120.348099,0.94999999,0,0.27496231,0\n',
    #              '1,1650,55.0000038,2,1053.72314,1150,2.4999392,8.90060043,2.4999392,0.99000001,0,0,0,822.75,1001.5,19.937233,83.2962799,19.937233,0.94999999,0,0.25372064,0\n']
        
    #     await self.handle_per_frame_stats(batch)
        
    #     await self.db_conn.close()
        
    #     logger.info("Exiting run")
    
    def run(self):
        loop_factory = lambda: asyncio.SelectorEventLoop(selectors.SelectSelector())
        asyncio.run(self._run(), loop_factory=loop_factory)
    
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    config = Config()
    config.pg_dbname = "bar-analytics"
    config.pg_user = "admin"
    config.pg_password = "admin"
    
    parser = ArgumentParser()
    parser.add_argument(
        "--game-id", type=str, nargs=1, required=True,
        help="id of the game db record")
    
    parser.add_argument(
        "--port", type=str, nargs=1, required=True,
        help="port to host the server on")
    
    args = parser.parse_args()
    game_id = args.game_id[0]
    port = args.port[0]
    
    aggregator = Aggregator(config, port)
    aggregator.run()
