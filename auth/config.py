from sqlalchemy.engine.url import make_url

from dotenv import load_dotenv
import os

load_dotenv()

def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} environment variable is required")
    return value


database_url = make_url(required_env("DATABASE_URL"))
if database_url.drivername in {"postgres", "postgresql"}:
    database_url = database_url.set(drivername="postgresql+psycopg")
elif database_url.drivername != "postgresql+psycopg":
    raise RuntimeError("DATABASE_URL must use PostgreSQL")
DATABASE_URL = database_url.render_as_string(hide_password=False)

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
SECRET_KEY = required_env("SECRET_KEY")
REFRESH_TOKEN_EXPIRE_DAYS = 7