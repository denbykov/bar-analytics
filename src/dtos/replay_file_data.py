from dataclasses import dataclass
from typing import Tuple, List
import pathlib

@dataclass
class Header:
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
    accountid: int = None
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
class Data:
    path: pathlib.Path = None
    
    header: Header = None
    script: str = None
    
    matchup: Matchup = None
