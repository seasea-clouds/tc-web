# -*- coding: utf-8 -*-
"""P143：短锚句块增句——母版「单句短块」在译语被补成两句

C-10 实证（2026-12 阶段 4 逐语审计）：母版 B12「落到清单上是三件事。」只有一个
句号、去空白 10 字符，es/no/sl/tr/ca 四语各补一句导览句（«Vayamos una por
una.» / «Den inneholder tre konkrete punkter.» / «Na njem so tri stvari.» /
«Üçü de aynı takvimin parçasıdır.» / «Ni una més, ni una menys.»），ka/nl 同型
此前已修。块数、列表项数、数字锚全部对齐，机检全绿——增的不是篇幅而是
母版没有的一层话。

P125 只筛「块长相对本语中位数异常偏长」且 APPLIES_TO 仅 regulation；十来字
的短块补一句后块长仍远小于其他块，中位比闸门碰不到，insight 线更是在射程外。
本条做与 P125 互补的定向窄筛：

判据（只筛母版「短锚句」）：母版块满足——非标题/非图/非列表/非
`<!-- original -->`、句终符（。！？）恰 1 个、去空白后 ≤ 24 字符——视为短锚句；
译语同块的句终符（含 । ۔ ։ ؟ 与 ASCII .!?）须 ≤ 1（泰语等无句终符习惯允许 0）。
数字两侧的小数点/编号点、单字母缩写点、叠用叹问号不计入，避免撞上
P36/P34/text-double-punct 的既有射程。warning 级：句子的拆合是编辑裁量，
机检只把「母版一句、译语两句」这类结构性增层捞出来交人工逐语裁定。

v1.2（REG371/REG379 回流 2026-12：短条号句的条号分隔句读剥离）
母版「第三十四条　本规定由海关总署负责解释。」类短条号句（解释权/施行日期/
废止条款）在 48 语必然带条号前导——hu `A 34. cikk. …`、pl `Art. 34. …`、
hy `Հոդված 34։ …`、tr/az `Maddə 9. …`、sq `Neni 5. …`、cs/sk `Člen 9. …`、
be/ru `Статья 9. …`、zh `第N条 …`。标签自带的句读（`34.` 尾点、`cikk.` 缩写点、
hy `։`）是**条号分隔符，不是正文句终符**；旧口径把它们计入译语句终符，
每遇短条号句就稳定误报「译语 2 个句终符」（REG371 hu/hy/pl 三语实证）。
v1.2 在句终符计数前剥离**块首前导条号标签**（词形 + 数字 + 其句读；
含 ≤3 字母前导冠词如 hu `A`）；剥离只作用于块首前导一次，句中真正的
第二句不豁免；真增层（条号 + 两个正文句）仍报。这把「每篇必报且不可修」的
噪声（与 W02 母版长段、R48 英文键同类）压到零，而不放松对真增层的检测。
"""
import re

RULE = "P143"
RULES = [RULE]
PHASE = 61
CATEGORY = "parity"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"
ENABLED = True

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "C-10 阶段 4 审计实证（es/no/sl/tr/ca/ka/nl 七语同病）：母版 B12 单句短块"
          "「落到清单上是三件事。」（10 字符 1 句号）在七语被补成两句，块数/列表/"
          "数字锚全对齐、机检全绿。P125 的中位比闸门筛不到短块补句，且仅适用"
          " regulation；本条对「母版单句 ≤24 字符」的短锚句做定向比对，译语句终符"
          "多于母版即报 warning 交人工裁定。REG357（regulation 补写）同族，"
          "判据互补不重叠。（规则号 P140–P142 已被占用，故取 P143。）"
          "v1.2（REG371/REG379 回流 2026-12）：短条号句的条号分隔句读"
          "（hu `34. cikk.`、pl `Art. 34.`、hy `Հոդված 34։`、tr/az `Maddə N.`、"
          "sq `Neni N.`、cs/sk `Člen N.`、be/ru `Статья N.`、zh `第N条`）在计数前"
          "按块首前导剥离；标签句读不是正文句终符，REG371 hu/hy/pl 三语短条号句"
          "实证旧口径整批误报。剥离仅块首一次，句中第二句不豁免，真增层照报。",
}

