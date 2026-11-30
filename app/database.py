
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

DATABASE_URL = f"sqlite:///{DATABASE_DIR / 'op_funnel.db'}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()




from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker, declarative_base
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

# Banco principal
DATABASE_URL = f"sqlite:///{DATABASE_DIR / 'op_funnel.db'}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# Banco histórico de cessões
HISTORICO_DB = DATABASE_DIR / "historico_cessoes 1.db"

historico_url = URL.create(
    drivername="sqlite",
    database=str(HISTORICO_DB)
)

engine_historico = create_engine(
    historico_url,
    connect_args={"check_same_thread": False}
)

SessionHistorico = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine_historico
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_historico():
    db = SessionHistorico()
    try:
        yield db
    finally:
        db.close()
