# -*- coding: utf-8 -*-
"""P112：同一篇译文内本语数字与 ASCII 数字混用

REG335 bn 译文实测：全篇数字用 ASCII（2026、97、80、15），仅文号一处写成
孟加拉数字 `২০২৬ সালের ৯৭ নং`，与上下文完全不一致；机检当时只查 ASCII 数字
是否覆盖母版锚点，看不见「本语数字形」存在，故未报警。

存量统计（14419 个 mdx）：本语数字在 fa/ur/ne/bn/ar/th/hi 六语共 7964 处，
多数篇目整篇统一用本语数字，属该语排印惯例，不可一律判红；真正的缺陷是
**同篇混用**——某篇只有极少数数字用了本语形、其余全是 ASCII。

判据口径：单篇单语内同时存在 ASCII 数字串与本语数字串，且本语串占比 < 25%
（ASCII 串 ≥ 10 个）时判 error，报出首处样点。整篇统一用本语数字（占比高）
或整篇 ASCII 都不报，避免对既有篇目造成大面积假红。
"""
import re

RULE = "P112"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": ["ar", "bn", "fa", "hi", "ne", "si", "ta", "th", "ur"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "REG335 bn 译文文号写成孟加拉数字 ২০২৬/৯৭，其余全篇为 ASCII 数字，"
          "同一文件两套数字体例。原判据只校验 ASCII 数字覆盖锚点，本语数字形"
          "不在扫描范围，故漏检。存量 14419 篇统计：fa/ur/ne/bn/ar/th/hi 六语"
          "本语数字共 7964 处，且多数篇目整篇统一使用，属该语排印惯例，"
          "一律判红会大面积假红。故判据只抓「同篇混用」：本语数字串存在、"
          "ASCII 串 ≥10 个、本语串占比 <25% 判 error；整篇统一用任一体例均放行。",
}

_NATIVE = re.compile(
    "[\u0660-\u0669\u06F0-\u06F9\u0966-\u096F\u09E6-\u09EF\u0A66-\u0A6F"
    "\u0AE6-\u0AEF\u0B66-\u0B6F\u0BE6-\u0BEF\u0C66-\u0C6F\u0CE6-\u0CEF"
    "\u0D66-\u0D6F\u0E50-\u0E59\u0ED0-\u0ED9\u0F20-\u0F29]+"
)
_ASCII = re.compile(r"[0-9]+")

_MIN_ASCII = 10
_MAX_NATIVE_SHARE = 0.25


def _first_sample(blocks):
    for bi, block in enumerate(blocks):
        m = _NATIVE.search(block)
        if m:
            s = block[max(0, m.start() - 20):m.start() + 20].replace("\n", " ")
            return bi + 1, s
    return None, ""


def run(view, emit):
    for art in view.articles:
        for lang in sorted(art.parsed):
            if lang not in COVERAGE["langs"]:
                continue
            blocks = art.blocks(lang)
            if not blocks:
                continue
            body = "\n".join(blocks)
            a = len(_ASCII.findall(body))
            n = len(_NATIVE.findall(body))
            if a < _MIN_ASCII or n == 0:
                continue
            share = n / float(a + n)
            if share >= _MAX_NATIVE_SHARE:
                continue
            bi, sample = _first_sample(blocks)
            emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                 "第%d块「%s」：全篇 ASCII 数字 %d 个、本语数字串 %d 个，"
                 "同篇两套数字体例混用；关键编号、文号、日期统一写 ASCII 数字"
                 % (bi or 1, sample, a, n))


