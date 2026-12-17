import pytest
from app.agent.verifier import verify


@pytest.mark.parametrize("answer,cites,bad,hits,expect", [
    ("资料中没有提及", [], [], 3, "refuse"),
    ("资料中未提及", [], [], 0, "refuse"),      # hits=0 优先于文案
    ("答案[1]", [1], [], 3, "accept"),
    ("答案[1][9]", [1], [9], 3, "retry"),        # 靠 bad_citations 触发 —— 原计划这条是死分支
    ("答案无引用", [], [], 3, "retry"),
])
def test_verify_three_tiers(answer, cites, bad, hits, expect):
    assert verify(answer, cites, bad, 3, hits).action == expect