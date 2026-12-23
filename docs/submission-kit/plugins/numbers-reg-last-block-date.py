# -*- coding: utf-8 -*-
"""P115：法规落款日期块写成 ASCII 分隔纯数字日期（error）

REG341（NMPA 2026 年第 112 号公告）46 语人工逐语审核实证：塞尔维亚语落款
写成「Датум: 20. новембра 2026.」——行首日期标签前缀是规避 sr 行首数字被
Markdown 解析成有序列表的既定变通（REG334 同型先例「Датум: 30. октобра
2026.」已过审），标签前缀与本语月份名都不是缺陷。真正盲区是落款被写成
`2026.11.20` / `20.11.2026` / `2026-11-20` 一类 ASCII 分隔纯数字日期，
P36 会把点剥成 8 位数，数字锚随之丢失。本条只拦法规正文最后一块（落款日期块）
内的这种纯数字日期；本语月份名完整日期形（20 November 2026 / 30. октобра
2026. / 2026년 11월 20일）与日期标签前缀写法均放行。
"""
import re

from plugins import _lexicon as _lx

RULE = "P118"
RULES = [RULE]
PHASE = 60
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG341 本轮 46 语人工逐语审核实证：sr 落款「Датум: 20. новембра "
           "2026.」带日期标签前缀——该写法是规避 sr 行首数字被 Markdown 判成"
           "有序列表（R22/P21/P22/P23 连锁误报）的既定变通，REG334 同型先例"
           "「Датум: 30. октобра 2026.」已过审，标签前缀与月份名不算缺陷，"
           "本条放行。真正盲区是落款写成 `2026.11.20` / `20.11.2026` / "
           "`2026-11-20` 这类 ASCII 分隔纯数字日期：P36 剥点合并成 8 位数后"
           "数字锚丢失，既有 P 系全部放过。本条只看法规正文最后一块（落款日期"
           "块），且要求该块除标签/日期外无从句正文，避免把官方法条末块的施行"
           "日条款误伤；同类结构缺陷已有 S07（CRLF 致整块合并）先例，说明格式"
           "层漏检可由专门判据补齐。zh 母版用「2026年11月20日」，不受影响，"
           "跳过 zh。"
           "v2.1 扩条（FEEDBACK 2026-12 回流）：落款月名须与 frontmatter "
           "published_at 月份一致，不符判 error。月名词形在 judge-forms "
           "`P118|month|<lang>`（probe9 全库落款收割定表，11 语 51 形，"
           "覆盖率随语料增长）；三重防误报＝单行末块＋落款形状门（施行日期"
           "条款天然不中）＋pub 日号/年号在场（th +543 容差）。全库模拟 "
           "0 误报。",
}

_DATE_RE = re.compile(
    r"(?<![\d.])(?:\d{4}[./-]\d{1,2}[./-]\d{1,2}"
    r"|\d{1,2}[./-]\d{1,2}[./-]\d{4})(?![\d.])")

# 日期标签前缀（放行项，不判缺陷）
_LABEL_PREFIX = re.compile(
    r"^\s*(?:датум|datum|date|fecha|data|dato|ημερομηνία|kelt|dne|den|"
    r"annettu|日付|日期|날짜|fecha de)\s*[:：]\s*", re.I)

_PUNCT = re.compile(r"[\s\*_`#>\-\[\]()（）【】.,;:：/\\]")

