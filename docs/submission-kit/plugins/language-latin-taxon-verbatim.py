# -*- coding: utf-8 -*-
"""P140：母版里的拉丁学名必须逐字保留（不得意译、不得改大小写）

REG323（NHC 2026 年第 7 号「三新食品」公告）的人工逐语审核发现：三株菌的
拉丁学名（`Bifidobacterium animalis subsp. lactis`、`Escherichia coli`、
`Kluyveromyces lactis`）在个别语向被整体替换成本语俗名，或在句中把属名首
字母小写。机检侧原先只有 P30（非拉丁语向夹用英文原词，反向看「拉丁词太
多」）与 latin-taxon 词表（只管「常见的属名出现即放行」），没有任何判据
从**母版出发**核「母版写了的学名，译语是否一个字母不差地还在」。

判据口径（不依赖词表、不依赖篇目）：
  · 从母版 body 提取 `属名 种加词`（属名首字母大写、≥3 字母，种加词全小写、
    ≥3 字母；跨 U+3000 全角空格也算）以及其后的 `subsp. 亚种加词`；
  · 每个学名串在每个语向正文里必须**大小写逐字**出现；
  · 若只以小写形出现，判「属名被小写」；完全找不到，判「学名缺失（疑被
    意译或用本语俗名替代）」。
拉丁学名是生物分类的国际唯一标识，读者据此去查菌种保藏号与法定名单，
意译后即不可检索——这是 error 级。
"""
from __future__ import annotations

import re

RULE = "P140"
RULES = [RULE]
PHASE = 55
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG323 逐语人工审核实证：拉丁学名是法定标识（菌种名单、GB 标准、"
          "C.I. 号都靠它检索），译者一旦把它换成「动物双歧杆菌」式的本语俗名，"
          "任何词表型判据都不会报（P30 只在非拉丁语向判「夹用英文」，反向不判；"
          "P52 判「该译没译」的词表里也没有属名）。从母版提取学名再回核译语，"
          "是不依赖词表枚举的补法。"
          "v2（stock take 2026-12-21，R2/R4 回流）：母版内嵌英文标题"
          "«Risk Ownership, Item by Item…»、«Asset and Data Rights»、"
          "«Exit and Handover…» 被三元正则误当属名+种加词，th 正常意译标题"
          "反被判「学名缺失」。种加词位为英语虚词（and/by/of/the 等）的匹配"
          "不再视为学名——拉丁种加词不可能是英语功能词。"
          "v3（同批 REG163 回流）：47 语把 Anastrepha obliqua/serpentina/"
          "striata 写成属名缩写 A. obliqua（首提 Anastrepha fraterculus 用全形，"
          "后续按动物学规范缩写），全文无一处换成本语俗名。判据允许属名首字母"
          "缩写，但要求同一体里已拼出属名全形；subsp. 形不放宽。",
}

# 属名 种加词（允许中间是半角空格、全角空格 U+3000 或换行）
_BINOMEN = re.compile(r"(?<![A-Za-z])([A-Z][a-z]{2,})[ \u3000]+([a-z]{2,})(?![a-z])")
# 其后的 subsp. + 亚种加词
_SUBSP = re.compile(r"^[ \u3000]+subsp\.[ \u3000]+([a-z]{2,})(?![a-z])")
# 属名后接的常见非学名大写词（机构名/缩写词），避免把 `China National` 当学名
_STOP = {"National", "China", "The", "Annex", "Table", "No", "GB", "C", "I",
         "Ministry", "Administration", "Commission", "State", "Council",
         "Food", "Safety", "Law", "Regulation", "Standard", "Part", "Section"}
# 种加词位上的英语功能词：`Item by` / `Asset and` / `Exit and` 这类母版内嵌
# 英文标题被误当二元法（stock take 2026-12-21 R2/R4 实证）——拉丁种加词
# 不可能是 and/of/by/the 等英语虚词，命中即不视为学名。
_STOP_SPECIES = {
    "and", "by", "of", "the", "in", "to", "for", "with", "on", "at",
    "from", "or", "a", "an", "as", "is", "are", "be", "that", "this",
    "it", "its", "not", "no", "per", "via", "vs", "into", "over", "under",
    "between", "through", "after", "before", "about", "all", "your", "our",
}


def _spans(body):
    """母版 body → 学名串集合（含 subsp. 时取最长形）。"""
    out = set()
    for m in _BINOMEN.finditer(body or ""):
        genus, species = m.group(1), m.group(2)
        if genus in _STOP or genus.isupper():
            continue
        if species in _STOP_SPECIES:
            continue
        span = "%s %s" % (genus, species)
        sub = _SUBSP.match(body[m.end():])
        if sub:
            span = "%s subsp. %s" % (span, sub.group(1))
        out.add(span)
    return out


def _covered(span, flat):
    """学名在译语正文是否可检索到：全名逐字，或属名首字母缩写（A. obliqua）
    且正文他处已拼出属名全形（Anastrepha fraterculus）——动物学首次全名、
    后续缩写属名是规范写法（stock take 2026-12-21 REG163 47 语实证）。"""
    if span in flat:
        return True
    parts = span.split(" ")
    if len(parts) == 2:
        genus, species = parts
        if ("%s. %s" % (genus[0], species)) in flat and (genus + " ") in flat:
            return True
    return False


def run(view, emit):
    for art in view.articles:
        ml = art.master_lang
        master = art.body(ml) or ""
        if not master:
            continue
        spans = _spans(master)
        if not spans:
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            body = art.body(lg) or ""
            if not body:
                continue
            flat = body.replace("\u3000", " ")
            low = flat.lower()
            miss, lower = [], []
            for span in sorted(spans):
                if _covered(span, flat):
                    continue
                if span.lower() in low:
                    lower.append(span)
                else:
                    miss.append(span)
            if lower:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "拉丁学名属名被小写：%s（学名须大小写逐字保留）"
                     % " / ".join(lower[:3]))
            if miss:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "拉丁学名缺失（疑被意译或用本语俗名替代）：%s"
                     % " / ".join(miss[:3]))


