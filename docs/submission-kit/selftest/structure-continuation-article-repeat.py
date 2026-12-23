# -*- coding: utf-8 -*-
"""R61 自检臂：在官方尺副本的 es 正文某块前重抄一个条号，断言报红，还原归零。"""
import re

import _harness as H


def _prepend_article(work, lang, text, block_index):
    p = H.lang_file(work, lang, "regulation")
    body = H.body_of(p)
    blocks = [b.strip() for b in re.split(r"\n\s*\n", body.strip()) if b.strip()]
    blocks[block_index] = text + " " + blocks[block_index]
    H.write_body(p, "\n\n".join(blocks) + "\n")


def arm_dup(work):
    # 官方尺 body 块序（0 基，frontmatter 已由 body_of 剥离）：
    #   0 解读段 / 1 `<!-- original -->` / 2 **Artículo 1** / 3 **Artículo 2**
    # 在条1 前再起一个「Artículo 2」，使条1 块起首变为 2，与紧随的条2 相邻同号
    # → 承接段重复条号。母版该块是条1（v4 口径 master_prev=1 ≠ 2），故必报。
    _prepend_article(work, "es", "Artículo 2", 2)


def _mod():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "plugins" / "structure-continuation-article-repeat.py"
    spec = importlib.util.spec_from_file_location("r61draft", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def year_not_article():
    """REG367 回流：四位年份前三位不得被判成条号。"""
    mod = _mod()
    assert mod._num("本公告は2027年1月1日施行。") is None
    assert mod._num("中国海関総署公告2026年第167号（…）") is None
    # 正向控制：真条号仍须识别
    assert mod._num("Artículo 2 cuando el declarante...") == 2
    # v6（存量体检 2026-12-21）：日期/附件/分类/量词短语不得当条号
    for bad in ("Den 1. September 2026", "Od 1. března 2025", "От 1 януари 2022",
                "Anhang 1: Zollabfertigungsleitfaden", "Annex 1 Export guide",
                "الفئة 1. دواء مبتكر", "الملحق 1 فئات التسجيل",
                "これら2項目は条件付き必須項目", "輸出申告書に申告事項が2つ"):
        assert mod._num(bad) is None, bad
    for good, n in (("Статья 81 数据", 81), ("Článek 3 申请", 3), ("Член 4 备案", 4),
                    ("Article 8 continuation", 8), ("第5条 施行", 5), ("Chapter 1 总则", 1)):
        assert mod._num(good) == n, good


def chapter_not_article():
    """REG366 回流：章/节标题序号不得进入条号相邻链。"""
    mod = _mod()
    m = ["第一章 总 则", "第一条 为了…", "第二节 技术评审"]
    assert mod._is_zh_heading(m, 0) is True
    assert mod._is_zh_heading(m, 1) is False
    assert mod._is_zh_heading(m, 2) is True
    # v5（REG382 回流）：母版章标题加粗后同样必须被识别，防止 37 语假红
    bold = ["**第一章**总则", "**第一条**为了规范…", "**第二章**注册", "**第一节**一般规定"]
    assert mod._is_zh_heading(bold, 0) is True
    assert mod._is_zh_heading(bold, 1) is False
    assert mod._is_zh_heading(bold, 2) is True
    assert mod._is_zh_heading(bold, 3) is True
    # 译语章标题仍可被 _num 解析，但 run 会按母版跳过
    assert mod._num("Chapter 1 General Provisions") == 1
    assert mod._num("第1章 総則") == 1
    assert mod._num("Глава 1 Общие положения") == 1


def same_article_subparagraph_allowed():
    """REG364 回流：同条分款（母版条号==本块条号）是合法体例，不得报红。"""
    mod = _mod()
    # 母版中文条号解析
    assert mod._zh_art_num("第二十九条第一款　在中华人民共和国境内…") == 29
    assert mod._zh_art_num("第十条　委托双方应当…") == 10
    assert mod._zh_art_num("第一百二十六条　有下列…") == 126
    assert mod._zh_art_num("第一章 总 则") is None
    # 同条分款：母版相邻两块条号同为 29，译语相邻两块同为 29 → 放行
    assert mod._should_report(29, 29, 29, 29) is False
    # 承接段重抄（母版该块无条号）→ 报
    assert mod._should_report(8, 8, None, 8) is True
    # 母版本块是条29、上一块是条28，译语把两块都写成 29 → 报
    assert mod._should_report(29, 29, 29, 28) is True
    # 译语把条1 块改写成条2 起首（母版 i-1=1、i=2），与后面条2 同号 → 报
    assert mod._should_report(2, 2, 2, 1) is True
    # 不同条号 → 不进入判定
    assert mod._should_report(30, 29, 30, 30) is False
    # 母版全篇无条号时与上一块同号仍须报（回归保护）
    assert mod._should_report(5, 5, None, None) is True


if __name__ == "__main__":
    rc = H.main([("R61", arm_dup, "es 第3块重抄条号，与第4块同号")])
    if rc:
        raise SystemExit(rc)
    year_not_article()
    chapter_not_article()
    same_article_subparagraph_allowed()
    print("R61 chapter-not-article OK")
    print("R61 year-not-article OK")
    print("R61 same-article-subparagraph OK")
    raise SystemExit(0)