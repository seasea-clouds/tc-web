# -*- coding: utf-8 -*-
"""P50：CTA 末行必须有终止标点（博客线；法规整类不判）

末块是给读者落地的一步，句号缺失在页面上表现为「句子没写完」。泰文没有句点
惯例，整语向豁免；法规以落款日期收尾，日期行天生不带标点，整类停判。

v1.70（A-10 阶段 3 回流，2026-12-03）：si 僧伽罗语句末标点是 `෴`（U+0DF4，
kundaliya，已在 EXCERPT_TERMINAL 与 punctuation 清单，但 metadata.P50_TERMINAL
漏收该形），本插件按语向扩展 `_LANG_TERMINAL["si"]`，避免改冻结层 core/consts；
其余语向仍用 P50_TERMINAL。
"""
from core.consts import P50_TERMINAL

# P50_NO_TERM_LANGS（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）

P50_NO_TERM_LANGS = {"th"}

RULE = "P50"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

# 语向级终止标点扩展：si 本土句末 `෴`（U+0DF4）是合法 kundaliya，
# 同族 bn/hi/ne 的 ।、hy ։、ur ۔ 已在 P50_TERMINAL；仅 si 漏收，插件层补。
_LANG_TERMINAL = {"si": frozenset("෴")}


def _terminal_for(lg):
    base = set(P50_TERMINAL)
    base |= set(_LANG_TERMINAL.get(lg, ()))
    return base

RATIONALE = {
    RULE: "v1.55 实测（M1 47 语审校第三批）：th/he/fa/af/ca/sw/bn/ta/vi/nl/tr/it/ur "
                    "十四语末行缺终止标点（bn 用 ।、hy 用 ։、ur 用 ۔、he 用 。，其余用 .），"
                    "读者看到最后一句没有句号，以为内容被截断。th 整语向豁免（泰文无句点"
                    "惯例，六篇一致缺）。v1.69 法规整类停判：公告以落款日期收尾，补句号"
                    "反而是改动官方文本的呈现。"
                    "v1.70（A-10 阶段 3 回流，2026-12-03）：si 句末 `෴`（U+0DF4 "
                    "kundaliya）已入 EXCERPT_TERMINAL 与 punctuation 清单，"
                    "但 metadata.P50_TERMINAL 漏收，si 末行以 `෴` 收尾被误判缺标点；"
                    "插件层按语向扩展 `_LANG_TERMINAL['si']`，不动冻结层 core/consts。",
}

def run(view, emit):
    for art in view.articles:
        if art.is_reg:
            continue
        for lg in sorted(art.parsed):
            if lg in P50_NO_TERM_LANGS:
                continue
            tail = [x.strip() for x in (art.body(lg) or "").split("\n")
                    if x.strip() and not x.lstrip().startswith("#")]
            if not tail:
                continue
            last = tail[-1].rstrip()
            if last and last[-1] not in _terminal_for(lg):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "末行结尾缺终止标点（当前收尾 %r，应加 %s 之一）"
                     % (last[-24:], "/".join(P50_TERMINAL[:6])))


