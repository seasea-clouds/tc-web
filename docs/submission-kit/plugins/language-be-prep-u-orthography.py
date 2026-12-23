# -*- coding: utf-8 -*-
"""P174：白俄罗斯语前置词 у/ў 搭配正字法（`у` 后接 ў-词首 → 应写 `ва`）

白俄正字法：前置词 у 在以元音（含 ў）与 л/м/р 起头的词前变体 ва。
`у ўзроўні`（D-23 实测）违反搭配，应写 `ва ўзроўні` 或改句式
（如 «Да ўзроўню II адносяцца…»）。该错形机检此前永远不可见，
只能靠逐语人工直读。小表先收 `у + ў` 一对（词首 ў 与前置词 у
同属闭类搭配，无合法例外）；у 前接其他元音/响音词首的扩展
（у вельмі / у лесе 等）依赖词首判定与屈折边界，待存量清零后
再按同表机制扩行，避免首版即大面积回红。
"""
import re

RULE = "P174"
RULES = [RULE]
PHASE = 70
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": ["be"], "zones": ["body", "frontmatter"]}

RATIONALE = {
    RULE: "D-23 回流（2026-12-12）：be «У ўзроўні II знаходзяцца…» 前置词 у"
          " 后接 ў-词首违反正字法（应 ва ўзроўні），此前只能人工直读发现。"
          "首版只收 у + ў 一对闭类搭配（零合法例外），存量 16 处 10 篇"
          "按不追溯铁律判 warning 聚合交人工；у 前接其他元音/响音的扩展"
          "待存量清零后按同表扩行。判定为词形级：у 必须是独立词（左侧非"
          "字母），后续词首为 ў/Ў。",
}

# у（独立词，左侧非西里尔/拉丁字母）后接 ў-词首
_PREP_U_BEFORE_U = re.compile(
    "(?<![A-Za-z\\u00C0-\\u024F\\u0400-\\u052F])[\\u0423\\u0443]"
    "(\\s+[\\u040e\\u045e])")


def run(view, emit):
    for art in view.articles:
        for lg in ("be",):
            if lg not in art.parsed:
                continue
            fm, body = art.parsed[lg]
            zones = [("正文", body or "")]
            if isinstance(fm, dict):
                zones.insert(0, ("frontmatter", str(fm.get("title") or "") + " "
                                 + str(fm.get("excerpt") or "")))
            for zname, text in zones:
                hits = _PREP_U_BEFORE_U.findall(text)
                if hits:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "%s %d 处前置词 у 后接 ў-词首（如「%s」）：白俄正字法"
                         "应写「ва」或改句式"
                         % (zname, len(hits), hits[0].strip().replace("\n", " ")))
