"""api/kb: 文档上传。落盘 + 建任务，向量化交给 worker（当前 worker 未实现）。"""
import hashlib
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document, Task
from app.db.session import get_db
from app.deps import get_current_tenant
from app.services.parser import SUPPORTED
from app.workers.task_kb_ingest import ingest_document


router = APIRouter(prefix="/api/documents", tags=["documents"])

_FILES_DIR = Path(__file__).resolve().parents[2] / "data" / "files"
_MAX_BYTES = 5 * 1024 * 1024          # 单文件 5MB 上限，防止大文件打爆内存


@router.post("", status_code=202)
def upload(file: UploadFile = File(...),
           tenant: str = Depends(get_current_tenant),
           db: Session = Depends(get_db)):
    name = file.filename or "unnamed.md"
    suffix = Path(name).suffix.lower()
    # 先校验类型：否则文件落盘后 parse 阶段才炸，留下孤儿文件
    if suffix not in SUPPORTED:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型 {suffix or '(无后缀)'}，仅支持 {sorted(SUPPORTED)}")

    raw = file.file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="文件为空")
    if len(raw) > _MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"文件超过 {_MAX_BYTES // 1024 // 1024}MB 上限")

    md5 = hashlib.md5(raw).hexdigest()
    tid = int(tenant)

    # 租户内去重（库里的复合唯一约束兜底并发）
    exist = db.scalar(select(Document).where(
        Document.tenant_id == tid, Document.md5 == md5))
    if exist:
        raise HTTPException(status_code=409, detail="文件已存在")

    _FILES_DIR.mkdir(parents=True, exist_ok=True)
    dest = _FILES_DIR / f"{uuid.uuid4().hex}_{name}"
    dest.write_bytes(raw)

    try:
        doc = Document(tenant_id=tid, filename=name, file_path=str(dest),
                       md5=md5, status="pending")
        db.add(doc)
        db.flush()
        task = Task(tenant_id=tid, document_id=doc.id, type="ingest",
                    status="PENDING")
        db.add(task)
        db.commit()
    except Exception:
        # 落库失败就把刚写的文件删掉，不留孤儿
        db.rollback()
        dest.unlink(missing_ok=True)
        raise
    # 投递失败必须落库：否则表里永远 PENDING，分不清"没投递"还是"没执行"
    try:
        ingest_document.delay(doc.id)
    except Exception as exc:
        task.status = "FAILURE"
        task.error = f"任务投递失败: {exc}"[:500]
        db.commit()
        raise HTTPException(status_code=503, detail="任务队列不可用，请稍后重试")


    return {"doc_id": doc.id, "task_id": task.id, "status": "accepted"}