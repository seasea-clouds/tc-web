# -*- coding: utf-8 -*-
"""P111：句尾「同语词形紧贴前词」串稿（REG337 bn 实证）。

子代理批量出稿时偶发把某个高频实义词粘到大量句尾，如 bn 把「সুবিধা」
（便利/设施）粘到 78 个句尾：`থাকতে হবেসুবিধা`、`করেসুবিধা`。
P56 只判非本语字母串稿，同语词粘连完全漏检。

判据口径（保守，只报成规模的）：受控词形表 `_GLUED_TAIL` 逐语给出
「词形 → 全篇最少紧贴次数」。统计该词形在正文的两种出现：
  - glued：前一字符是本语字母/元音符号（非空白、非标点），且后跟句读/空白；
  - free ：前一字符是空白或标点（合法实义）。
仅当 glued ≥ 阈值 且 glued ≥ free×3 才报——单例合法复合词不误伤。
词形载荷放插件内（判据层），与 `text-repeat-word.py` 的放行层同口径，
不进 core、不进 `_lexicon` 访问层（A9）。
"""
import re

from core.textutil import _line_of
from plugins._fmt import fmt_hits

RULE = "P111"
RULES = [RULE]
PHASE = 55
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": ["bn"], "zones": ["body"]}

RATIONALE = {
    RULE: "REG337 回流：bn 出稿把「সুবিধা」粘到 78 个句尾（থাকতে হবেসুবিধা／করেসুবিধা），"
          "仅 8 处前导空格为合法实义（সরঞ্জাম বা সুবিধা）；P56 按 Unicode 区段只判"
          "非本语字母串稿，同语词粘连零报警。判据按「词形紧贴前词 + 后句读」计数，"
          "glued≥阈值且 glued≥free×3 才报，避免误伤合法复合词与单例。"
          "词形与阈值由实测语料给出，扩语向须同步自检臂。",
}

# {语向: [(词形, 最少紧贴次数)]}；词形为字面串，正则转义后精确匹配。
_GLUED_TAIL = {
    "bn": [("সুবিধা", 10)],
}

_PUNCT = "।,;:!?۔。；，！？"


def _hit_lines(body, lang, word, threshold):
    pat = re.compile(re.escape(word))
    glued, free = [], 0
    for m in pat.finditer(body):
        a, b = m.start(), m.end()
        prev = body[a - 1] if a > 0 else ""
        nxt = body[b] if b < len(body) else ""
        if prev and prev not in " \n\t" + _PUNCT and (not nxt or nxt in " \n\t" + _PUNCT):
            glued.append((_line_of(body, a), prev + word + nxt))
        elif prev in " \n\t" + _PUNCT:
            free += 1
    if len(glued) >= threshold and len(glued) >= free * 3:
        return glued
    return []


def run(view, emit):
    for art in view.articles:
        for lg, entries in _GLUED_TAIL.items():
            body = art.body(lg) or ""
            if not body:
                continue
            for word, threshold in entries:
                hits = _hit_lines(body, lg, word, threshold)
                if hits:
                    hits = hits[:30]
                    msg = "句尾同语粘词 %r：%d 处紧贴前词（合法空格形仅少数），" % (
                        word, len(hits))
                    msg += "如 " + "、".join("%d 行「%s」" % (ln, ctx) for ln, ctx in hits[:3])
                    msg += "。须在词形前补空格或删多余粘词。"
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)


