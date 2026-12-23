# -*- coding: utf-8 -*-
"""P34：非 CJK 语向不出现全角标点

全角逗号/句号出现在拉丁、阿拉伯、西里尔语向，是翻译工具或编辑器残留。
"""
import re

from plugins._fmt import fmt_hits

# v2：条内分项序号「（1）」「（一）」属站方 R22 口径（全角序号），
# 与 P34「非 CJK 禁全角」冲突；判定前先等长掩掉，只放行这一形态。
_ITEM_RE = re.compile(u"（[0-9０-９一二三四五六七八九十百]{1,4}）")


def _mask_items(text):
    """把「（N）」「（一）」等条内分项序号替换为等长占位符。"""
    return _ITEM_RE.sub(lambda m: "\u2063" * len(m.group(0)), text)
from core.textutil import _line_of
from core.consts import CJK_LANGS

# FULLWIDTH_PUNCT_RE（原 core/consts/rules.py，第四批 4a 归位：单用名随判据走）
# P34：全角标点（CJK 正字法之外的残留）
FULLWIDTH_PUNCT_RE = re.compile(r"[\uFF0C\u3002\uFF1B\uFF1A\uFF1F\uFF01\u3001\uFF08\uFF09\u300C\u300D\u300E\u300F\u3010\u3011\u300A\u300B\u3008\u3009]")

RULE = "P34"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "zh/ja/ko 用全角标点是正字法；其余语向出现全角标点只有一种来源——从中文母版直接复制未替换。站方字体对全角标点的宽度处理与半角不同，整段会参差不齐，且检索按半角匹配，全角标点会让长句搜不到。"
          " v2（REG396 回流 2026-12-08）：站方 R22 要求法规条内分项写成全角"
          "「（1）（2）」，be/bg/ru/uk 等语向照办后与 P34「非 CJK 禁全角」"
          "直接冲突，每篇 4 语各 1 条 warning 全为假红；v2 在判定前等长掩掉"
          "「（数字/中文数字）」，其余全角标点（，。；：？！、引号）照旧报。",
}


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            body = art.body(lg)
            tag = "%s/%s" % (lg, art.slug)
            # B-08 回流实测：掩码必须与原文**等长**。旧实现把图片/链接标记
            # 折叠成单个 \u2063，再拿 bare 里的命中偏移到 body 上数行号——
            # 任何位于标记之后的命中，行号整体前漂（uk 正文 12/14/20 行被
            # 报成 10/12/16 行，审计要靠人工二次定位）。等长掩码保持偏移
            # 一致，命中集合与旧行为完全相同，仅行号回查恢复精确。
            bare = re.sub(r"!\[[^\]]*\]\([^)]*\)",
                          lambda m: "\u2063" * len(m.group(0)), body)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)",
                          lambda m: "\u2063" * len(m.group(0)), bare)
            if lg in CJK_LANGS:
                continue
            # v2：条内分项序号（全角括号 + 序号）先掩码，其余全角标点照判
            bare = _mask_items(bare)
            hits = [(_line_of(body, m.start()), "%r" % m.group(0))
                    for m in FULLWIDTH_PUNCT_RE.finditer(bare)]
            if hits:
                emit(RULE, SEVERITY, tag,
                     "非 CJK 语言出现全角标点: " + fmt_hits(hits))

