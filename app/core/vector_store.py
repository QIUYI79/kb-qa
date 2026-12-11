"""向量库封装，chroma 增删查"""
"""vector_store: Chroma 唯一封装层（补丁① 落点）。
铁律：tenant_id 必填、无默认值 —— 结构上不允许漏传。
"""
import chromadb


class VectorStore:
    def __init__(self, client=None, collection_name: str = "kb_chunks"):
        self._client = client or chromadb.EphemeralClient()   # 内存版，测试不联网
        self._name = collection_name

    def _coll(self):
        return self._client.get_or_create_collection(self._name)

    def add(self, tenant_id: str, doc_id: str,
            chunks: list[str], vectors: list[list[float]]) -> int:
        if not tenant_id:
            raise ValueError("tenant_id 不能为空")            # 必填，无默认
        coll = self._coll()
        coll.add(
            ids=[f"{doc_id}_{i}" for i in range(len(chunks))],
            documents=chunks,
            embeddings=vectors,
            metadatas=[{"tenant_id": tenant_id, "doc_id": doc_id,
                        "chunk_index": i} for i in range(len(chunks))],
        )
        return len(chunks)

    def query(self, tenant_id: str, query_vector: list[float],
              top_k: int = 3) -> list[dict]:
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