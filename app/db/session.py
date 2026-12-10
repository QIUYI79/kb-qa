"""数据库会话、连接管理"""
"""db/session: 引擎与会话工厂。SQLite 起步，可换 PostgreSQL。"""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base


DATABASE_URL = "sqlite:///./kb.db"

engine = create_engine(
    DATABASE_URL,
    # check_same_thread + timeout：为阶段二的并发评测（Runner 并发=2）预留
    connect_args={"check_same_thread": False, "timeout": 15},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
