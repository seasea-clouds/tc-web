# -*- coding: utf-8 -*-
"""F16：译文 title 中的数字必须都来自母版标题（zh/en 并集）

红面：译文 title 出现母版标题中没有的数字。日期类数字错写是事实性错误
（B-17 实测：vi 标题日期写成 16/10/2026，母版为 23 October 2026，批量
替换事故把生效日期整体改错且不触发任何既有判据）。本判据同时抓：
日期错（16 vs 23）、年份错、凭空编号。母版取 zh 与 en 标题数字并集，
译文标题出现并集之外的任何数字即报红。
"""
import re

RULE = "F16"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

_NUM = re.compile(r"\d+")
# v1.42：千分位/分组写法的数字须先归一。母版写「26000」而译语按本语规范写
# 「26,000 / 26.000 / 26 000」时，_NUM 会把分组数字切成 26 与 000(=0)，
# 误报「title 含母版标题中没有的数字 [0, 26]」（A5 篇 39 语实测）。
# 只归一「1–3 位 + (分隔符 + 恰好 3 位)+」的整组写法，日期（16.10.2026）
# 与小数（9.1）不满足该形状，保持原切分。
_GROUPED = re.compile(r"\d{1,3}(?:[.,\u00a0\u202f\u2009'\u2019 ]\d{3})+(?!\d)")


def _nums(text):
    """抽出文本里的整数集合（先按本语分组符还原整值）。"""
    text = _GROUPED.sub(lambda m: re.sub(r"\D", "", m.group(0)), str(text))
    return {int(n) for n in _NUM.findall(text)}


# v1.43（存量体检 2026-12-21）：母版标题用汉字数词（四项/十二步/第三类/五单），
# 译语按本语惯例写阿拉伯数字（4つ/12 stappen/3 kategori/5 dokumen），旧口径只抽
# 母版标题里的 ASCII 数字，把忠实译文整批判红（B-15/O2/O3/O4/R3/G1/G2/REG334/
# REG298/REG356/REG86 实测）。现把 zh 标题里的汉字数词（含两）换算成阿拉伯数字
# 一并计入允许集；年份/日期/多位数数字仍只认字面，日期错写（18 vs 2027 年 8 月）
# 照报。
_CN_DIG = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
           "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_CN_UNIT = {"十": 10, "百": 100, "千": 1000, "万": 10000}
_CN_RUN = re.compile("[零〇一二三四五六七八九十百千万两]+")


def _cn_value(run):
    """汉字数词串换算：十二→12、二十→20、三百零五→305、两→2。"""
    total = 0
    section = 0
    digit = None
    for ch in run:
        if ch in _CN_DIG:
            digit = _CN_DIG[ch]
        elif ch == "万":
            section = (section + (digit or 0)) * 10000
            total += section
            section = 0
            digit = None
        else:
            unit = _CN_UNIT[ch]
            section += (digit if digit is not None else 1) * unit
            digit = None
    return total + section + (digit or 0)


def _cn_nums(text):
    """抽 zh 标题里汉字数词对应的整数集合（逐串换算，不合并相邻词）。"""
    return {_cn_value(m.group(0)) for m in _CN_RUN.finditer(str(text))}


RATIONALE = {
    RULE: "v1.41 实测：B-17 vi 标题日期写成 16/10/2026（母版 23 October 2026），"
          "批量替换事故把生效日期整体改错且不触发任何既有判据。"
          "标题中出现而母版标题（zh/en 并集）中没有的数字一律报红——"
          "既抓日期错（16 vs 23），也抓年份错与凭空数字。"
          "v1.43（存量体检 2026-12-21）：母版标题用汉字数词（四项/十二步/第三类/"
          "五单/四到六）时，译语按本语惯例写阿拉伯数字（4つ/12 stappen/3 kategori/"
          "5 dokumen）被旧口径整批判红（B-15/O2/O3/O4/R3/G1/G2/REG334/REG298/"
          "REG356/REG86 实测）。现把 zh 标题汉字数词串换算为整数并入允许集；"
          "多位数/年份/日期数字仍只认字面，日期错写（18 vs 2027 年 8 月）与凭空"
          "文号（2017/97/78）照报。",
}


def run(view, emit):
    for art in view.articles:
        masters = {}
        for m in ("zh", "en"):
            t = art.fm(m).get("title")
            if t:
                masters[m] = str(t)
        if not masters:
            continue
        allowed = set()
        for t in masters.values():
            allowed.update(_nums(t))
        # v1.43：zh 标题的汉字数词换算并入允许集（译语写阿拉伯数字属本语惯例）
        if "zh" in masters:
            allowed.update(_cn_nums(masters["zh"]))
        for lg in art.langs:
            if lg in masters:
                continue
            title = art.fm(lg).get("title")
            if not title:
                continue
            bad = sorted(_nums(title) - allowed)
            if bad:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "title 含母版标题中没有的数字 %s（母版标题数字并集 %s；日期类数字错写或凭空数字）"
                     % (bad, sorted(allowed)))


