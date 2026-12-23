# -*- coding: utf-8 -*-
"""P120：母版写「（试行）」时，译文不得把它译成「草案/草稿」类词。

REG353（NMPA 2026 年第 111 号公告）人工审核实证：七语把《处方药与非处方药
分类管理办法（**试行**）》的「试行」译成「草案/草稿」——de `(Entwurf)`、
fi `(luonnos)`、no `(utkast)`、pl `(projekt)`、ro `(proiect)`、
hu `(tervezet)`、hr `(prijelazno razdoblje)`（过渡期）。
「试行」= 暂行的、试运行的规范（provisional / trial），不是尚未生效的草案；
译成草案会让海外读者以为该办法还没生效，属准入判断层面的语义错。
机检全绿：P 系没有「母版限定语 → 译语对应词」的对照判据。

判定口径：
  ① 只在母版（zh）正文出现「（试行）」或「(试行)」时启用；
  ② 只认**括号内**的草案类词形（`(Entwurf)`、`(luonnos)`、`(utkast)`、
     `(projekt)`、`(proiect)`、`(tervezet)`、`(draft)`、`(nacrt)`、
     `(návrh)`、`(osnutek)`、`(prijelazno razdoblje)` 等）——
     正文里「项目/projekt」等正常实义不在射程；
  ③ 大小写不敏感，允许括号前后空格；
  ④ zh 自身不判；en 用 provisional 属正译，不入词表。

SEVERITY 取 error：这是「法规是否已生效」的定性错误，读者据此安排备案节奏，
不能只做提示。
"""
import re

from core.textutil import _line_of

RULE = "P120"
RULES = [RULE]
PHASE = 42
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG353 人工审核回流：母版《处方药与非处方药分类管理办法（试行）》的「试行」"
          "被 de/fi/no/pl/ro/hu/hr 七语译成草案/草稿类词（Entwurf/luonnos/utkast/"
          "projekt/proiect/tervezet/prijelazno razdoblje），使已施行的规章读成未生效草案，"
          "直接影响读者对备案义务起算点的判断；机检 P 系无「母版限定语—译语对应词」判据，"
          "全绿出稿。本判据只在母版含「（试行）」时启用，且只认括号内的草案词形。",
}

# 括号内草案/草稿类词形（小写比较）
_DRAFT = (
    "entwurf", "luonnos", "luonnoksen", "utkast", "utkastet", "projekt",
    "proiect", "proiectul", "tervezet", "draft", "nacrt", "návrh", "navrh",
    "osnutek", "osnutka", "prijelazno razdoblje", "draft version",
    "provisional draft", "version provisoire", "borrador", "bozza", "taslak",
)

_PAREN = re.compile(r"\(\s*([^()]{1,40}?)\s*\)")


def _draft_hits(body):
    out = []
    for m in _PAREN.finditer(body):
        inner = m.group(1).strip().casefold()
        if inner in _DRAFT:
            out.append((_line_of(body, m.start()), m.group(0)))
    return out


def run(view, emit):
    for art in view.articles:
        zh = art.body("zh") or ""
        if "（试行）" not in zh and "(试行)" not in zh:
            continue
        for lg in sorted(art.parsed):
            if lg in ("en", "zh"):
                continue
            body = art.body(lg) or ""
            hits = _draft_hits(body)
            if not hits:
                continue
            items = ["L%s %s" % (ln, s) for ln, s in hits]
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "母版「（试行）」被译成草案/草稿类词（应为暂行的现行规范）: "
                 + "；".join(items[:6]))


