# -*- coding: utf-8 -*-
"""P58：句末标记之后不得以小写开头

句号/问号/叹号/分号之后，本语应有句首大写。缩写表（e.g. / i.e. / No.）与
无大小写概念的文字系统（ka/hy 的部分形态）有单独豁免。法规线 error、博客线
warning——博客的 hy 存量欠账归博客线自己改稿。

v1.76 增「行首罗马章号」豁免：`VIII. fejezet` / `VIII. Kapitel` 这类章标题里
的点不是句末。旧口径靠 `_p58_is_abbrev` 的「≤3 字母＝缩写」放行 I/II/III/VII，
四字以上的 VIII 漏网，把正确的匈牙利语章号判成句首小写 error（REG311 hu 实证：
10 章法规只有 `VIII. fejezet. Felügyelet` 一处报红，其余 IX 以下全放行——
纯字母数巧合，不是规则）。章数 ≥8 的法规在 hu/da/no/sk/hr/sr/bg/uk/be/lt 等
语向都会同型复发，故按缺陷族修判据而不是改稿。

v1.77 增「匈牙利语日期序数」豁免：`1993. február 22-én` 这类「数字 + 点 + 月份名」
是匈牙利语标准日期形，数字后的点不是句末标记。REG341 商标法沿革段实证：
`1982. augusztus 23-án; … 1993. február 22-én elfogadott` 被 C 臂报
「行内句末后小写 f」error；全库 hu 存量 699 处同形均未报（靠巧合未触列位），
按缺陷族修判据。只掩「数字. + 小写月份词」形状本身，真句末小写照报。
"""
import re

from core.consts import _MD_PH
from plugins._health import _p58_case_hits, _p58_message

RULE = "P58"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.75 立规（REG2 hy 实证 11 处、F3 hy 存量 3 处）：句号后紧跟小写开头，"
                    "是本语正字法硬伤，读者第一眼就看出「这句是拼上去的」。三臂口径"
                    "（分号/缩写/代码围栏）与开普兰语系的大小写规则见常量处 P58 注释。"
                    "分档理由同 P56：法规线 error（译本没有「刻意的全小写」这种写法），"
                    "博客线 warning——存量欠账归博客线自己排期修。"
                    "v1.76（REG311 hu 实证）：行首罗马章号后的点不是句末，"
                    "旧豁免只覆盖 ≤3 字母，VIII. fejezet 被误判 error。"
                    "v1.77（REG341 hu 实证）：`1993. február` 日期序数点不是句末，"
                    "沿革段被 C 臂误报 error；hu 存量 699 处同形，按缺陷族修判据。"
                    "v1.78（REG323 47 语实证，2026-12-05）：解读块在句号后直接接"
                    "「β-乳球蛋白」（β 是化学名前缀符号，本无大写形），da/de/en/fi/nl"
                    "等语向被 C 臂判「句首小写」error。补句首希腊字母掩码：只把句末"
                    "标记后的单个希腊小写字母等长换大写形用于判定；真句首小写照报。",
}
# 行首罗马数字 + 紧跟的点＝章/节序号，不是句子收尾。
# 只吃「行首 + 纯罗马字母串 + 点」这一形状，等长替换成空格以保持行号/列号偏移，
# 顺带让 `_p58_word_end` 看到空白而跳过 A 臂、arm C 的行首字母不再是小写。
# FEEDBACK 2026-12-01 回流（REG319 hu）：整行加粗章标题
# `**VIII. fejezet …**` 行首是 `*`，旧前缀只吃 `#>`，VIII. 被当句末点
# 后接小写报红。前缀补 `*`/`_`（含 **/__/*+空格），只吃行首纯罗马
# 字母串+点，真句末小写照旧报。
_ROMAN_HEAD_RE = re.compile(r"(?m)^([ \t]*[#>*_]*[ \t]*)([IVXLCDM]+)(?=\.)")

# 行首「单字母 + 右括号/点/顿号」＝法定枚举标记（致敏物质 a）b）…、注销情形 (一)(二)…
# 的字母形），不是句子收尾后的正文首词。REG343 回流：GB 7718-2025 致敏物质 a)-h) 清单
# 行首小写枚举标记被 C 臂误判句首小写 error（34 处），与已豁免的罗马章号同族。
# 只吃「行首 + 恰一个字母 + 紧跟 )/）/./、」，多字母词（如 `la suite`）不受影响。
_ENUM_HEAD_RE = re.compile(r"(?m)^([ \t]*)([A-Za-z])(?=[)）.、])")

