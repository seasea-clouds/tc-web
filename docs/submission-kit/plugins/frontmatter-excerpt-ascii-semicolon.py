# -*- coding: utf-8 -*-
"""P161：印地/孟加拉/尼泊尔/亚美尼亚语摘要层不得用 ASCII 分号

P149 已封住 hi/bn/ne/hy 的**正文** ASCII 分号（射程 `zones=["body"]`），
但摘要层（frontmatter `excerpt`）不在射程内：E-04（《水产输华注册两条线，
冷库不随加工厂一起算》，2026-12-11）逐语人工审核实测 hi 摘要把母版的分句
照抄成 ASCII `;`，`check` 全绿——P149 只看 body，S09/摘要形态判据只看
单句与长度，ASCII 分号在摘要里没有任何判据覆盖。

口径（与 P149 完全同构，只换层）：
  * 射程：hi / bn / ne / hy 的 frontmatter `excerpt`；
  * 掩码：链接、图片、`&…;` 实体、`12:30` 一类不判；
  * 命中：`;` 后接空白或行尾，且前一字符不是数字（编号分隔不判）；
  * warning 档：摘要为单句载体，个别存量以 `;` 连接两个短句未必是错，
    先提示人工复核，待存量清账再评估升 error。

与 P149 的关系：P149 判 body（error），本条判 excerpt（warning），
两层各一条，词形表复用同一「本语分句符」口径，不重复报同一处。
"""
import re

RULE = "P161"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": ["hi", "bn", "ne", "hy"], "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "E-04（2026-12-11）47 语终审回流：hi 摘要把母版分句照抄成 ASCII `;`，"
          "check 全绿。P149 只射 body，摘要层无判据；hi/bn/ne 的分句符是 `।`、"
          "hy 是 `՝`，ASCII `;` 在这四种文字里没有正字法地位。本条按语向白名单"
          "判 excerpt 层（排除链接、实体、数字编号间隔），warning 档先提示。",
}

_LANGS = ("hi", "bn", "ne", "hy")
_SEMI = re.compile(r"(?<=[^\d\s;])[;](?=\s|$)")


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"&[a-zA-Z]+;|&#\d+;", lambda m: " " * len(m.group(0)), text)
    return text


def scan(excerpt):
    """纯函数：返回命中数；供自检臂直测。"""
    return len(_SEMI.findall(_mask(excerpt or "")))


def run(view, emit):
    for art in view.articles:
        for lg in _LANGS:
            if lg not in art.langs:
                continue
            excerpt = str((art.fm(lg) or {}).get("excerpt") or "")
            n = scan(excerpt)
            if n:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "摘要出现 ASCII 分号 `;` %d 处（本语分句不用 `;`："
                     "hi/bn/ne 用 `।`，hy 用 `՝`）；摘要是一句话，"
                     "分句请改写为本语分句符或用逗号连接" % n)
