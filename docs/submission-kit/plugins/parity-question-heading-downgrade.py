# -*- coding: utf-8 -*-
"""P163：设问式标题的语义降级（「哪些 X」→「多少 X」）

母版 H2 用「哪些/哪个」提开放式清单问句，答案是**一国一行的名单**；译成
「多少/hou many/koliko」就把问句变成计数问句，答案类型从「名单」变成「数字」，
而句式、长度、标点全部合法，P23 大纲对齐、P161 标题翻译都在绿区。

判据只双向锚定，不放开：
  ① 母版同块必须是 H2 且含「哪些/哪个/哪一种」；
  ② 译文同块必须是 H2，且命中本语「多少」疑问词（整词/边界锚定）。
两条同时成立才报。母版不含设问时不触发，因此正文里合法出现的「多少」不受影响。
"""
import re

RULE = "P163"
RULES = [RULE]
PHASE = 60
CATEGORY = "parity"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "v2.34 立规（D-22 47 语人工直读实证）：母版 H2「名单覆盖哪些国家，"
                    "出处哪一年」，hr 译作 `Koliko zemalja obuhvaća popis`、sr 译作"
                    "`Колико земаља обухвата списак`——「多少国家」。设问类型被换掉，"
                    "后面整段名单式回答与标题失配，机检全绿。同类降级在 ca/ro/hu 等语"
                    "的「哪些/多少个」上也常见，故按母版设问词做锚、按本语疑问词表判红。",
}

# 母版侧：开放式清单设问
_ZH_ASK = re.compile(r"哪些|哪个|哪一种|何种")

# 译文侧：计数式疑问词（只收无歧义形式；单字母/超短形一律不收）
_LANG_ASK = {
    "en": r"\bhow many\b",
    "es": r"\bcu[aá]nt[oa]s\b",
    "fr": r"\bcombien\b",
    "de": r"\bwie\s*viele\b",
    "pt": r"\bquant[oa]s\b",
    "it": r"\bquant[ei]\b",
    "nl": r"\bhoeveel\b",
    "da": r"\bhvor\s+mange\b",
    "no": r"\bhvor\s+mange\b",
    "sv": r"\bhur\s+m[aå]nga\b",
    "af": r"\bhoeveel\b",
    "pl": r"\bile\b",
    "cs": r"\bkolik\b",
    "sk": r"\bko[lľ]ko\b",
    "sl": r"\bkoliko\b",
    "hr": r"\bkoliko\b",
    "sr": r"\bколико\b",
    "bg": r"\bколко\b",
    "ru": r"\bсколько\b",
    "uk": r"\bскільки\b",
    "be": r"\bколькі\b",
    "ro": r"\bc[aâ][țt]i\b|\bc[aâ]te\b",
    "hu": r"\bh[aá]ny\b",
    "fi": r"\bmon(tako|ta)\b|kuinka\s+monta",
    "el": r"\bπ[οό]σ(ε[ςσ]|α|οι)\b",
    "tr": r"\bka[çc]\b",
    "az": r"\bne[çc][əe]\b",
    "ka": r"\bრამდენი\b",
    "hy": r"\bքանի\b",
    "he": r"\bכמה\b",
    "ar": r"\bكم\s+عدد\b|\bكم\s+بلد",
    "fa": r"\bچند\b",
    "ur": r"\bکتن[ےی]\b",
    "hi": r"\bकितन[ेी]\b",
    "bn": r"\bকত(টি|টি)?\b",
    "ne": r"\bकतिवटा\b|\bकति\s+देश\b",
    "si": r"\bකීයක්\b|\bකොපමණ\b",
    "ta": r"\bஎத்தனை\b|\bஎவ்வளவு\b",
    "vi": r"\bbao\s+nhi[eê]u\b",
    # id/ms 的 berapa 也用于「哪一年」（Tahun Berapa），须限定到「多少国家」
    "id": r"\bberapa\s+(negara|banyak)\b",
    "ms": r"\bberapa\s+(negara|banyak)\b",
    "th": r"\bกี่\b|\bเท่าไร\b",
    "sw": r"\bngapi\b",
    "ja": r"何か国|いくつ",
    "ko": r"\b몇\b",
    "ca": r"\bquants\b|\bquantes\b",
    "sq": r"\bsa\s+(vende|shtete)\b",
}

_CACHE = {}


def _rx(lg):
    if lg not in _CACHE:
        pat = _LANG_ASK.get(lg)
        _CACHE[lg] = re.compile(pat, re.I) if pat else None
    return _CACHE[lg]


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        base = art.blocks(ml)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            rx = _rx(lg)
            if rx is None:
                continue
            cur = art.blocks(lg)
            for bi, zb in enumerate(base):
                if bi >= len(cur):
                    break
                if not zb.startswith("## ") or not _ZH_ASK.search(zb):
                    continue
                tb = cur[bi]
                if not tb.startswith("## "):
                    continue
                m = rx.search(tb)
                if m:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块设问式标题被降级为计数问句：母版「%s」→ 本语命中「%s」"
                         "（应保留「哪些国家」的清单式设问）"
                         % (bi + 1, zb[3:33].strip(), m.group(0)))
