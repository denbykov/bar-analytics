from argparse import ArgumentParser
from enum import Enum

import logging
import pathlib

import psycopg

from dtos.config import Config
from demo_file_parser import DemoFileParser, ParsingError, BadFileType

from database_funcs import open_db_connection

import dtos.replay_file_data as replay

class Mode(Enum):
    SINGLE_FILE = 'single-file'

logger = logging.getLogger("replay_analyzer")

# class 

class ReplayParser:
    def __init__(self):
        self.config = Config()
        self.config.mode = Mode.SINGLE_FILE
        
        self.config.pg_dbname = "bar-analytics"
        self.config.pg_user = "admin"
        self.config.pg_password = "admin"
        
        self.db_conn = None
    
    def _parse_arguments(self):
        logger.info("parsing arguments")
        
        parser = ArgumentParser()
        parser.add_argument(
            "--path", type=str, nargs=1, required=True,
            help="Path to the replay file")
        
        args = parser.parse_args()
        
        self.config.path = args.path[0]
        
        logger.info("done parsing arguments")
    
    def _validate_file(self, path, log_label):
        if path is None:
            raise ValueError(f"{log_label} cannot be None")

        if not pathlib.Path(path).is_file():
            raise FileNotFoundError(f"{log_label}:\"{path}\" is not a file")
    
    def _validate_config(self):
        config = self.config
        
        if config is None:
            raise ValueError("config cannot be None")
        
        self._validate_file(config.path, "config.path")
    
    def _parse(self, path):
        logger.info("parsing file: \"%s\"", path)

        df_parser = DemoFileParser(self.config)
        replay_data: replay.Data = df_parser.parse()
        
        logger.info("creating matchup db record")
    
    def _parse_single_file(self):
        logger.info("operating in a %s mode", Mode.SINGLE_FILE)
    
    def _abort(self):
        logger.error("aborting")
        
    def run(self):
        logger.info("starting...")
        
        self._parse_arguments()
        self._validate_config()
        
        logger.info("configuration is: %s", str(self.config))
        
        self.db_conn, ok = open_db_connection(logger, self.config)
        if not ok:
            return self._abort()
        
        config = self.config 
        
        if config.mode == Mode.SINGLE_FILE:
            self._parse_single_file()
    
        logger.info("exiting")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    replay_parser = ReplayParser()
    replay_parser.run()
