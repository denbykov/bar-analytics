from dataclasses import dataclass

@dataclass
class Config:
    mode: str = ""
    path: str = ""
    
    # pg_host: str = ""
    # pg_port: int = ""
    
    pg_dbname: str = ""
    pg_user: str = ""
    pg_password: str = ""