# 匈牙利语日期序数：「数字 + 点 + 空格 + 月份词」的点不是句末（v1.77，REG341 实证）。
# 月份词表封闭（12 个），不误伤真句末小写：句末点后接月份词开头的普通小写词
# 在法规正文中不存在该搭配（月份首词即月份名本身，日期语境由「数字. 」前缀保证）。
_HU_MONTHS = ("január|február|március|április|május|junius|július|augusztus|"
              "szeptember|október|november|december")
_HU_DATE_RE = re.compile(r"(\d{1,4})(\. )(" + _HU_MONTHS + ")")


def _mask_roman_heads(text):
    """把行首罗马章号的字母掩成等长空格；正文本身不改，只影响检测。

    REG340 回流：法规章标题常写 `## VIII. fejezet`，旧正则 `^[IVXLCDM]+`
    不覆盖 `## ` 前缀，使 `VIII.` 后的小写章名被判句首小写 error
    （药品管理法 hu B95 实证）。前缀改为容许空白 + markdown 标题符 `#'，
    仍只掩罗马字母本身（`m.group(1)` 原样保留），保持等长与列号偏移。
    """
    return _ROMAN_HEAD_RE.sub(
        lambda m: m.group(1) + " " * len(m.group(2)), text)


def _mask_enum_heads(text):
    """把行首「单字母 + )/）/./、」枚举标记的字母掩成空格（等长），
    使 C 臂不再把致敏物质 a)-h) 这类法定列举标记误判为句首小写。
    只吃单字母，真句首小写（多字母词首字母）不受影响。"""
    return _ENUM_HEAD_RE.sub(lambda m: m.group(1) + " ", text)


def _mask_hu_dates(text, lg):
    """hu 语向：把「数字. 月份」的月份首字母掩成大写（v1.79，REG396 实证）。

    `1993. február 22-én` 的点是序数点不是句末；只改判定副本，等长替换保住
    行号/列号。

    REG396 回流：v1.77 把「数字 + 点 + 空格」整段掩成空格，日期若正好位于
    句首（`…törvény. 2025. szeptember 12-én …`），掩掉数字后月份词成了上一句
    句号后的首词，被判句首小写 error（原子能法 hu 解读第 1 块实测）。改为
    保留数字、只把月份首字母换大写：序数点后是月份名，上一句句号后是数字，
    两处都不再判小写；真句首小写（无日期掩码覆盖）照报。
    """
    if lg != "hu":
        return text
    return _HU_DATE_RE.sub(
        lambda m: m.group(1) + m.group(2) + m.group(3)[:1].upper() + m.group(3)[1:],
        text)


# 句首希腊字母＝化学名前缀符号（`…执行。β-lactoglobulin…`）：β/α/γ 本身没有大写形，
# C 臂却按「句号后首字母须大写」判它小写。只把句末标记后的单个希腊小写字母等长换成
# 对应大写希腊字母（仅改判定副本），真句首小写（拉丁/西里尔词）照报。
_GREEK_UP = {0x3B1: 0x391, 0x3B2: 0x392, 0x3B3: 0x393, 0x3B4: 0x394,
             0x3B5: 0x395, 0x3BB: 0x39B, 0x3C9: 0x3A9}
_SENT_GREEK_RE = re.compile(r"([.!?;…]\s+)([\u03b1-\u03c9])")


def _mask_greek_heads(text):
    """句末标记后的希腊小写字母（β/α/γ…）等长换成大写形，仅供大小写判定。"""
    def up(m):
        ch = m.group(2)
        return m.group(1) + chr(_GREEK_UP.get(ord(ch), ord(ch)))
    return _SENT_GREEK_RE.sub(up, text)


def run(view, emit):
    for art in view.articles:
        sev = "error" if art.is_reg else "warning"
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            bare = re.sub(r"!\[[^\]]*\]\([^)]*\)", _MD_PH, body)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)", _MD_PH, bare)
            bare = _mask_roman_heads(bare)
            bare = _mask_enum_heads(bare)
            bare = _mask_hu_dates(bare, lg)
            bare = _mask_greek_heads(bare)
            hits = _p58_case_hits(bare, lg)
            if hits:
                emit(RULE, sev, "%s/%s" % (lg, art.slug),
                     "句末标记后小写开头（本语应有句首大写；行列号均为"
                     "1-based，自动化脚本按列号切分需 col-1）: "
                     + _p58_message(hits))


