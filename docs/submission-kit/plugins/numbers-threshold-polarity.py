# -*- coding: utf-8 -*-
"""P59：本数式极性——母版「N% 以上」含本数，译文不得写成严格大于

立法技术规范：「以上」含本数（≥N）。译文若把门槛写成「超过 N」/«выше N»/
«plus de N»，读者会漏掉恰为 N 的那一档。块数不对齐时不判（错位比对会张冠李戴，
P23 已另行报「逐块一一对应」）。
"""
from __future__ import annotations

import re

from core.consts import P59_NEGWORDS
from core.textutil import blocks as _blocks
from plugins._lexicon import phrase_block

# P59_MASTER_ANCHOR（原 core/consts/punctuation.py，第四批 4a 归位：单用名随判据走）
# --- P59（v2.01）本数式极性：母版「N% 以上」含本数，译文不得写成严格大于 ------
# 由来：A6 逐语人工审核（r22 阶段 B）实抓 8 语把「IgG 含量定在 10% 以上」译成
# 「超过 10%」——门槛被抬高一个点，而同块下一句「您的检测报告要能覆盖它」要求
# 10 这个值本身合格，排除式与该句自相矛盾。
# 根因不是漏改，是**漏检**：r5 那轮的探测器只认「该语向已被术语表钉住包含式」，
# 未钉＝默认已包含＝把「没看见排除式标记」当成「看见不含本数」。⇒ 本条把判据
# 从「库表反推」换成「形状直判」：母版块含 `N% 以上` ⇒ 该块对应译文块里
# **数词紧邻的比较形**即红。
# 数词锚定（模板里的 {N}＝母版该块的阈值数字）是必要条件：不带数词的
# over／más／више 在同块里可能属于别的句子。窗口式（比较词前后 12 字符内出现
# 数字）实测误报 6 语向（en "or above"、es "más del doble"、hi 「या उससे अधिक」、
# it "superiore al doppio"、ru 「не выше」…），换成数词锚定后全部归零。
# 否定词闸门：比较词与数词之间夹「不／未」（not／no／non／ikke／не／لا …）时
# 不算——«не более 10%»／«no más del doble» 是另一极（上限），不是本条要抓的形状。
# 白名单为什么不写：包含式正形（minst／cel puțin／angalau／«10% या उससे अधिक»）
# 在结构上不可能命中排除式模板（比较词与数词之间没有「or more／أو أكثر」同位）。
# 射程实测（tmp/a6/r24_polarity.py ①）：全语料 24 份中文母版只命中 A6 两块
# （块19 阈值 10；块23 罚款档 30 与 5——「30% 以上 2 倍以下」同样是含本数区间），
# 其余各篇 0 命中 ⇒ error 级不牵连带改面。
# 落地面实测（同脚本②）：47 语 × 命中块 ＝ 0 命中。
# 负控臂实测（同脚本③）：47 语各注入一条该语排除式，47/47 抓到、0 漏网；
# 表本身由 `ast.get_source_segment` 从探针文件逐字节搬入（非手打本语针）。
# 计数式（A6 块31「两个以上税号」）本轮**不入 P59**：{N} 要靠各语数词表，
# 25 语拉丁数词＋22 语非拉丁数词＝手打 needle 面过大、假阳与漏检都难校；该块
# 11 个曾写排除式的语向已由术语表 a6-b31-inclusive-two 逐语钉形（require＋forbid
# 双向）。开放项记在 insights/系列层待裁清单.md。
# 【编号说明】P59 这个号在 v1.97 曾预留给「引号不成对」尺并被实测否掉（各语
# 引号规范不同，需先有按语种的引号表）；本条按顺序取用 P59 ⇒ 引号配对判据若做，
# 取 P60。
P59_MASTER_ANCHOR = re.compile(u"(\\d+(?:[.,]\\d+)?)\\s*%\\s*以上")

RULE = "P59"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v2.01 实测（A6 法规篇目 47 语审读）：母版写「10% 以上」（含本数 ≥10，"
                    "立法技术规范），en/ru/fr 等语译成 more than 10% / выше 10% / "
                    "plus de 10%，恰好卡在 10% 的申请人被排除在门槛外；数字本身一致，"
                    "P36/P55/P19 全绿，只有语义极性判据能抓。射程＝母版含「N% 以上」"
                    "锚的块（全语料实测仅 A6 两块），因此不会对一般比较句误报；"
                    "否定词在比较词左侧（«не выше 10%»）或匹配串内部时豁免，"
                    "那正是「不超过」的合法写法。",
}


def exclusive_threshold_hits(templates, lang, text, nums):
    """译文块里「严格大于比较形直接带母版阈值数字」的命中串。

    模板本身是数据（`lexicons` 的 `phrase-block`，用途 `threshold-exclusive`），
    「怎么判」（把 `{N}` 换成候选数字、否定词豁免）是判据，留在插件里。
    2026-11-15 从 `core/textutil.py` 下沉：那条函数只有本插件调用，放在 core
    等于让一条规则拥有全库公共层，改判据要动公共文件。
    """
    out = []
    if not nums or not lang:
        return out
    alt = "|".join(re.escape(n) for n in nums)
    for tpl, _meta in templates.get(lang, ()):
        if "{N}" not in tpl:
            continue
        try:
            rx = re.compile(tpl.replace("{N}", "(?:%s)" % alt), re.UNICODE)
        except re.error:
            continue
        for m in rx.finditer(text):
            seg = m.group(0).lower()
            if any(w in seg for w in P59_NEGWORDS):
                continue        # 否定词夹在匹配串内部
            left = text[max(0, m.start() - 12):m.start()].lower()
            if any(left.endswith(w) or (w.strip() in left[-4:] and
                                        left.rstrip().endswith(w.strip()))
                   for w in P59_NEGWORDS):
                continue        # 否定词在比较词左侧（«не выше 10%»）
            out.append(m.group(0))
    return out


def run(view, emit):
    templates = phrase_block(view, "threshold-exclusive")
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        zh = _blocks(art.master_body)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            cur = _blocks(art.body(lg))
            if len(cur) != len(zh):
                continue
            hits = []
            for pi, zblk in enumerate(zh):
                nums = P59_MASTER_ANCHOR.findall(zblk)
                if not nums:
                    continue
                for h in exclusive_threshold_hits(templates, lg, cur[pi], nums):
                    hits.append((pi + 1, "/".join(nums), h))
            if hits:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     u"本数式极性：母版「N% 以上」含本数（≥N，立法技术规范），"
                     u"译文把门槛写成严格大于 "
                     + u"；".join(u"块%d 母版阈值 %s%% 译文 %r" % (bi, th, h)
                                  for bi, th, h in hits[:3])
                     + (u"；等共 %d 处" % len(hits) if len(hits) > 3 else u""))


