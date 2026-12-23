# -*- coding: utf-8 -*-
"""P108：公告编号句以「在…公告中」方位格起句（斯拉夫/匈牙利/加泰罗尼亚语）

REG334（NMPA 2026 年第 105 号公告）46 语通读实证：公告正文第一段写「以
第 105 号公告的形式，中国将七项方法纳入规范」，中文 `第105号公告…现予
公布` 是**凭以发布的工具**，落到屈折语应取工具格/依据格：

  bg  `Със съобщение № 105 от 2026 г. Китай включва …`（不是 `В съобщението`）
  uk  `Повідомленням № 105 …`（不是 `У повідомленні`）
  sr  `Обавештењем бр. 105 …`（不是 `У обавештењу`，真错例）
  hr  `Obaviješću br. 105 …`（不是 `U Obavijesti`）
  hu  `A … közleménnyel Kína … vesz be`（不是 `A … közleményben`）
  ca  `Amb l'anunci núm. 105 …`（不是 `Amb l'Acord de`）

方位格 + 施动主语是汉语「在…中」的直搬：句子读成「在这份公告里面，中国
纳入…」，与「凭此公告发布」不是一回事，且同篇落款已用正确的机关名，读起来
自相矛盾。P60 管「公告/通知」词选择、R20 管标题标点，都不看格的误用。

射程只取**块首**（`^`）且必须紧跟公告类名词，不做句中匹配——句中「在该
公告中规定」是合法表达。
"""
from __future__ import annotations

import re

RULE = "P108"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["bg", "uk", "sr", "hr", "sl", "sk", "cs", "pl", "ru",
                      "be", "hu", "ca"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "REG334 通读实证：bg `В съобщението № 105 … Китай включва`、"
          "uk `У повідомленні …`、sr `У Обавештењу …`、hr `U Obavijesti …`、"
          "hu `A … közleményben Kína … vesz be`、ca `Amb l'Acord de l'NMPA` "
          "六语同型——汉语「在公告中」直搬成方位格，而公告编号实际是「凭以"
          "发布」的工具。同篇落款机关名正确，首段却把它写成「在该公告里」，"
          "逻辑自相矛盾。只判块首：句中「该公告规定」合法。",
}

# 语向 → (方位格起句正则, 建议形态说明)
_OPENERS = {
    "bg": (r"^\s*В\s+съобщени", "改工具格：`Със съобщение № … от … г. Китай …`"),
    "uk": (r"^\s*У\s+повідомленн", "改工具格：`Повідомленням № … Китай …`"),
    "ru": (r"^\s*В\s+сообщени", "改工具格：`Сообщением № … Китай …`"),
    "be": (r"^\s*У\s+паведамленн", "改工具格：`Паведамленнем № … Кітай …`"),
    "sr": (r"^\s*У\s+[Оо]бавештењ", "改工具格：`Обавештењем бр. … Кина …`"),
    "hr": (r"^\s*U\s+[Oo]bavijest", "改工具格：`Obaviješću br. … Kina …`"),
    # REG340 回流：旧模式含 `odločb`（odločba＝决定/裁决），把「处罚决定」
    # `V odločbi o kaznovanju` 误报为「在公告中」方位格（母版第121条是
    # 「对假药、劣药的处罚决定」，不是公告）。公告词只留 obvestilo 词族。
    "sl": (r"^\s*[VZ]\s+[Oo]bvestil", "改工具格：`Z Obvestilom …`"),
    "sk": (r"^\s*V\s+oznámen", "改工具格：`Oznámením …`"),
    "cs": (r"^\s*V\s+oznámen", "改工具格：`Oznámením …`"),
    "pl": (r"^\s*W\s+obwieszczen", "改工具格：`Obwieszczeniem …`"),
    "hu": (r"^\s*A\s+.{0,60}?közleményben", "改工具格：`A … közleménnyel …`"),
    "ca": (r"^\s*Amb\s+l'?Acord", "改介词结构：`Amb l'anunci núm. … de l'NMPA`"),
}

_RX = {lg: re.compile(pat, re.IGNORECASE) for lg, (pat, _h) in _OPENERS.items()}


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            rx = _RX.get(lg)
            if rx is None:
                continue
            sev = SEVERITY if art.is_reg else "warning"
            for bi, block in enumerate(art.blocks(lg)):
                if rx.search(block or ""):
                    emit(RULE, sev, "%s/%s" % (lg, art.slug),
                         "第%d块以「在…公告中」方位格起句，公告编号是发布依据，"
                         "%s" % (bi + 1, _OPENERS[lg][1]))


