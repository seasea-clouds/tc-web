# -*- coding: utf-8 -*-
"""F17（v2）：摘要未覆盖母版摘要中的数字——事实锚升 warning，其余维持 info

v1（G-07 回流）只给 info：「摘要删数字属人工取舍」。REG439（GB 29921-2021
预包装食品致病菌限量）实证该口径不足：母版摘要 107 字符、译语硬上限 185 字符，
44/47 语在压缩时统一砍掉「等 17 项食品安全国家标准」这一并列项与「2013 版」
版本锚——摘要因此看不出这批文件有多少项、替代了哪一版，而 info 级 findings
不进闸门口径，等于没有防线。

v2 把母版摘要里的数字分两类：
  * 事实锚（warning）：后接中文量词的基数（项/个/条/款/档/类/倍）、
    期限（1-3 位数字 + 年/个月/天/周/小时）、4 位年份（19xx/20xx）——
    这些是读者必须看到的核心事实，摘要缺了就是实质缺口；
  * 其余数字（info）：标准号尾段、条号、页码、比值等，删减属压缩取舍。
射程仍是「本语正文已有该数字、摘要没有」：纯压缩导致的删减才报，
正文也没有说明是整段漏译（由其他判据负责）。

日期成分（N月/N日）刻意不进锚：译语用本语月名时 `9月`/`22日` 天然没有对应
阿拉伯数字，收进锚会造成全语假红（REG439 实测 47 语全数命中）。
"""
import re

RULE = "F17"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "G-07（2026-12-13）47 语人工通读：译语摘要压缩时把母版摘要的 12/18 个月"
          "期限整段舍去，机检（numbers-excerpt-facts）只查「摘要数字须在正文出现」，"
          "反方向无人提示。REG439（2026-12-15）再次实证：44/47 语压掉「等 17 项"
          "食品安全国家标准」与「2013 版」，info 档不构成闸门。故 v2 把「量词基数 /"
          "期限 / 4 位年份」定为事实锚升 warning——摘要缺核心事实必须被看见；"
          "标准号尾段、条号、日期成分等次要数字仍 info。",
}

_DIGITS = re.compile(r"\d+")
# 事实锚：中文量词基数（项/个/条/款/档/类/倍）
_COUNT = re.compile(r"(?<!\d)(\d+)\s*(?:项|个|条|款|档|类|倍)")
# 事实锚：期限（1-3 位数字 + 年/个月/天/周/小时；4 位年份交给 _YEAR）
_PERIOD = re.compile(r"(?<!\d)(\d{1,3})\s*(?:年|个月|天|周|小时)")
# 事实锚：4 位年份
_YEAR = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")


def fact_anchors(zh_excerpt):
    """供自检臂直测：返回母版摘要里的事实锚数字集合。"""
    text = zh_excerpt or ""
    out = set()
    for rx in (_COUNT, _PERIOD, _YEAR):
        out.update(rx.findall(text))
    return out


def run(view, emit):
    for art in view.articles:
        langs = list(getattr(art, "langs", []) or [])
        if "zh" not in langs:
            continue
        zh_excerpt = str(art.fm("zh").get("excerpt") or "")
        zh_digits = set(_DIGITS.findall(zh_excerpt))
        if not zh_digits:
            continue
        anchors = fact_anchors(zh_excerpt)
        for lg in langs:
            if lg == "zh":
                continue
            excerpt = str(art.fm(lg).get("excerpt") or "")
            try:
                body = art.body(lg) or ""
            except Exception:
                body = ""
            body_digits = set(_DIGITS.findall(body))
            excerpt_digits = set(_DIGITS.findall(excerpt))
            missing = sorted(d for d in zh_digits
                             if d in body_digits and d not in excerpt_digits)
            if not missing:
                continue
            hard = [d for d in missing if d in anchors]
            soft = [d for d in missing if d not in anchors]
            if hard:
                emit(RULE, "warning", "%s/%s" % (lg, art.slug),
                     "摘要漏掉母版摘要中的事实锚 %s（项数/期限/年份；本语正文已有，"
                     "摘要缺失会让读者看不到核心事实）——请压缩修饰语把事实补回，"
                     "勿以删事实换长度" % "、".join(hard))
            if soft:
                emit(RULE, "info", "%s/%s" % (lg, art.slug),
                     "摘要未覆盖母版摘要中的次要数字 %s（本语正文已含；"
                     "标准号/条号/日期成分等属压缩取舍，info 仅供台账比对）"
                     % "、".join(soft))