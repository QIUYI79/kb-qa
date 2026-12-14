"""api/chat: 问答。租户只从 deps 注入，接口签名里没有 tenant_id。"""
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.vector_store import VectorStore
from app.deps import get_current_tenant
from app.services.embedder import RealEmbedder
from app.services.generator import generate
from app.services.retriever import retrieve

router = APIRouter(prefix="/api/chat", tags=["chat"],
                   dependencies=[Depends(get_current_tenant)])


@lru_cache(maxsize=1)
def _get_store() -> VectorStore:
    """延迟构造：模块 import 时不连库、不读 key，避免 import 阶段就崩。"""
    return VectorStore(collection_name="kb_chunks_v2")


@lru_cache(maxsize=1)
def _get_embedder() -> RealEmbedder:
    return RealEmbedder()


class ChatIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)


class SourceOut(BaseModel):
    chunk_id: str
    score: float = Field(description="L2 距离，越小越相近")


class ChatOut(BaseModel):
    answer: str
    citations: list[int] = Field(
        description="答案实际用到的合法编号（升序去重），评测脚本读这个字段")
    bad_citations: list[int] = Field(
        description="越界引用编号，空列表表示全部合法；仅用于调试")
    sources: list[SourceOut]


@router.post("", response_model=ChatOut)
def chat(body: ChatIn, tenant: str = Depends(get_current_tenant)):
    hits = retrieve(body.question, tenant, _get_embedder(), _get_store(),
                    top_k=body.top_k)
    if not hits:
        raise HTTPException(status_code=404, detail="未找到相关内容")

    result = generate(body.question, hits)

    return ChatOut(
        answer=result["answer"],
        citations=result["citations"],
        bad_citations=result["bad_citations"],
        sources=[SourceOut(chunk_id=h["chunk_id"], score=float(h["score"]))
                 for h in hits],
    )
