from argparse import ArgumentParser
from datetime import datetime, timezone
from enum import Enum

import logging
import pathlib
import subprocess
import sys
import uuid
import shutil
import os
import stat
import textwrap
import shutil

import psycopg

from dtos.config import Config
from demo_file_parser import DemoFileParser

from database_funcs import open_db_connection

import dtos.replay_file_data as replay

class Mode(Enum):
    SINGLE_FILE = 'single-file'

logger = logging.getLogger("replay_analyzer")

def rgb_float_to_int(rgb):
    r, g, b = rgb
    return (int(r * 255) << 16) | (int(g * 255) << 8) | int(b * 255)

def copy_dir_content_shallow(target, source):
    for file_name in os.listdir(source):
        source_file = source / file_name
        destination_file = target / file_name
        if os.path.isfile(source_file):
            shutil.copy(source_file, destination_file)
            shutil.copystat(source_file, destination_file)

class SimulationSetup:
    def __init__(self):
        self.engine: pathlib.Path = None
        self.simulation_dir: pathlib.Path = None
        self.data_dir: pathlib.Path = None
        self.script: pathlib.Path = None
        self.port: str = None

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
            "--bar-dir", type=str, nargs=1, required=True,
            help="Path to the BAR installation directory")
        
        parser.add_argument(
            "--path", type=str, nargs=1, required=True,
            help="Path to the replay file")
        
        args = parser.parse_args()
        
        self.config.bar_diretory = pathlib.Path(args.bar_dir[0])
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
    
    def _create_game_record(self, replay_data: replay.Data):
        logger.info("creating game db records")
        
        with self.db_conn.cursor() as cur: # pylint: disable=no-member
            query = """
                INSERT INTO public.games
                (externalId, iversion, ts, 
                 parsing_status, parsing_start_ts,
                "version", playernumber,
                 spectatornumber, teamnumber, winnerteam, "map") 
                VALUES 
                (%s, %s, to_timestamp(%s), %s, %s,
                %s, %s,
                %s, %s, %s, %s)
                RETURNING
                id
            """
            
            header = replay_data.header
            players = replay_data.matchup.players
            spectators = replay_data.matchup.spectators
            
            winner_team = replay_data.matchup.winning_team
            team_number = len(replay_data.matchup.teams)
            
            cur.execute(query, 
                (psycopg.Binary(header.game_id), header.version, header.unix_time,
                 "I", datetime.now(timezone.utc),
                 header.version_string, len(players), 
                 len(spectators), team_number, winner_team,
                 replay_data.matchup.map))
            
            game_id = cur.fetchone()[0]
            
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
                    (game_id, player.number, player.accountid,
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
                        (game_id, i, player.number))

        self.db_conn.commit() # pylint: disable=no-member
        
        return game_id
    
    def _make_symlink(self, target, link_path):
        target = pathlib.Path(target).resolve()
        
        if not target.exists():
            raise FileNotFoundError(f"Fs object does not exist: {target}")
        
        link_path = pathlib.Path(link_path)
        link_path.symlink_to(target, target.is_dir())
    
    def _select_port(self):
        return "12406"

    def _create_replay_info_lua(self, data_dir: pathlib.Path, port):
        content = textwrap.dedent(f"""\
        aggregator_host = "127.0.0.1";
        aggregator_port = {port};
        stats_rate = 30;
        """)
        
        file = data_dir / "replay_info.lua"

        with open(file, "w", encoding="utf-8"):
            file.write_text(content)
    
    def _create_script(self, data_dir: pathlib.Path, replay_data: replay.Data):
        content = textwrap.dedent(f"""\
        [game]
        {{
        demofile={replay_data.path.absolute()};
        }}
        """)
        
        file = data_dir / "_scrtipt.redirection.txt"

        with open(file, "w", encoding="utf-8"):
            file.write_text(content)
        
        return file
    
    def _set_up_simulation(self, replay_data: replay.Data):
        simulation_setup = SimulationSetup()
        
        version = replay_data.header.version_string
        
        engines_dir = pathlib.Path(self.config.bar_diretory) / r"data/engine"
        target_engine = f"recoil_{version}"
        
        engine_dir = engines_dir / target_engine
        
        if not engine_dir.is_dir():
            raise FileNotFoundError(f"No such directory: {engine_dir}")
        
        simulation_setup.simulation_dir = pathlib.Path("simulations") / str(uuid.uuid1())
        simulation_setup.simulation_dir.mkdir(parents=True)
        
        simulation_setup.data_dir = simulation_setup.simulation_dir / "data"
        simulation_setup.data_dir.mkdir()
        
        data_dir = simulation_setup.data_dir
        bar_data_dir: pathlib.Path = self.config.bar_diretory / "data"

        self._make_symlink(bar_data_dir / "engine", data_dir / "engine")
        self._make_symlink(bar_data_dir / "pool", data_dir / "pool")
        self._make_symlink(bar_data_dir / "packages", data_dir / "packages")
        self._make_symlink(bar_data_dir / "rapid", data_dir / "rapid")
        self._make_symlink(bar_data_dir / "maps", data_dir / "maps")
        
        copy_dir_content_shallow(data_dir, bar_data_dir)
        
        os.chmod(data_dir / "springsettings.cfg", stat.S_IWRITE | stat.S_IREAD)
        
        widgets_dir = data_dir / "LuaUI/Widgets"
        widgets_dir.mkdir(parents=True)
        
        widgets_config_dir = data_dir / "LuaUI/Config"
        widgets_config_dir.mkdir(parents=True)
        
        copy_dir_content_shallow(widgets_config_dir, bar_data_dir / "LuaUI/Config")
        
        self._make_symlink(
            pathlib.Path(r"src/widget/ba_data_collector.lua"),
            widgets_dir / "ba_data_collector.lua")
        
        port = self._select_port()
        self._create_replay_info_lua(data_dir, port)
        
        script = self._create_script(data_dir, replay_data)
        
        simulation_setup.engine = engine_dir.absolute() / "spring-headless.exe"
        simulation_setup.data_dir = data_dir.absolute()
        simulation_setup.script = script.absolute()
        simulation_setup.port = port
        
        return simulation_setup
    
    def _update_db_for_simulation_start(self, game_id):
        with self.db_conn.cursor() as cur: # pylint: disable=no-member
            query = """
                UPDATE public.games
                SET simulation_status = %s,
                    simulation_start_ts = %s
                WHERE id = %s
            """
            
            cur.execute(query, ("I", datetime.now(timezone.utc), game_id))

        self.db_conn.commit() # pylint: disable=no-member
    
    def _update_db_for_simulation_end(self, game_id):
        with self.db_conn.cursor() as cur: # pylint: disable=no-member
            query = """
                UPDATE public.games
                SET simulation_status = %s,
                    simulation_end_ts = %s
                WHERE id = %s
            """
            
            cur.execute(query, ("D", datetime.now(timezone.utc), game_id))

        self.db_conn.commit() # pylint: disable=no-member
    
    def _update_db_for_parsing_end(self, game_id):
        with self.db_conn.cursor() as cur: # pylint: disable=no-member
            query = """
                UPDATE public.games
                SET parsing_status = %s,
                    parsing_end_ts = %s
                WHERE id = %s
            """
            
            cur.execute(query, ("D", datetime.now(timezone.utc), game_id))

        self.db_conn.commit() # pylint: disable=no-member
    
    def _clear_after_simulation(self, simulation_setup: SimulationSetup):
        shutil.rmtree(simulation_setup.simulation_dir, ignore_errors=False)
    
    def _run_simulation(self, game_id, replay_data: replay.Data):
        simulation_setup = self._set_up_simulation(replay_data)
        
        self._update_db_for_simulation_start(game_id)
        
        aggregator = subprocess.Popen([
            sys.executable, "./src/aggregator.py",
            "--game-id", str(game_id),
            "--port", simulation_setup.port,
        ])
        
        try:
            aggregator_exit_code = aggregator.wait(2)
        except subprocess.TimeoutExpired:
            aggregator_exit_code = None
        
        if (aggregator_exit_code is not None):
            logger.error("aggregator exited early")
            return
        
        engine = subprocess.Popen([
            simulation_setup.engine,
            "--write-dir", simulation_setup.data_dir,
            "--isolation",
            simulation_setup.script])
        
        print(engine.args)
        
        aggregator_exit_code = aggregator.wait()
        if aggregator_exit_code != 0:
            logger.error("replay simulation failed")
            return
        
        engine_exit_code = engine.wait()
        _ = engine_exit_code
        
        self._clear_after_simulation(simulation_setup)
        
        self._update_db_for_simulation_end(game_id)
    
    def _parse(self, path):
        logger.info("parsing file: \"%s\"", path)

        df_parser = DemoFileParser(self.config)
        replay_data: replay.Data = df_parser.parse()
        
        game_id = self._create_game_record(replay_data)
        
        self._run_simulation(game_id, replay_data)
        
        self._update_db_for_parsing_end(game_id)
        
    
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
