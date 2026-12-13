"""文档入库、向量化、写入向量库流程"""
"""ingest: 写链路编排（解析 → 分块）。

只做“文件 → chunk 列表”，不碰 DB、不碰网络，
可以脱离数据库和 API Key 单独跑、单独测。
"""
from pathlib import Path

from app.services.parser import parse_file
from app.services.splitter import split

def build_chunks(path: str | Path,size: int = 200, overlap: int = 50) -> list:
    """文件 → 分块列表。纯编排，可单独调用（不依赖 DB / 网络）。"""
    text= parse_file(path)
    return split(text, size=size, overlap=overlap)

