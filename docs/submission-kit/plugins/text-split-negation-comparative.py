# -*- coding: utf-8 -*-
"""P136：斯拉夫语系「否定词 ne + 比较级」拆分形（否定与系动词未缩合）

REG365（《保障措施条例》，2026-12-04）逐语终审实证两处同型缺陷：
  · cs 第 30 条 `časový interval … musí být ne kratší než doba trvání`——
    `ne` 与比较级被拆成两个词，正确形是 `nesmí být kratší než`（否定缩合）；
  · hr 第 18/26 条 `Trajanje … ne dulje je od 200 dana`——`ne … je` 把否定词
    与系动词拆开且语序倒置，正确形是 `nije dulje od`。
两者都是「否定词单独成词 + 比较级/系动词分离」的机翻形状：语义上仍能读成
否定，但本语正字法要求否定与系动词缩合，且拆开后语序常连带错位。机检此前
无判据覆盖（数字、术语、结构、标点全部不动），47 语 0 error 全绿。

判据：只在 cs/sk/hr/sr/sl 的正文里匹配「ne + 比较级词干」与「ne + 系动词 +
比较级」两类拆分形，命中即报。定级 warning：该形态在本语法律文本中偶见
非缩合的方言式写法，先以 warning 暴露、逐篇确认，避免误伤已过审存量。
"""
import re

RULE = "P136"
RULES = [RULE]
PHASE = 66
CATEGORY = "text"
APPLIES_TO = ["regulation", "insight"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": ["cs", "sk", "hr", "sr", "sl", "bs"], "zones": ["body"]}

RATIONALE = {
    RULE: "REG365（《保障措施条例》2004 修订，2026-12-04）逐语终审回流："
          "cs 第 30 条 `ne kratší než`、hr 第 18/26 条 `ne dulje je od` 两处"
          "否定词与比较级/系动词拆分，正确形分别为 `nesmí být kratší`、"
          "`nije dulje`。这类缺陷不改数字、不改术语、不改结构、不改标点，"
          "既有 47 语 0 error 全部放过；靠逐语回读才抓到。本条按语向匹配"
          "「ne + 比较级词干」拆分形，覆盖 cs/sk/hr/sr/sl/bs 同型风险。"
          "定级 warning：本语法律文本偶见非缩合写法，先暴露再逐篇定性。",
}

# 「ne + 比较级词干」拆分形（各语比较级词干，只取实测与同族词干）
_PAT = {
    "cs": r"\bne\s+(?:kratš\w*|delš\w*|větš\w*|menš\w*|vyšš\w*|nižš\w*)",
    "sk": r"\bne\s+(?:kratš\w*|dlhš\w*|väčš\w*|menš\w*|vyšš\w*|nižš\w*)",
    "hr": r"\bne\s+(?:dulj\w*|krać\w*|krat\w*|već\w*|manj\w*|viš\w*)",
    "bs": r"\bne\s+(?:duž\w*|krać\w*|već\w*|manj\w*)",
    "sr": r"\b(?:ne\s+(?:duž\w*|krać\w*|već\w*|manj\w*)|не\s+(?:дуж\w*|краћ\w*|већ\w*|мањ\w*))",
    "sl": r"\bne\s+(?:krajš\w*|daljš\w*|več\w*)",
}
_RX = {k: re.compile(v, re.I) for k, v in _PAT.items()}

# 「ne + 系动词 + 比较级」语序倒置形（hr/sr 实测 ne dulje je）
_RX_ORDER = re.compile(r"\bne\s+(?:dulj\w*|duž\w*|krać\w*|krat\w*)\s+(?:je|su|би\w*|је|су)\b", re.I)

_ZX = {
    "cs": "nesmí být kratší než", "sk": "nesmie byť kratší ako",
    "hr": "nije dulje od", "bs": "nije duže od",
    "sr": "није дуже од", "sl": "ni krajše od",
}

_LABEL = {"cs": "捷克语", "sk": "斯洛伐克语", "hr": "克罗地亚语",
          "bs": "波斯尼亚语", "sr": "塞尔维亚语", "sl": "斯洛文尼亚语"}


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


def run(view, emit):
    for art in view.articles:
        for lg in sorted(set(art.langs)):
            rx = _RX.get(lg)
            if rx is None:
                continue
            hits = 0
            for i, blk in enumerate(_blocks(art.body(lg)), 1):
                for m in rx.finditer(blk):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第 %d 块%s否定词与比较级拆分：`%s`，本语应为缩合形"
                         "（如 `%s`）" % (i, _LABEL.get(lg, lg),
                                         m.group(0).strip(), _ZX.get(lg, "")))
                    hits += 1
                    if hits >= 3:
                        break
                if hits >= 3:
                    break


