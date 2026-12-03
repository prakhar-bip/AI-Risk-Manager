from typing import Generator
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import sessionmaker, Session
from backend.config import settings
from backend.logging import logger
from backend.database.base import Base

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False, "timeout": 15}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI Dependency for database session management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_schema_columns() -> None:
    """Safely add new columns to existing tables for zero-downtime upgrades."""
    inspector = inspect(engine)
    if "investigations" in inspector.get_table_names():
        existing_cols = {col["name"] for col in inspector.get_columns("investigations")}
        statements = []
        if "dispute_amount" not in existing_cols:
            statements.append("ALTER TABLE investigations ADD COLUMN dispute_amount FLOAT NOT NULL DEFAULT 0.0")
        if "currency" not in existing_cols:
            statements.append("ALTER TABLE investigations ADD COLUMN currency VARCHAR(10) NOT NULL DEFAULT 'INR'")
        if "confidence" not in existing_cols:
            statements.append("ALTER TABLE investigations ADD COLUMN confidence FLOAT")
        if statements:
            with engine.begin() as conn:
                for stmt in statements:
                    conn.execute(text(stmt))
                    logger.info(f"Applied schema migration: {stmt}")


def init_db() -> None:
    """Initialize database tables for all models inheriting from Base."""
    logger.info("Initializing database schemas...")
    # Ensure all ORM models are registered on Base.metadata before create_all
    import backend.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _ensure_schema_columns()
    logger.info("Database schemas created successfully.")
