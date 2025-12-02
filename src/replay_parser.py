from argparse import ArgumentParser
from enum import Enum

import logging
import pathlib

import psycopg

from dtos.config import Config
from demo_file_parser import DemoFileParser

from database_funcs import open_db_connection

import dtos.replay_file_data as replay

class Mode(Enum):
    SINGLE_FILE = 'single-file'

logger = logging.getLogger("replay_analyzer")

# class

def rgb_float_to_int(rgb):
    r, g, b = rgb
    return (int(r * 255) << 16) | (int(g * 255) << 8) | int(b * 255)

class ReplayParser:
    def __init__(self):
        self.config = Config()
        self.config.mode = Mode.SINGLE_FILE
        
        self.config.pg_dbname = "bar-analytics"
        self.config.pg_user = "admin"
        self.config.pg_password = "admin"
        
        self.db_conn: psycopg.Connection = None
    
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
        
        logger.info("creating matchup db records")
        
        with self.db_conn.cursor() as cur: # pylint: disable=no-member
            query = """
                INSERT INTO public.games
                (id, iversion, ts, "version", playernumber,
                spectatornumber, teamnumber, winnerteam, "map") 
                VALUES 
                (%s, %s, to_timestamp(%s), %s, %s,
                %s, %s, %s, %s)
            """
            
            header = replay_data.header
            players = replay_data.matchup.players
            spectators = replay_data.matchup.spectators
            
            winner_team = replay_data.matchup.winning_team
            team_number = len(replay_data.matchup.teams)
            
            cur.execute(query, 
                (psycopg.Binary(header.game_id), header.version, header.unix_time,
                 header.version_string, len(players), 
                 len(spectators), team_number, winner_team,
                 replay_data.matchup.map))
            
            query = """
                INSERT INTO public.game_players
                (gameid, id, playerId, "name", chev, skill, color)
                VALUES 
                (%s, %s, %s, %s, %s,
                 %s, %s)
            """
            
            for player in players:
                color = rgb_float_to_int(player.color)
                
                cur.execute(query, 
                    (psycopg.Binary(header.game_id), player.number, player.accountid,
                     player.name, player.chev,
                     player.skill, color))
            
            query = """
                INSERT INTO public.game_teams
                (gameid, id, playerid)
                VALUES 
                (%s, %s, %s)
            """
            
            for i, team in enumerate(replay_data.matchup.teams):
                for player in team: 
                    cur.execute(query, 
                        (psycopg.Binary(header.game_id), i, player.number))

        self.db_conn.commit() # pylint: disable=no-member
    
    def _parse_single_file(self):
        logger.info("operating in a %s mode", Mode.SINGLE_FILE)
        self._parse(self.config.path)
    
    def _abort(self):
        logger.error("aborting")
        
        if self.db_conn is not None:
            self.db_conn.close() # pylint: disable=no-member
    
    def _exit(self):
        self.db_conn.close() # pylint: disable=no-member
        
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
        
        self._exit()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    replay_parser = ReplayParser()
    replay_parser.run()