_MAX_MASTER = 24        # 母版短锚句的可见字符上限（去空白）
_ZH_TERM = ("。", "！", "？")
_LIST_RE = re.compile(r"(?<!\d)\d{1,2}[.)．]")

# 块首条号前导。zh「第N条」数字内嵌、词后无数字，单列分支；其余语向为「词形+数字+句读」。
# `։`(U+0589)/`՝`(U+055D) 均为 hy 条号分隔形。
_ARTICLE_LABEL_RE = re.compile(
    r"^\s*(?:[A-Za-zÀ-ÿĀ-ſА-яӐ-ӿ]{1,3}\s+)?"
    r"(?:"
    r"第\s*[0-9一二三四五六七八九十百]{1,5}\s*条\s*"
    r"|(?:Art(?:icle|ikel|igo|icolo|ícul|икл)?\.?"
    r"|Č(?:len|lánek|lan)"
    r"|Cikk(?:ely)?|cikk(?:ely)?"
    r"|Madde|Maddə"
    r"|Neni|Հոդված|Член|Статия|Статья|Члан|Стаття|Артыкул|Điều|المادة"
    r"|Klauzula|Clausola|Cláusula|Clàusula|Paragraf|পরিচ্ছেদ|ধারা"
    r")\s*[0-9]{1,3}[.:：．։՝。,;]?\s*"
    r")", re.U)

# hu 型：数字在前的条号（`34. cikk.` / `34. cikkely.`），冠词可前导。
_NUM_LABEL_RE = re.compile(
    r"^\s*(?:[A-Za-zÀ-ÿ]{1,3}\s+)?\d{1,3}[.:：．։՝]\s*"
    r"(?:cikk(?:ely)?|člen|článek|član|clausola|paragraf|madde|maddə|neni)\.\s*", re.U)


def _strip_leading_label(text):
    """剥离块首前导条号标签（hu 数字型先试，词形型后试）；仅块首一次。"""
    t = _NUM_LABEL_RE.sub("", text, count=1)
    return _ARTICLE_LABEL_RE.sub("", t, count=1)


def _visible(s):
    return "".join((s or "").split())


def _is_special(block):
    """标题/图/列表/引用/表格/official 标记块不参与；列举项天然句式自由。"""
    b = block.lstrip()
    return (b.startswith(("#", "![", "-", "*", ">", "|"))
            or "<!-- original -->" in block
            or len(_LIST_RE.findall(block)) >= 3)


def _terms(text):
    """译语句终符计数：各语句末标点 + ASCII .!?；剔除数字点/缩写点/叠用。"""
    n = 0
    for i, ch in enumerate(text):
        prev = text[i - 1] if i else ""
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if ch in "।۔։؟":                      # hi/bn/ne · ur · hy · ar 疑问
            n += 1
        elif ch in ".．!?！？":
            if ch in ".．" and (prev.isdigit() or nxt.isdigit()):
                continue                      # 小数 / 编号点
            if ch in ".．" and prev.isalpha() and (i - 2 < 0 or text[i - 2] in " (["):
                continue                      # 单字母缩写点
            if ch in "!?！？" and prev in "!?！？":
                continue                      # 叠用叹问号只计一次
            n += 1
    return n


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        base = art.blocks(ml)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            cur = art.blocks(lg)
            if len(cur) != len(base):
                continue
            for i, mb in enumerate(base):
                if _is_special(mb) or "<!-- original -->" in mb:
                    continue
                if sum(mb.count(t) for t in _ZH_TERM) != 1:
                    continue
                vlen = len(_visible(mb))
                if vlen > _MAX_MASTER:
                    continue
                got = _terms(_strip_leading_label(cur[i]))
                if got > 1:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "母版第%d块为单句短锚（%d 字符、1 句终符），译语有 %d 个"
                         "句终符——疑似补句/增层，回读母版逐句裁定"
                         % (i + 1, vlen, got))


def review(finding, view):
    return finding
