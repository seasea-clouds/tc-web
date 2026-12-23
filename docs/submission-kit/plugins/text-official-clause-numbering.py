# -*- coding: utf-8 -*-
"""P162：官方条号「一、二、三」不得写成块首阿拉伯序号

REG397（2026-12-12）实测：21 个语种把公告的「一、二、三…」写成块首
`1.` `2.` `3.`，Markdown 按有序列表解析，一个编号在单语种里派生 5 条错
（R22 块型不符 + P21/P22/P23 数字列表），21 语 × 6 块 × 5 条 ≈ 250 条
error，占该篇 274 error 的九成。真正的修法只有一条：**删掉块首编号**，
不是补 `-` 也不是改列表样式；但原判据只报「该块应为 PARA 实为 LIST」，
编写者会先去改格式。

判据口径：逐语逐块比对母版。母版该块不以阿拉伯序号起头，而译文该块以
`1.` / `2)` / `3、` 起头（1–2 位数字 + 点/右括号/顿号 + 空格），即报
warning，并直接给出「删编号」的修法。落款日期形（`1. prosince 2026` 这类
含四位年份的短块）不在此条射程，交给 P96。

跳过：母版该块本身以数字起头（官方原文确有编号）、译文块首是 `(1)` 这类
半角括号序号（与母版一致）、`<!-- original -->` 锚点块。
"""
import re

RULE = "P162"
RULES = [RULE]
PHASE = 20
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG397（2026-12-12）：21 语把官方条号写成块首 1. 2. 3.，被解析成"
          "有序列表，单篇派生约 250 条 error；R22 只报块型不符，编写者会去改"
          "格式而不是删编号。本条按母版逐块对齐，直接给出「删编号」修法。",
}

_ORD = re.compile(r"^(\d{1,2})([.)、．])\s*")
_ZH_ORD = re.compile(r"^(\d{1,2})([.)、．])")
_YEAR = re.compile(r"(19|20)\d{2}")


def _is_ord(text):
    return bool(_ORD.match(text or ""))


def run(view, emit):
    for art in view.articles:
        try:
            zb = art.blocks("zh")
        except Exception:                                    # noqa: BLE001
            continue
        if not zb:
            continue
        for lg in art.langs:
            if lg == "zh":
                continue
            try:
                tb = art.blocks(lg)
            except Exception:                                # noqa: BLE001
                continue
            for bi, block in enumerate(tb):
                if not block or not _is_ord(block):
                    continue
                if block.strip() == "<!-- original -->":
                    continue
                head = block.lstrip()[:48]
                if len(_YEAR.findall(head)) and len(block) <= 40:
                    continue                                 # 落款日期，交给 P96
                src = zb[bi] if bi < len(zb) else ""
                if src and _ZH_ORD.match(src.strip()):
                    continue                                 # 母版本身有编号
                m = _ORD.match(block.lstrip())
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第 %d 块以 %r 起头：该块对应母版第 %d 块（官方条号「一、二、"
                     "三」或普通段，母版不以数字起头），Markdown 会把它当有序列表，"
                     "连带触发块型与列表判据；修法是**删掉块首编号**，直接从句子"
                     "第一个词开始，不要改成 - 或其它列表样式：%r"
                     % (bi + 1, m.group(0) if m else "数字", bi + 1,
                        block.lstrip()[:40]))
