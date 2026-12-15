r"""task_kb_ingest: 文档入库异步任务。

实现规格与逐步问题见：D:\Personal Interview Assistant\kb-qa-入库任务-家教讲义.md

动手前先确认一件事：
worker 是独立进程 —— 它不共享 FastAPI 的 SQLAlchemy session，
也不共享 chat.py 里那个 @lru_cache 的 embedder。
"""
from app.workers.celery_app import celery_app
import logging
from celery import shared_task
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.document import Document
from app.models.task import Task


logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="kb.ingest_document",
                 max_retries=3, default_retry_delay=10)
def ingest_document(self, document_id: int) -> dict:
    """TODO: 由你实现。六步顺序见讲义第 3 节，四个事务边界见第 2 节。"""
    raise NotImplementedError("待实现")