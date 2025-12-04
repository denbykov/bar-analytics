from dataclasses import dataclass
import pathlib
@dataclass
class Config:
    bar_diretory: pathlib.Path = ""
    
    mode: str = ""
    path: str = ""
    
    # pg_host: str = ""
    # pg_port: int = ""
    
    pg_dbname: str = ""
    pg_user: str = ""
    pg_password: str = ""

