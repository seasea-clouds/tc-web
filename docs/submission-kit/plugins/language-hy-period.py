# -*- coding: utf-8 -*-
"""P42：亚美尼亚语正文不得出现 ASCII 句点（句末应为 ։）

仅允许小数、 թվական 缩写「թ.」、链接/代码、官方英文声明整句与官方附件
文件后缀里的句点。ASCII 句点是英文残留的最硬信号——hy 正字法里没有这个
字符出现在句末。
"""
from plugins._lang import _p42_hy_ascii_periods
from plugins import _lexicon
import re

# 多段十进制条款号（4.2.1 / 8.1.1 / 4.3.4.1）里的点是编号分隔符，不是亚美尼亚语句末句点。
# REG343 回流：GB 7718-2025 这类用十进制条款号的强制国标，hy 译本条款号被 P42 误判
# （P42_DECIMAL_RE 只掩单段小数 N.N，N.N.N 的第二段点漏网）。与已豁免的单段小数/罗马章号
# 同族，按缺陷族修判据：整段 `\d+(\.\d+)+` 等长掩空格，真句末 ASCII 句点照旧报。
_CLAUSE_NUM_RE = re.compile(r"\d+(?:\.\d+)+")

# I-02 回流（2026-12-16，wb-write-4）：拉丁文号缩写 `nota n.23781` 的 `n.` 点
# 是文号编号分隔符，不是亚美尼亚语句末句点。hy 正文「……նախարարության
# nota n.23781-ն է」「nota n.23781-ի մոտեցմամբ」被 P42 判红（2 处）。
# 全库 523 篇 hy 反证：n.<digit> 仅本篇 2 处，全是 nota n.23781 文号，无真句末误写。
# 只掩「nota + 空白 + n. + 数字」里的 n. 点，与小数/缩写/章号同族按缺陷族收窄；
# 独立 n.、普通单词句末点照旧报。等长掩空格保持后续掩码位置对齐。
_NOTA_DOCNUM_RE = re.compile(r"(?<=\bnota\s)n\.(?=\s*\d)", re.IGNORECASE)


def _mask_clause_numbers(text):
    text = _NOTA_DOCNUM_RE.sub(lambda m: " " * len(m.group(0)), text)
    return _CLAUSE_NUM_RE.sub(lambda m: " " * len(m.group(0)), text)

RULE = "P42"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": ["hy"], "zones": ['body']}

RATIONALE = {
    RULE: "v1.42 实测（C3 hy）：正文句末用「.」而亚美尼亚语正字法用「։」，同一篇里"
                    "两种句点并存，读者一眼看出前段是英文直译。掩码先剥链接目标、代码、"
                    "小数与 թվական 缩写「թ.」，只判真正的句末句点——不剥就会把"
                    "「1.5%」「թ. 2024」整片判红。射程锁 hy：其他语向的句点就是正字法。"
                    "v2.26 补「点+2~5 拉丁字母」的官方附件文件后缀豁免（REG40 "
                    "136 号公告 hy 实测：两份 .docx 附件名的点被误判成句末英文句点，"
                    "而该串受 S08 verbatim 保护不能改稿），按缺陷族覆盖 "
                    ".docx/.pdf/.xls/.html，不按篇登记词形；负向对照见 "
                    "selftest/_p42_file_ext_mask.py。"
                    "REG343 回流（GB 7718-2025 hy 实证 123 处）：十进制条款号 4.2.1/8.1.1 "
                    "的第二段点被误判句末 ASCII 句点——旧 P42_DECIMAL_RE 只掩单段小数 N.N。"
                    "插件层整段掩 `\\d+(\\.\\d+)+`，与单段小数/罗马章号同族；真句末 ASCII 句点照旧报。"
                    "REG89 阶段 5-a 射程复核（48 语向实测）：bn/ne/hi 句末本用 `।`，"
                    "ar/fa 句末本用 ASCII `.`，ur 句末本用 `۔`（U+06D4，ar/fa 误用由 "
                    "P70 管），ka/sw/ta/si/be 句末本用 ASCII `.`——这些语向不纳入本条："
                    "纳入即整片误报。实测 bn/hi/ne/ur 正文残留的 8 个 ASCII `.` 全部是"
                    "罗马节序号头（I. II. … VIII.），不是句末英文句点，无需新掩码。"
                    "本条射程维持 hy 单语；句点体系扩写会写宽成空校验，收窄才防误报。"
                    "v2.27（REG379 回流 2026-12）：hy 章号序数点豁免。REG379 hy 译本"
                    "分章写 `Գլուխ I.`～`Գլուխ VII.`（7 处），章号词在前、罗马数字"
                    "不在行首——旧 P42_ROMAN_HEAD_RE 只掩行首 `^[IVX]{1,5}\\.` 吃不到，"
                    "章号序数点被误判句末句点（序数点不是句末；误改 `։` 反而破坏"
                    "章号写法，编写者实测回滚）。与 P42_ROMAN_HEAD_RE/hu 日期序数点"
                    "同缺陷族，core/consts/punctuation.py 新增 P42_HY_CHAPTER_RE"
                    "（`Գլուխ\\s+[IVXLC]{1,7}\\.(?=\\s)`）入掩码链；真句末句点照报。"
                    "v2.28（E-07 回流 2026-12-12）：hy 正文裸域名 "
                    "cifer.singlewindow.cn 被本条报点后，编写者第一反应是用行内"
                    "反引号包裹规避——本条确实过了，却撞上 P23/P26 行内代码数"
                    "不一致（母版该块无行内代码），两条判据互斥，改了两遍。正解"
                    "是补协议头写 `https://cifer.singlewindow.cn` 完整形，由 "
                    "_URL_RE 整段剥离。口径固化：凡本条掩码族会剥离的形态"
                    "（URL/行内代码/小数/缩写/文件后缀），出稿侧一律写完整 "
                    "https:// URL 或改本语表述，不得用行内代码对冲判据——"
                    "一条判据的合法修法不得成为另一条判据的报红源。"
                    "与 P58 的 hy 互斥同理：本条命中的句中句读应改逗号"
                    "（՝ 或 ，），不是 `։`——句中改 `։` 会立刻触发 P58"
                    "（句末标记后小写），正确修法是块内全逗号、每块一个 "
                    "`։` 收尾。"
                    "v2.29（I-02 回流 2026-12-16，wb-write-4）：拉丁文号缩写 "
                    "`nota n.23781` 的 `n.` 点被误判句末 ASCII 句点（本篇 2 处，"
                    "全库 523 篇 hy 反证 n.<digit> 仅本篇文号、无真句末误写）。"
                    "插件层加 `_NOTA_DOCNUM_RE` 只掩「nota+空白+n.+数字」里的 n. 点，"
                    "与小数/缩写/章号同族按缺陷族收窄；独立 n. 与普通句末点照报。",
}


def run(view, emit):
    official = _lexicon.official_en_re(view)
    for art in view.articles:
        if "hy" not in art.parsed:
            continue
        hits = _p42_hy_ascii_periods(
            _mask_clause_numbers(art.body("hy") or ""), official)
        if hits:
            emit(RULE, SEVERITY, "hy/%s" % art.slug,
                 "正文出现 ASCII 句点「.」（句末应为 ։；仅允许小数、"
                 " թվական 缩写「թ.」与链接/代码）: "
                 + "；".join("…%s…" % h for h in hits[:3])
                 + ("；等共 %d 处" % len(hits) if len(hits) > 3 else ""))
