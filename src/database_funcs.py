import asyncio
import logging

import psycopg

from dtos.config import Config

def form_conneciton_string(config):
    
    return f"""dbname={config.pg_dbname}
            user={config.pg_user} 
            password={config.pg_password}
            connect_timeout=5"""

def open_db_connection(logger: logging.Logger, config: Config):
    try:    
        db_conn = psycopg.Connection.connect(form_conneciton_string(config))
        return (db_conn, True)
    except TimeoutError:
        logger.error("Failed to connect to the database due to the timeout")
        return (None, False)

async def open_db_connection_async(logger: logging.Logger, config: Config):
    try:    
        db_conn = await asyncio.wait_for(
            psycopg.AsyncConnection.connect(form_conneciton_string(config)),
            timeout=5)
        return (db_conn, True)
    except TimeoutError:
        logger.error("Failed to connect to the database due to the timeout")
        return (None, False)
