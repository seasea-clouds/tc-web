# -*- coding: utf-8 -*-
"""P137：法规标题方向一致性——「进境/出境」类母版标题的反向形拦截

REG338（中国进境水果检验检疫监督管理办法）de 标题曾译成
`Importfrüchte aus China`（从中国进口的水果），方向完全相反；机检
R20（标点）/R27（中国锚点）/M09（题录一致）三道全绿——标题含 China、
标点逐类一致、en 题录也一致，结构性不覆盖，靠逐语直读才发现。方向反是
法规题录最严重的语义错（读者会以为法规管相反方向的贸易）。

## 判据口径（探针定档，tmp/p134_probe3b.py 全库 289 篇 0 误伤）

触发条件（射程收窄，只对 regulation 类）：
  1. zh 母版标题含「进出口/进出境」→ 双向法规，不判；
  2. 含「进境/进口」→ inbound；含「出境/出口」→ outbound；
  3. 其余标题（无方向词）→ 不判。

判定：各语 title 命中 `P137|inbound-wrong|<lang>` /
`P137|outbound-wrong|<lang>` 登记的**反向形正则**即报 warning。反向形
必须是「方向介词 + 中国词形」的组合（如 de `aus China`、en `from
China`），不能是裸介词——「进口秘鲁香蕉」的 en 正形就是 Imported from
Peru（来源侧介词合法），「Medidas de China」（中国的措施）是属格，
裸介词词表会大面积误伤（探针 3 实测 42 处全为此类）。

词表首批 17+18 语向，来源 REG338/344 全语 title 实测 + 全库 title
语料验证（现存 0 命中 = 零误伤；es/pt/ca/fr/hi/id 六语属格/连词误伤
砍出首批，回流时再按完整方向短语补）。未登记语向不报——增量回流的
正常形态。确认命中的 title 须逐语直读；若为词表误伤，反馈维护者修
`judge-forms` 词行，不在稿件侧绕过。

warning 档（存量不追溯原则）：REG338/344 现存 title 已全部方向正确
（de 错形已修复），本条为纯预防性拦截。
"""
from __future__ import annotations

import re

from plugins import _lexicon

RULE = "P137"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["regulation"]
NEEDS = ["meta", "parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "REG338 de 标题 Importfrüchte aus China 方向反（母版是进境水果），"
          "机检三道全绿靠逐语直读才抓出。本条按母版方向词（进境/出境）"
          "对各语标题查登记的反向形正则（方向介词+中国词形组合，裸介词"
          "会误伤属格与来源国介词短语）；全库 289 篇探针 0 误伤，"
          "es/pt/ca/fr/hi/id 属格误伤语向砍出首批。warning 档纯预防。",
}

_ZH_BIDIR = ("进出口", "进出境")
_ZH_IN = ("进境", "进口")
_ZH_OUT = ("出境", "出口")


def direction_of(zh_title):
    """母版标题方向：inbound / outbound / None（双向或无方向词）。"""
    if any(w in zh_title for w in _ZH_BIDIR):
        return None
    if any(w in zh_title for w in _ZH_IN):
        return "inbound"
    if any(w in zh_title for w in _ZH_OUT):
        return "outbound"
    return None


def _compile_map(values_by_lang):
    """{lang: [正则串]} → {lang: [compiled]}；坏正则跳过（落库前已校验）。"""
    out = {}
    for lg, values in (values_by_lang or {}).items():
        rxs = []
        for v in values or []:
            try:
                rxs.append(re.compile(v, re.IGNORECASE | re.UNICODE))
            except re.error:
                continue
        if rxs:
            out[lg] = rxs
    return out


def evaluate(zh_title, titles, table):
    """纯函数：[(lang, 命中正则串)]；供自检臂直测。"""
    out = []
    direction = direction_of(zh_title)
    if not direction:
        return out
    for lg in sorted(titles):
        if lg == "zh":
            continue
        for rx in table.get(lg) or []:
            if rx.search(titles[lg]):
                out.append((lg, rx.pattern))
                break
    return out


def run(view, emit):
    J = _lexicon.bind_judge(view, RULE)
    inbound = _compile_map(J.judge("inbound-wrong"))
    outbound = _compile_map(J.judge("outbound-wrong"))
    for art in view.articles:
        if not art.is_reg:
            continue
        if art.meta_state not in ("ok", "empty"):
            continue
        titles = {}
        for lg in sorted(art.parsed):
            titles[lg] = str((art.fm(lg) or {}).get("title") or "")
        zh_title = titles.get("zh", "")
        direction = direction_of(zh_title)
        table = inbound if direction == "inbound" else \
            outbound if direction == "outbound" else {}
        if not table:
            continue
        label = ("进境/进口" if direction == "inbound" else "出境/出口")
        for lg, pat in evaluate(zh_title, titles, table):
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "标题方向疑反：母版「%s」为%s向，%s 标题命中反向形 %r"
                 "（须表达指向中国而非来自中国，REG338 de 实错先例）；"
                 "逐语直读确认，词表误伤请反馈维护者修 judge-forms 词行"
                 % (zh_title, label, lg, pat))


