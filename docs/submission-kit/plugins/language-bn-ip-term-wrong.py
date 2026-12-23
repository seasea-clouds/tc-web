# -*- coding: utf-8 -*-
"""P195：孟加拉语「知识产权」误作 বুদ্ধিজীবী সম্পদ（字面「知识分子财产」）

G-09（马德里指定中国换发与海关备案）47 语人工逐语审核实测：bn 译者把
「知识产权」写成 বুদ্ধিজীবী সম্পদ / বুদ্ধিজীবী সম্পত্তি。বুদ্ধিজীবী 是
「知识分子」的形容词（বুদ্ধিজীবী = intellectual 名词/形容词），字面义
「知识人财产」，与同文 WIPO 全称里的 বিশ্ব মেধাস্বত্ব সংস্থা 自相矛盾。
孟加拉语商标、海关、WIPO 语境通行词是 মেধাস্বত্ব（知识产权）。
判据：bn 语向题录 + 正文出现 বুদ্ধিজীবী 紧跟 সম্পদ/সম্পত্তি（允许空格），
报 warning。全库实测另有 3 篇存量稿件同形命中（C-02、REG294、REG332），
故定 warning 而非 error：不阻断存量他篇，但新稿必须用通行词。
"""
import re

RULE = "P195"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": ["bn"], "zones": ["frontmatter", "body"]}

RATIONALE = {
    RULE: "G-09 人工终审回流（2026-12-16）：bn 把「知识产权」写成 বুদ্ধিজীবী সম্পদ"
          "（知识分子财产），同文 WIPO 全称却用 মেধাস্বত্ব，前后两套词形。"
          "全库 3 篇存量同形，warning 级点名交人工，不做全局 error。",
}

_BAD = re.compile(r"বুদ্ধিজীবী\s*(?:সম্পদ|সম্পত্তি)")


def run(view, emit):
    for art in view.articles:
        if "bn" not in art.parsed:
            continue
        fm = art.fm("bn") or {}
        blob = " ".join([str(fm.get("title") or ""),
                         str(fm.get("excerpt") or ""), art.body("bn")])
        hits = _BAD.findall(blob)
        if hits:
            emit(RULE, SEVERITY, "bn/%s" % art.slug,
                 "孟加拉语把「知识产权」写成 বুদ্ধিজীবী সম্পদ（知识分子财产，"
                 "字面误译），本语通行词是 মেধাস্বত্ব：全文命中 %d 处" % len(hits))