"""只测两种「挂了就是事故」的情况。其余留到 12.23 补齐。"""
import pytest

from app.core.vector_store import VectorStore


@pytest.fixture
def store():
    import chromadb
    return VectorStore(client=chromadb.EphemeralClient())   # 显式内存版



def test_cross_tenant_isolation(store):
    """挂了 = 数据泄露。这是补丁① 的核心断言。"""
    store.add("t1", "d1", ["T1 机密"], [[0.1, 0.2, 0.3]])
    store.add("t2", "d2", ["T2 机密"], [[0.1, 0.2, 0.3]])

    hits = store.query("t1", [0.1, 0.2, 0.3], top_k=10)
    assert len(hits) == 1
    assert "T2" not in str([h["text"] for h in hits])


def test_query_without_tenant_raises(store):
    """挂了 = 将来有人漏传不报错，数据泄露且无感知。"""
    with pytest.raises(ValueError, match="tenant_id"):
        store.query("", [0.1, 0.2, 0.3])