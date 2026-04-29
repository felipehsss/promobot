# =============================================================================
# db/session.py — Configuração da conexão com o banco de dados
# =============================================================================

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from app.db.models import Base

engine = None
SessionLocal = None


def init_db():
    """Inicializa o engine e cria as tabelas se não existirem."""
    global engine, SessionLocal
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,   # reconecta automaticamente se a conexão cair
        pool_size=5,
        max_overflow=10,
    )
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)


def get_db():
    """
    Dependency do FastAPI.
    Uso: db: Session = Depends(get_db)
    """
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
