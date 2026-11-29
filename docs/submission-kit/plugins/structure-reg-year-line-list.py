# -*- coding: utf-8 -*-
"""R35：法规正文单行「YYYY. …」年份起首块被 Markdown 解析成有序列表

REG298（NMPA 2021 年第 126 号公告）hu 稿 B05 原写 `2021. évi **126** számú`，
行首 `2021.` 与有序列表 `1.` 同形，core 结构解析把整块判成 LIST，P21/P22/P23
连锁报红 29 条，真正的问题只是日期/文号行的写法。P96 只覆盖正文末尾 5 块的
落款日期，管不到公告头/正文中间。本条扫全文：单行块、以四位年份+点+空格开头
即报 error，提示在年份前加公告类型词（`A 2021. évi …`）或改成不以 `YYYY.`
开头的句子。

只认单行块，避免把真正的多年份列表误伤；官方尺 regulation 正文基线为零。
"""
import re

RULE = "R35"
RULES = [RULE]
PHASE = 60
CATEGORY = "structure"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"
ENABLED = True

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG298 逐语审计实证（2026-11-27）：hu B05 `2021. évi **126** számú` "
          "单行成块，行首四位年份+点被 Markdown 当作有序列表，P21/P22/P23 "
          "连带 P26 共 29 条 error；改写成 `A 2021. évi **126** számú közlemény` "
          "后块签名与 zh 一致、全部归零。P96 仅覆盖正文末尾落款日期，公告头/"
          "正文中间的年份起首行是盲区。本条只判单行块，避免多年份真列表误伤。",
}

_YEAR_LINE = re.compile(r"^\d{4}\.\s+\S")
_LIST_LINE = re.compile(r"^\s*\d+[.)]\s+")


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            for block in art.blocks(lg):
                lines = [ln for ln in block.splitlines() if ln.strip()]
                if len(lines) != 1:
                    continue
                line = lines[0].strip()
                if _YEAR_LINE.match(line) and _LIST_LINE.match(line):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "单行年份起首块 %r 会被 Markdown 解析为有序列表，"
                         "P21/P22/P23 会连锁报红；请在年份前加公告类型词"
                         "（如 A 2021. évi … / Im Jahr 2021 …）或改写为不以 "
                         "YYYY. 开头的句子" % line)


def review(finding, view):
    return finding
