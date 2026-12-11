"""向量化嵌入服务"""
"""embedder: embedding 抽象层。
FakeEmbedder 用于开发与 CI（不联网、免费、可复现）；RealEmbedder 于 12.13 接入真模型。
"""
import hashlib
from typing import Protocol


class Embedder(Protocol):
    dim: int

    def embed(self, text: str) -> list[float]: ...


class FakeEmbedder:
    """确定性假向量：sha256 映射到固定维度。

    性质：相同文本 → 相同向量（可复现）；不同文本 → 不同向量。
    局限：语义相近的文本向量并不相近，所以检索质量差 —— 只能用于跑通链路与单测。
    """

    def __init__(self, dim: int = 384):
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        if not text or not text.strip():
            raise ValueError("embed 输入不能为空")
        raw = hashlib.sha256(text.encode("utf-8")).digest()   # 32 bytes
        buf = (raw * (self.dim // len(raw) + 1))[: self.dim]
        return [b / 255.0 for b in buf]