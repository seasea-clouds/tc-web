# -*- coding: utf-8 -*-
"""P168：摘要日期「只写年份不写月日」悬空（母版含月日时）

REG429（充电宝 CCC 二维码试点公告）48 语实证：zh 母版摘要写明
「2025 年 12 月 23 日发布 / 2027 年 3 月 1 日起」，de/en/es/fr/it/nl/pt 七语
摘要只写「from 2027」、th 只写「ตั้งแต่มีนาคม 2027」——机检全绿（R62 只抓
**标题**的「逗号+四位年份」悬空，不覆盖 excerpt；F03/S09 只看长度与单句），
人工通读才发现漏了日号。

判定：zh（母版）excerpt 含「N 月 N 日」完整日期时，译语 excerpt 必须
出现**日号证据**——至少一个 1-2 位数字 run（排除月号：数字后紧跟
月/월）。不按「年份 ±18 字符窗口」判：全库探针（346 篇 / 2758 语向）
实测 411 处假阳全是 REG105 族「日期在句尾、年份在句首」的正常语序
（af `…die 2026 GKP uit…, vanaf 1 Sep…`），窗口口径站不住。在场口径
的代价是漏报「摘要只有公告号等无关数字、没有日期」的形态
（fr `Avis No. 50 de 2026` 的 50 会被误当证据）——漏报面交人工终审
兜底，误报面必须为零（warning 噪声会淹没真缺陷）。

译语 excerpt 完全不含年份 → 不判（日期整体缺失属压缩裁量，F07 预算约束下
合法；本条只抓「写了年份却没写日号」的悬空形态）。zh 母版无月日 → 全篇
不激活。射程只扫 frontmatter excerpt，正文日期归 R62/P77 各自把守。

探针终版（346 篇 / 2758 语向）：412 处存量命中全为真缺陷——REG119 族
46 语连日期整段丢失（zh「有效期至 2031 年 11 月 5 日」译语只写产品列表）、
REG110 ur 用文字数词日期（P172 同族）、REG429 形态已被写手当轮修掉。
故译语「无年份」也照报（日期整体缺失比悬空年份更重，REG119 实证）。
warning 起步：存量 412 处按篇清账，清完升 error。
"""
import re

RULE = "P168"
RULES = [RULE]
PHASE = 70
CATEGORY = "frontmatter"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "REG429 回流（2026-12-13）：7 语摘要只写「from 2027」漏掉"
          "「1 March 2027」的日号，机检全绿靠人工发现；R62 射程是标题，"
          "excerpt 无判据。母版 excerpt 含月日时，译语摘要必须出现日号"
          "（1-2 位数字 run，排除月号）。口径演进：初版按「年份 ±18 窗口」"
          "判，全库探针 346 篇 411 处假阳（REG105 族日期在句尾、年份在"
          "句首的远距语序）推翻该口径；改「摘要在场日号」——误报面为零，"
          "已知漏报面＝摘要只有无关数字（公告号 No. 50）而无日期的形态，"
          "交人工终审兜底。探针 412 处存量全为真缺陷（REG119 族日期整段"
          "丢失、REG110 ur 文字数词日期），译语无年份也照报。warning "
          "起步：存量按篇清账，清完升 error。",
}

# zh 母版「N 月 N 日」（允许数字与汉字间有空格：2027 年 3 月 1 日）
_ZH_MONTH_DAY = re.compile(r"\d{1,2}\s*月\s*\d{1,2}\s*日")
# 四位年份（前后不接数字）
_YEAR_RE = re.compile(r"(?<!\d)\d{4}(?!\d)")
# 1-2 位数字串（日号候选；前后不接数字，避免把相邻四位年份当日子）
_DAY_RUN_RE = re.compile(r"(?<!\d)\d{1,2}(?!\d)")
# 月号排除：数字后紧跟月单位（ja 月 / ko 월 / zh 月）→ 是月份不是日号
#（「2027年3月から」的 3 不得抵作日号；「2027年3月1日」的 1 后跟 日 才算）。
_MONTH_MARK_RE = re.compile(r"\d{1,2}\s*(?=[月월])")


def _has_day(text):
    """译语摘要是否存在日号证据（任一非月号的 1-2 位数字 run）。"""
    for d in _DAY_RUN_RE.finditer(text or ""):
        if _MONTH_MARK_RE.match(text, d.start()):
            continue                      # 月号，不抵日号
        return True
    return False


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        ctx = getattr(art.pkg, "ctx", None)
        ml = (getattr(ctx, "master_lang", None)
              or ("zh" if "zh" in art.parsed
                  else "en" if "en" in art.parsed
                  else (sorted(art.parsed)[0] if art.parsed else "zh")))
        fm_ml = art.fm(ml) or {}
        excerpt_ml = str(fm_ml.get("excerpt") or "")
        if not _ZH_MONTH_DAY.search(excerpt_ml):
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            excerpt = str((art.fm(lg) or {}).get("excerpt") or "")
            if not excerpt:
                continue
            if _has_day(excerpt):
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "母版摘要日期含月日，译语摘要未见日号（形态：只悬空写年份 / "
                 "日期整段丢失 / 日期写成文字数词如 ersten Januar・一月一日）"
                 "——日期一律用阿拉伯数字（P172 同口径），补全「日号 + 月份」"
                 "完整日期（如 1 March 2027 / 2027年3月1日），并保持摘要"
                 " ≤185 字符")

