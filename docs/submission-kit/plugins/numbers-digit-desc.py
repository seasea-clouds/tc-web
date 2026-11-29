# -*- coding: utf-8 -*-
"""P47：母版「N 位」的描述位数字必须在译文同块存活

P36 只收「含小数点或 ≥3 位」、P19 只收 ≥10 的非年份整数，「8 位税号」的 8
两族都看不见。契约：母版块出现「N 位」，各语同一块必须把 N 写出来——独立数字、
本族数字折叠、复合屈折词干（achtstellige / восьмизначных）、或 NUMBER_WORDS
数词，任一形态在场即可。定位是「防整段丢失」，不做逐事实归属。

v2（REG290 回流）：旧实现只对 n==8 启用 `stem`/`word` 词表；「4 位数许可年份」
这类 n≠8 的描述位只能靠独立数字或核心 NUMBER_WORDS，he 等语向缺 4 的数词
（或写成 ארבע־ספרתי 一类复合形）时会误报。现按 n 读取 `stem<N>` / `word<N>`
词表，n≠8 也接受本语词干；词表仍只放库、不放代码。
"""
import re

from core.consts import _DIGIT_DESC
from core.textutil import _ascii_digits, _block_kind, digit_word_present
from plugins import _lexicon

RULE = "P47"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.52 r79 全量数字对账抓到的真缺陷就在这里：母版「正面清单 1476 个"
                    "8 位税号」，清单规模 1476 三族都查，修饰它的「8 位」在 ta 译文"
                    "被写成无义的 எண்படி，「八位」整段丢失，其余判据全绿。"
                    "A08 反向教训：词干/数词表只覆盖「八」，拿 eight 顶替目标值 5 的"
                    "语向曾被判通过，因此 n≠8 时只认独立数字与 NUMBER_WORDS。"
                    "已知边界：块内已有别的同数值词（「八部门」的 eight）时会放过"
                    "单点错写——本条定位是防整段丢失，不做逐事实归属。"
                    "v2（REG290 2026-11-28 回流）：第六十五条「第二位到第五位代表"
                    "4 位数许可年份」暴露 n≠8 的同类缺口——旧实现只给 n==8 开"
                    "`stem`/`word` 词表，he 的 NUMBER_WORDS 又没有 4；译语若写"
                    "ארבע־ספרתי 或 ארבע 而不写阿拉伯 4，只能靠新词表。现改为按 n"
                    "读 `stem<N>`/`word<N>`，n≠8 也接受本语词干；数据全在 judge-forms，"
                    "新增语向只补行，不改判据。",
}


def _extra_maps(view, n):
    """n≠8 的专用词表：stem<N> / word<N>。"""
    return (_lexicon.judge_map(view, RULE, "stem%d" % n),
            _lexicon.judge_map(view, RULE, "word%d" % n))


def _extra_present(lang, low, stems, words):
    """n≠8 时接受本语词干（前缀）或完整数词（Unicode 词边界）。"""
    for s in (stems or {}).get(lang, ()):
        if s and re.search(r"(?<!\w)%s" % re.escape(s), low):
            return True
    for w in (words or {}).get(lang, ()):
        if w and re.search(r"(?<!\w)%s(?!\w)" % re.escape(w), low):
            return True
    return False


def run(view, emit):
    stems = _lexicon.judge_map(view, RULE, "stem")
    words = _lexicon.judge_map(view, RULE, "word")
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        want = [sorted({int(m.group(1)) for m in _DIGIT_DESC.finditer(x)})
                for x in art.blocks(ml)]
        if not any(want):
            continue
        extra = {}
        for ns in want:
            for n in ns:
                if n != 8 and n not in extra:
                    extra[n] = _extra_maps(view, n)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            for bi, blk in enumerate(art.blocks(lg)):
                if bi >= len(want) or not want[bi]:
                    continue
                if _block_kind(blk) in ("TABLE", "CODE", "IMG"):
                    continue
                folded = _ascii_digits(blk)
                low = folded.casefold()
                miss = []
                for n in want[bi]:
                    ok = digit_word_present(
                        lg, n, folded, low,
                        stems=stems if n == 8 else None,
                        words=words if n == 8 else None)
                    if not ok and n != 8:
                        ok = _extra_present(lg, low, *extra.get(n, ({}, {})))
                    if not ok:
                        miss.append(n)
                if miss:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块母版「%s 位」的位数 %s 在译文缺失"
                         "（须以数字或数词写出）"
                         % (bi + 1,
                            "、".join(str(n) for n in want[bi]),
                            "、".join(str(n) for n in miss)))


def review(finding, view):
    return finding
