"""向量库封装，chroma 增删查"""
"""vector_store: Chroma 唯一封装层（补丁① 落点）。
铁律：tenant_id 必填、无默认值 —— 结构上不允许漏传。
"""
from pathlib import Path

import chromadb

_DB_DIR = Path(__file__).resolve().parents[2] / "chroma_db"


def _persistent_client():
    _DB_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(_DB_DIR))


class VectorStore:
    def __init__(self, client=None, collection_name: str = "kb_chunks"):
        # 默认持久化；内存版只能由测试显式注入
        self._client = client if client is not None else _persistent_client()
        self._name = collection_name


    def _coll(self):
        return self._client.get_or_create_collection(self._name)

    def add(self, tenant_id: str, doc_id: str,
            chunks: list[str], vectors: list[list[float]]) -> int:
        # ✅ 新增这一行：强制转为字符串，防御外部传入 int
        tenant_id = str(tenant_id)

        if not tenant_id:
            raise ValueError("tenant_id 不能为空")            # 必填，无默认
        coll = self._coll()

        # ① 先删该租户该文档的旧块：文档变短时不残留"幽灵片段"
        coll.delete(where={"$and": [{"tenant_id": tenant_id},
                                    {"doc_id": doc_id}]})

        # ② ID 带租户前缀：不同租户上传同名文件不再撞车
        #    ③ 用 upsert：同 ID 重复写变成覆盖，不再静默丢弃
        coll.upsert(
            ids=[f"{tenant_id}:{doc_id}:{i}" for i in range(len(chunks))],
            documents=chunks,
            embeddings=vectors,
            metadatas=[{"tenant_id": tenant_id, "doc_id": doc_id,
                        "chunk_index": i} for i in range(len(chunks))],
        )
        return len(chunks)

    def query(self, tenant_id: str, query_vector: list[float],
              top_k: int = 3) -> list[dict]:
        tenant_id = str(tenant_id)

        if not tenant_id:
            raise ValueError("tenant_id 不能为空")            # 漏传直接炸
        coll = self._coll()
        total = coll.count()
        if total == 0:
            return []
        res = coll.query(
            query_embeddings=[query_vector],
            n_results=min(top_k, total),
            where={"tenant_id": tenant_id},                  # ★ 强制注入
        )
        return [
            {"chunk_id": cid, "text": doc, "score": dist, "meta": meta}
            for cid, doc, dist, meta in zip(
                res["ids"][0], res["documents"][0],
                res["distances"][0], res["metadatas"][0],
            )
        ]

    def reset(self) -> None:
        """删除整个集合（开发期重灌 / 换模型重建用）。"""
        try:
            self._client.delete_collection(self._name)
        except Exception:
            pass          # 集合本来不存在就忽略；各版本异常类型不统一，不硬编码


    def count_doc(self, tenant_id: str, doc_id: str) -> int:
        """某文档在库里的块数，列表接口的 chunk_count 用。

        用 get(where=...) 而不是 count()：Chroma 的 count() 不接受 where 过滤。
        注意这是按文档查一次，文档多了要改成批量；当前个位数文档够用。
        """
        got = self._coll().get(where={"$and": [
            {"tenant_id": str(tenant_id)},
            {"doc_id": str(doc_id)},
        ]})
        return len(got["ids"])

    def delete_doc(self, tenant_id: str, doc_id: str) -> None:
        """硬删某文档的全部块，删文档接口用。

        两个条件都必须带：只传 doc_id 会删掉别的租户的同号文档 —— 这是最危险的越权。
        """
        self._coll().delete(where={"$and": [
            {"tenant_id": str(tenant_id)},
            {"doc_id": str(doc_id)},
        ]})

    def count(self) -> int:
        """集合内条目数。"""
        return self._coll().count()