# v2.1（FEEDBACK 2026-12 回流）：落款月名须与 frontmatter published_at 月份
# 一致。月名词形在 judge-forms `P118|month|<lang>`（target=月号），来自全库
# 落款收割（tmp/batch3/probe9 → month_curated.json，11 语 51 形），覆盖率随
# 语料增长；无月表的语向自动跳过本检查。三重防误报：单行末块 + 落款形状门
# （月名日期跨度剥离后残余字母词 ≤1，施行日期条款天然不中）+ pub 日号与
# 年号在场（th 用佛历 +543 容差）。
_ZW_RE = re.compile(r"[\u200C\u200D]")
_MONTH_SPAN_RE = re.compile(
    r"(?<!\d)\d{1,2}[.、,\s]*[^\W\d_]{2,}[.、,\s]*\d{4}(?!\d)"
    r"|\d{4}[.、,\s]*[^\W\d_]{2,}[.、,\s]*\d{1,2}(?!\d)"
    r"|\d{4}[.、,\s]*[^\W\d_]{2,}[.、,\s]*\d{1,2}[.、,\s]*[^\W\d_]{2,}")


def _sig_month_shape(block):
    """落款形状门：剥月名日期跨度与纯数字日期后残余字母词 ≤1。"""
    t = _MONTH_SPAN_RE.sub("", block)
    t = _DATE_RE.sub("", t)
    words = [w for w in _PUNCT.split(t) if w and any(c.isalpha() for c in w)]
    return len(words) <= 1


def _is_signature_block(block):
    """落款日期块：单行；剥标签/日期/标点后至多留一个标签词，从句正文不算。"""
    s = block.strip()
    if len(s.splitlines()) != 1:
        return False
    s = _LABEL_PREFIX.sub("", s)
    s = _DATE_RE.sub("", s)
    words = [w for w in _PUNCT.split(s) if w and any(c.isalpha() for c in w)]
    return len(words) <= 1


def run(view, emit):
    month_table = {}
    for r in _lx.judge_rows(view, RULE):
        if r["role"] == "month" and r["target"].isdigit():
            month_table.setdefault(r["lang"], {})[r["value"]] = \
                int(r["target"])
    for art in view.articles:
        if not art.is_reg:
            continue
        # published_at 取母版 frontmatter（art.meta 是 submission.json，没有它）
        pub = str(art.fm(art.master_lang or "zh").get("published_at") or "")
        pm = re.match(r"(\d{4})-(\d{2})-(\d{2})$", pub)
        y = mo = d = None
        if pm:
            y, mo, d = int(pm.group(1)), int(pm.group(2)), int(pm.group(3))
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            blocks = art.blocks(lg)
            if not blocks:
                continue
            last = blocks[-1]
            # ① 纯数字落款（原判据）
            m = _DATE_RE.search(last)
            if m and _is_signature_block(last):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "落款日期块写成 ASCII 分隔纯数字日期 %s（应写本语月份名完整"
                     "日期形，如 20 November 2026；点/斜杠/连字符纯数字日期会被 "
                     "P36 剥成 8 位数，数字锚丢失）" % m.group(0))
            # ② 月名一致性（v2.1）
            if y is None or lg not in month_table:
                continue
            last_s = last.strip()
            if not last_s or "\n" in last_s:
                continue
            if _DATE_RE.search(last_s):
                continue          # 纯数字日期已由①报，不重复判
            if not _sig_month_shape(last_s):
                continue          # 形状门：施行日期条款等非落款块放行
            low = _ZW_RE.sub("", last_s).casefold()
            matched = {mm for name, mm in month_table[lg].items()
                       if name.casefold() in low}
            if len(matched) != 1 or matched == {mo}:
                continue
            if not re.search(r"(?<!\d)%d(?!\d)" % d, last_s):
                continue          # pub 日号不在场 → 不是落款日
            if not (re.search(r"(?<!\d)%d(?!\d)" % y, last_s)
                    or re.search(r"(?<!\d)%d(?!\d)" % (y + 543), last_s)):
                continue          # pub 年号不在场（th 容差 +543）
            names = sorted(n for n, mm in month_table[lg].items()
                           if mm in matched and n.casefold() in low)
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "落款月名 %s 与 published_at 月份不一致：published_at 为 "
                 "%04d-%02d-%02d（%d 月），落款写的是 %d 月——请核对发布日期"
                 "后以正确月份落款" % (" / ".join(names), y, mo, d, mo,
                                      next(iter(matched))))


