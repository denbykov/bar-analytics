from argparse import ArgumentParser
from dataclasses import dataclass
from typing import Tuple, List

import logging
import pathlib
import gzip
import io
import struct
import re
import os

logger = logging.getLogger("df_praser")


class ParsingError(Exception):
    pass

class BadFileType(ParsingError):
    pass


@dataclass
class Config:
    path: str = ""


@dataclass
class ReplayFileHeader:
    magic: bytes = None
    version: int = None
    header_size: int = None
    version_string: bytes = None
    game_id: bytes = None
    unix_time: int = None
    script_size: int = None
    demo_stream_size: int = None
    game_time: int = None
    wall_clock_time: int = None
    num_players: int = None
    player_stat_size: int = None
    player_stat_elem_size: int = None
    num_teams: int = None
    team_stat_size: int = None
    team_stat_elem_size: int = None
    team_stat_period: int = None
    winning_ally_teams_size: int = None


@dataclass
class Player:
    number: int = None
    name: str = None
    chev: int = None
    skill: float = None
    skill_uncertainty: float = None
    color: Tuple[float, float, float] = None

@dataclass
class Team:
    players: List[Player] = None

@dataclass
class Matchup:
    map: str = None
    teams: List[Team] = None
    players: List[Player] = None
    spectators: List[Player] = None
    winning_team: int = None

@dataclass
class ReplayFileData:
    header: ReplayFileHeader = None
    script: str = None
    
    matchup: Matchup = None


