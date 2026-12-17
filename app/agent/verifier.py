"""agent/verifier: 三档裁决 accept / retry / refuse。

不是打分器，是守门人 —— 只有三个动作。

★ 为什么必须同时收 citations 和 bad_citations：
   generate() 返回的 citations 是"已过滤的合法编号"，只拿它判断越界永远是 False，
   retry 分支会变成死代码。越界信息在 bad_citations 里。
"""
from dataclasses import dataclass

REFUSE_PHRASES = ("资料中没有提及", "资料中未提及", "无法根据资料回答")


@dataclass
class Verdict:
    action: str        # accept | retry | refuse
    reason: str


def verify(answer: str, citations: list[int], bad_citations: list[int],
           n_chunks: int, hits: int) -> Verdict:
    """三档裁决。

    refuse —— 检索为空 / 答案明确表示资料不足
    retry  —— 有内容但引用越界或缺引用（回灌缺失点再检索一次）
    accept —— 引用合法且非空
    """
    if hits == 0:
        return Verdict("refuse", "检索无结果")
    if any(p in answer for p in REFUSE_PHRASES):
        return Verdict("refuse", "模型判定资料不足")
    if bad_citations:
        return Verdict("retry", f"引用越界: {bad_citations}")
    if not citations:
        return Verdict("retry", "答案未标注引用")
    valid = set(range(1, n_chunks + 1))
    if not set(citations) <= valid:          # 双保险：调用方传了未过滤的 citations 也不放行
        return Verdict("retry", f"引用越界: {sorted(set(citations) - valid)}")
    return Verdict("accept", "引用合法")