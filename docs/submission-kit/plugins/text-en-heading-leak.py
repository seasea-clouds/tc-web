# -*- coding: utf-8 -*-
"""P113：非英语向的章标题 / 条文起头残留英文 Chapter、Article

REG348 实测：任务书把「章标题用 Chapter + 罗马数字、条文用 Article N」按字面下发，
21 个语向（de/es/fr/pt/it/nl/ru/uk/bg/sr/be/ar/fa/ur/hi/bn/ne/si/he/vi/id）照抄，
全篇 5 个章标题 + 22 条条文全部是英文词头，机检（P23/P22 只查块数行数）全绿，
只有逐语直读才能发现。法语与加泰罗尼亚语的 `Article` 是本语正字，不判红。

判据：法规/文章正文块以 `Chapter` + 罗马数字或以 `Article` + 阿拉伯数字起头，
且语向不在白名单（en 全放行；fr/ca 放行 Article），即判 error。
"""
import re

RULE = "P113"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": ["es", "fr", "de", "ja", "pt", "ru", "ar", "ko", "it", "nl",
                      "tr", "vi", "id", "th", "hi", "pl", "sv", "el", "cs", "ro",
                      "hu", "fi", "da", "no", "uk", "bg", "hr", "sr", "sk", "sl",
                      "ms", "ka", "he", "sw", "bn", "ca", "fa", "ur", "ta", "af",
                      "sq", "az", "hy", "be", "ne", "si", "zh"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "REG348 实测：任务书按字面写「Chapter + 罗马数字」「Article N」，21 个语向"
          "整篇照抄英文词头（5 章 + 22 条），P22/P23 只看块数与行数，全绿漏检。"
          "判据按语向白名单拦英文词头：en 全放行；fr/ca 的 Article 为本语正字放行；"
          "其余语向出现行首 Chapter/Article 即 error，替代写法用本语章/条词。",
}

_CH = re.compile(r"(?m)^\s*Chapter\s+[IVX]+\b")
_ART = re.compile(r"(?m)^\s*Article\s+\d{1,3}\b")

_ART_OK = {"en", "fr", "ca"}


def run(view, emit):
    for art in view.articles:
        for lang in sorted(art.parsed):
            if lang == "en":
                continue
            hits = 0
            first = ""
            for bi, block in enumerate(art.blocks(lang)):
                m = _CH.match(block)
                if m:
                    hits += 1
                    first = first or "第%d块「%s」" % (bi + 1, m.group(0).strip())
                if lang not in _ART_OK:
                    m = _ART.match(block)
                    if m:
                        hits += 1
                        first = first or "第%d块「%s」" % (bi + 1, m.group(0).strip())
            if hits:
                emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                     "%s：共 %d 处英文章/条词头残留，须改本语章、条词形"
                     % (first, hits))


