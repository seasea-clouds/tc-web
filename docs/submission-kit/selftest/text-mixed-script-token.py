# -*- coding: utf-8 -*-
"""自检：P115 —— 词内混用两套字母（REG348 回流）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P115"


def _append(work, lang, sentence):
    p = H.lang_file(work, lang, "regulation")
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def mutate_sr(work):
    """正向：塞尔维亚语正文出现 `стoci`（西里尔 ст + 拉丁 oc i）即报。"""
    _append(work, "sr", "Приплодна стoci и живина извозе се у Кину.")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P115 未报出 sr 篇的 стoci 混写字")


def mutate_hy_ok(work):
    """负向：亚美尼亚语连字符复合与亚美尼亚句号属合法混排，不得报；再注入 `уdeo` 必须报。"""
    _append(work, "hy", "GACC-ը և QR-կոդը գործում են III։")
    if H._rules_hit(work, RULE):
        raise AssertionError("P115 对连字符复合 / 亚美尼亚句号误报")
    _append(work, "hy", "Տեսանյութը՝ уdeo տեղադրվում է փաթեթում։")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P115 未报出 hy 篇的 уdeo 混写字")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P115", mutate_sr, "sr стoci 混写字", "regulation"),
        ("P115", mutate_hy_ok, "hy 连字符/句号合法·уdeo 仍报", "regulation"),
    ]))
