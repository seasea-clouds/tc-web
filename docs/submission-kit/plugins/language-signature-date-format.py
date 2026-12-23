# -*- coding: utf-8 -*-
"""P109：落款日期格式（hu / sr / bg / hy）

REG334（NMPA 2026 年第 105 号公告）46 语通读实证三例：

  hu  `2026 október 30`      → `2026. október 30.`（匈牙利语年份后加点、日序后也加点）
  sr  `30 октобар 2026`      → `30. октобра 2026.`（日序加点 + 月份属格 + 句末点）
  bg  `30 октомври 2026`     → `30 октомври 2026 г.`（保加利亚语年份后带 `г.`）
  hy  `28 հունիսի 2023 թվական` → `2023 թվականի հունիսի 28`（REG428 回流：
      亚美尼亚语年份属格在前、月份属格居中、日序在后）

三者都是「落款独立成块」的形状，P96 只管韩语 년/월/일 空格，R20 管标题
标点，W02 管长度，都看不见日期本身的书写规范；而落款是读者判断公告生效
时点的唯一依据，格式错在本地读者眼里等于「文件不正规」。

判据只看**整块即一行**的短日期块（≤40 字符、含 3 个日期成分），不判正文
句中日期——句中写法受句式影响，机器判不稳。
"""
from __future__ import annotations

import re

RULE = "P109"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["hu", "sr", "bg", "hy"], "zones": ["body"]}

RATIONALE = {
    RULE: "REG334 通读实证：hu `2026 október 30`、sr `30 октобар 2026`、"
          "bg `30 октомври 2026` 三语落款日期都不合本语公文体例（缺年份点、"
          "缺日序点、缺 `г.`），而落款是生效时点的唯一依据。只判整块即一行"
          "的短日期块，避免误伤正文句中日期。"
          "v2（REG428 回流 2026-12-13）：hy 第 12 块「28 հունիսի 2023 թվական」"
          "日序在前、年份属格在后，亚美尼亚语公文体例应为「2023 թվականի "
          "հունիսի 28」；旧表未收 hy，写成后者反而无人守。补 hy 正/误形。",
}

_HU_BAD = re.compile(r"^\s*\d{4}\s+[^\W\d_]+\s+\d{1,2}\.?\s*$", re.UNICODE)
_HU_OK = re.compile(r"^\s*\d{4}\.\s+[^\W\d_]+\s+\d{1,2}\.\s*$", re.UNICODE)

_SR_BAD = re.compile(r"^\s*\d{1,2}\s+[^\W\d_]+\s+\d{4}\.?\s*$", re.UNICODE)
_SR_OK = re.compile(r"^\s*\d{1,2}\.\s+[^\W\d_]+\s+\d{4}\.\s*$", re.UNICODE)

_BG_BAD = re.compile(r"^\s*\d{1,2}\s+[^\W\d_]+\s+\d{4}\s*$", re.UNICODE)

# v2（REG428 回流 2026-12-13）：hy 落款年份属格在前（2023 թվականի հունիսի 28）；
# 日序在前的「28 հունիսի 2023 թվական」不合体例。
_HY_BAD = re.compile(r"^\s*\d{1,2}\s+[^\W\d_]+\s+\d{4}(?:\s+թվական)?\s*$", re.UNICODE)
_HY_OK = re.compile(r"^\s*\d{4}\s+(?:թվականի|թ\.)\s+[^\W\d_]+\s+\d{1,2}\s*$", re.UNICODE)

_HINT = {
    "hu": "匈牙利语落款写作 `YYYY. hónap D.`（年份与日序后都要加点）",
    "sr": "塞尔维亚语落款写作 `D. mesec(u genitivu) YYYY.`（日序加点、月份用属格、句末加点）",
    "bg": "保加利亚语落款写作 `D mesec YYYY г.`（年份后带 `г.`）",
    "hy": "亚美尼亚语落款写作 `YYYY թվականի ամսի DD`（年份属格在前、日序在后，日序后不加点）",
}


def _hit(lg, block):
    s = (block or "").strip()
    if not s or len(s) > 40 or "\n" in s:
        return False
    if lg == "hu":
        return bool(_HU_BAD.match(s)) and not _HU_OK.match(s)
    if lg == "sr":
        return bool(_SR_BAD.match(s)) and not _SR_OK.match(s)
    if lg == "bg":
        return bool(_BG_BAD.match(s))
    if lg == "hy":
        return bool(_HY_BAD.match(s)) and not _HY_OK.match(s)
    return False


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg not in _HINT:
                continue
            for bi, block in enumerate(art.blocks(lg)):
                if _hit(lg, block):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块落款日期「%s」不合本语体例：%s"
                         % (bi + 1, (block or "").strip(), _HINT[lg]))


