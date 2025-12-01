from dataclasses import dataclass

@dataclass
class Config:
    path: str = ""
    
    # pg_host: str = ""
    # pg_port: int = ""
    
    pg_dbname: str = ""
    pg_user: str = ""
    pg_password: str = ""