class ReplayFileParser:
    def __init__(self, config: Config):
        self.config = config
    
    
    def _validate_config(self):
        if self.config is None:
            raise ValueError("config cannot be None")
        
        if self.config.path is None:
            raise ValueError("config.replay cannot be None")
    
    def _validate_path(self):
        path = pathlib.Path(self.config.path)
        if not path.is_file:
            raise FileNotFoundError("path does not represent a file")
        
    
    def _validate(self):
        logger.info("validating...")
        self._validate_config()
        self._validate_path()
        logger.info("validation completed")
    
    @staticmethod
    def _read_int8_t(file: io.BufferedReader):
        return struct.unpack("<B", file.read(1))[0]
    
    @staticmethod
    def _read_int32_t(file: io.BufferedReader):
        return struct.unpack("<i", file.read(4))[0]
    
    @staticmethod
    def _read_int64_t(file: io.BufferedReader):
        return struct.unpack("<ii", file.read(8))[0]
        
    def _parse_header(self, file: io.BufferedReader):
        header = ReplayFileHeader()
        header.magic = file.read(16)
        header.version = self._read_int32_t(file)
        
        if header.version != 5:
            raise ParsingError(f"unsupported file version: {header.version}")
        
        header.header_size = self._read_int32_t(file)
        header.version_string = file.read(256).decode("utf-8").partition("\x00")[0]
        header.game_id = file.read(16)
        header.unix_time = self._read_int64_t(file)
        header.script_size = self._read_int32_t(file)
        header.demo_stream_size = self._read_int32_t(file)
        header.game_time = self._read_int32_t(file)
        header.wall_clock_time = self._read_int32_t(file)
        header.num_players = self._read_int32_t(file)
        header.player_stat_size = self._read_int32_t(file)
        header.player_stat_elem_size = self._read_int32_t(file)
        header.num_teams = self._read_int32_t(file)
        header.team_stat_size = self._read_int32_t(file)
        header.team_stat_elem_size = self._read_int32_t(file)
        header.team_stat_period = self._read_int32_t(file)
        header.winning_ally_teams_size = self._read_int32_t(file)
        
        pos = file.tell()
        
        if pos != header.header_size:
            raise ParsingError("unexpected file position after reading the header")
        
        return header
    
    def _script_to_json(self, script: str):
        tag_re = re.compile(r'\[(\w+)\]')
        kv_re  = re.compile(r'(\w+)\s*=\s*(.*?);')
        
        lines = [l.strip() for l in script.splitlines() if l.strip()]
        idx = 0

        def parse_block():
            nonlocal idx
            result = {}

            while idx < len(lines):
                line = lines[idx]

                # END OF BLOCK
                if line == "}":
                    return result

                # NEW TAG: [player14]
                tag = tag_re.match(line)
                if tag:
                    name = tag.group(1)
                    idx += 1

                    # Expect next line to be '{'
                    if lines[idx] != "{":
                        raise ValueError(f"Expected '{{' after [{name}]")

                    idx += 1  # skip '{'
                    block = parse_block()
                    result[name] = block
                    idx += 1  # skip '}'
                    continue

                # KEY = VALUE;
                kv = kv_re.match(line)
                if kv:
                    key, value = kv.groups()
                    value = value.strip()

                    # Convert numbers if possible
                    if value == "":
                        parsed = ""
                    else:
                        # handle [number] values -> store as number
                        if value.startswith("[") and value.endswith("]"):
                            inner = value[1:-1]
                            try:
                                parsed = float(inner)
                            except:
                                parsed = inner
                        else:
                            # try int
                            try:
                                parsed = int(value)
                            except:
                                # try float
                                try:
                                    parsed = float(value)
                                except:
                                    parsed = value

                    result[key] = parsed
                    idx += 1
                    continue

                # Unexpected script
                raise ValueError(f"Unexpected line: {line}")

            return result

        root = {}
        while idx < len(lines):
            line = lines[idx]

            tag = tag_re.match(line)
            if tag:
                name = tag.group(1)
                idx += 1
                if lines[idx] != "{":
                    raise ValueError(f"Expected '{{' after [{name}]")
                idx += 1
                root[name] = parse_block()
                idx += 1
                continue

            idx += 1

        return root
    
    def _parse_script(self, file: io.BufferedReader, header: ReplayFileHeader):        
        return file.read(header.script_size).decode("utf-8").partition("\x00")[0]
    
    def _parse_matchup_data_from_script(self, script: str):
        script = self._script_to_json(script)["game"]
        
        matchup = Matchup()
        matchup.map = script["mapname"]
        
        players = {}
        spectators = {}
        teams = {}
        
        tag_re = re.compile(r'([a-zA-Z_]+)(\d+)$')
        
        # parse players
        for key in script:
            match = tag_re.match(key)
            if not match:
                continue
            name, number = match.groups()
            
            val = script[key]
            
            if name == "player" and val["spectator"] == 0:
                players[number] = {}
                players[number]["number"] = int(number)
                players[number]["name"] = val["name"]
                players[number]["skill"] = val["skill"]
                players[number]["chev"] = val["rank"]
                players[number]["skill_uncertainty"] = val["skilluncertainty"]
                team = val["team"]
                color_str = script[f"team{team}"]["rgbcolor"]
                players[number]["color"] = tuple(map(float, color_str.split()))

            if name == "player" and val["spectator"] == 1:
                spectators[number] = {}
                spectators[number]["number"] = int(number)
                spectators[number]["name"] = val["name"]
                spectators[number]["skill"] = val["skill"]
                spectators[number]["chev"] = val["rank"]
                spectators[number]["skill_uncertainty"] = val["skilluncertainty"]
                spectators[number]["color"] = None
        
        # parse teams
        for key in script:
            match = tag_re.match(key)
            if not match:
                continue
            name, number = match.groups()
            
            val = script[key]
            
            if name == "team":
                allyteam = val["allyteam"]
                teams[allyteam] = teams.get(allyteam, {})
                teams[allyteam][number] = players[number]

        # populate matchup
        matchup.players = list()
        for _, player in players.items():
            matchup.players.append(Player(
                number=player["number"],
                name=player["name"],
                chev=player["chev"] + 1,
                skill=player["skill"],
                skill_uncertainty=player["skill_uncertainty"],
                color=player["color"],
            ))

        matchup.spectators = list()
        for _, spec in spectators.items():
            matchup.spectators.append(Player(
                number=spec["number"],
                name=spec["name"],
                chev=spec["chev"] + 1,
                skill=spec["skill"],
                skill_uncertainty=spec["skill_uncertainty"],
                color=spec["color"],
            ))
        
        matchup.teams = [None for _ in teams]
        for number, team in teams.items():         
            players = list()
            
            for _, player in team.items():
                players.append(Player(
                    number=player["number"],
                    name=player["name"],
                    chev=player["chev"] + 1,
                    skill=player["skill"],
                    skill_uncertainty=player["skill_uncertainty"],
                    color=player["color"],
                ))

            players.sort(key=lambda p: p.number)
            matchup.teams[number] = players
        
        return matchup
    
    def _parse_winning_team(self, file: io.BufferedReader):
        return self._read_int8_t(file)
    
    def _skip_demostream(self, header: ReplayFileHeader, file: io.BufferedReader):
        file.seek(header.demo_stream_size, os.SEEK_CUR)
    
    def _parse(self, file):
        data = ReplayFileData()
        header = self._parse_header(file)
        data.header = header
        
        script = self._parse_script(file, header)
        data.script = script
        
        matchup = self._parse_matchup_data_from_script(script)
        data.matchup = matchup
        
        self._skip_demostream(header, file)
        
        matchup.winning_team = self._parse_winning_team(file)
        
        logger.info(data.matchup.teams[0])
        logger.info(data.matchup.teams[1])
        logger.info(matchup.winning_team)


    def parse(self):
        self._validate()
        
        if self.config.path.endswith("sdfz"):
            open_func = gzip.open
        else:
            open_func = open
        
        with open_func(self.config.path, "rb") as file:
            header_magic = file.read(16)
            if not header_magic.startswith(b"spring demofile"):
                raise BadFileType("not a spring demofile.")
            file.seek(0)
            
            self._parse(file)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    logger.info("starting...")
    
    config = Config()
    
    parser = ArgumentParser()
    parser.add_argument(
        "--path", type=str, nargs=1, required=True,
        help="Path to the replay file")
    
    args = parser.parse_args()
    
    path = args.path[0]
    config.path = path
    
    logger.info("configuration is: %s", str(config))
    
    parser = ReplayFileParser(config)
    parser.parse()
