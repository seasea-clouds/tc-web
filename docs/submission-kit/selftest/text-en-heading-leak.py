# -*- coding: utf-8 -*-
"""自检：P113 —— 非英语向章/条英文词头残留（REG348 回流）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P113"


def _append(work, lang, sentence):
    p = H.lang_file(work, lang, "regulation")
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def mutate_de(work):
    """正向：德语篇出现 Chapter/Article 词头即报。"""
    _append(work, "de", "Chapter I Allgemeine Bestimmungen")
    _append(work, "de", "Article 12 Führt ein ausländisches Unternehmen ...")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P113 未报出德语篇的 Chapter/Article 残留")


def mutate_fr_ok(work):
    """负向：法语 Article 是本语正字，不得报；再注入 Chapter 必须报。"""
    _append(work, "fr", "Article 12 Lorsqu'une société étrangère exporte ...")
    if H._rules_hit(work, RULE):
        raise AssertionError("P113 对法语 Article 误报")
    _append(work, "fr", "Chapter I Dispositions générales")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P113 未报出法语篇的 Chapter 残留")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P113", mutate_de, "de 章/条英文词头残留", "regulation"),
        ("P113", mutate_fr_ok, "fr Article 合法·Chapter 仍报", "regulation"),
    ]))
