# -*- coding: utf-8 -*-
"""P193：zh 母版「国内」在输华语境下歧义，须改写为「中国境内/中国客户」。

I-09（橄榄油 CIFER 注册）与 I-10（橄榄油等级与注册范围）连续两篇实测：
母版写「西班牙一家装油厂给国内客户供货」「给国内客户发过两批」，中文读者
理解为「中国客户」，但 48 语译稿中有 12 语（I-09）与 36 语（I-10）译成
「本国客户 / 当地客户 / 国内の顧客 / 국내 고객 / klient vendas」，即把
「国内」当成出口国（西班牙）的国内市场——语义整个反转，而块结构、数字锚、
术语契约全绿，机检零覆盖，只有逐语回读才发现。

根因在母版侧：输华内容里「国内」的主语是中国，但该词本身不携带主语。
把母版改写为「中国客户 / 中国境内」即可一次性消掉全部译语的歧义空间，
不需要给 47 语各建一张「domestic/local」误形表（那类词在各语都是常用词，
按词表判会大面积误伤）。

判据口径（只判母版，零误伤设计）：
  * 只在 master_lang == "zh" 时生效；
  * 正文出现「国内」且其前两字不是「中国」时 → warning；
  * 母版无「国内」→ 不判；译语完全不参与判定（避免误伤）。
"""
import re

RULE = "P193"
RULES = [RULE]
PHASE = 30
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["master"]
SEVERITY = "warning"

COVERAGE = {"langs": ["zh"], "zones": ["body"]}

RATIONALE = {
    RULE: "I-09/I-10 连续两篇逐语审计回流（2026-12-17）：母版「国内客户」被 "
          "12 语（I-09）与 36 语（I-10）译成「本国/当地客户」，语义反转（应为"
          "中国客户），机检全绿。根因是「国内」不携带主语，输华语境下易被读成"
          "出口国的国内市场。判据只判 zh 母版：出现未带「中国」限定的「国内」即"
          "提示改写为「中国境内/中国客户」，从源头消歧；不给译语建 domestic 误形"
          "表（各语该词均为常用词，词表判定会大面积误伤）。",
}

_HIT = re.compile(r"国内")


def run(view, emit):
    for art in view.articles:
        if getattr(art, "master_lang", None) != "zh":
            continue
        body = getattr(art, "master_body", "") or ""
        if not body:
            continue
        hits = []
        for m in _HIT.finditer(body):
            s = m.start()
            prev2 = body[max(0, s - 2):s]
            if prev2.endswith("中国"):
                continue                       # 「中国国内」已限定，放行
            ctx = body[max(0, s - 20):m.end() + 20].replace("\n", " ").strip()
            hits.append(ctx)
        if not hits:
            continue
        emit(RULE, SEVERITY, "zh/%s" % art.slug,
             "母版出现未限定的「国内」%d 处（输华语境下主语是中国，译语易读成"
             "出口国国内市场，I-09/I-10 实测 12/36 语整句反转）——建议改写为"
             "「中国境内」「中国客户」等带主语的表述：…%s…"
             % (len(hits), hits[0]))
