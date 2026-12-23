# -*- coding: utf-8 -*-
"""P186：「续展」触发块内的续展语义错配形（里程碑 / 流程 / 修葺词族）

G-06（madrid-later-designation-china-hungary，2026-12-15）47 语人工全文
审核实证：母版「五年依附期、续展节点、商品项目清单都变成两套」与收尾段
「续展节点仍是原来那一个」两处，8 个语向把「续展节点/续展时点」译成了
「里程碑」或「流程阶段」词族——af hernuwingsmylpaal、he אבן דרך、
el ορόσημο、ja 節目、tr kilometre taşı、ar محطات、ur مراحل、sw ufuasi
（「遵从」）、hy վերանորոգում（「修葺」）。这些词在各自语言的本义域
（里程碑、车站、阶段、遵从、翻修）都是合法词，进不了全库禁用表；但它们
出现在「续展」句里就是语义错配：后期指定的续展时点不是项目里程碑，续展
也不是「遵从」或「修葺」。

机理与 P98（上下文触发短语禁用形）同构：只有当**母版同序块含「续展/续期」**
时才查该语同序块的错配形，这样「里程碑」「车站」在同篇其他段落照常合法。

数据在 lexicons 的 phrase-block，用途 `renewal-block-wrong`，
key=`renewal-block-wrong|<语向>`，value=错配形，meta.mode 取
word/regex/substring，meta.correct 给本语正形，meta.family 记缺陷族。
新增语向只补词表，不改判据。
"""
import re

from plugins._lexicon import matcher, phrase_block

RULE = "P186"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

# 判据本身对全部译语生效（触发词在母版侧，任一语向同序块都可能错配）；
# 当前 phrase-block 只有 9 语实证数据：af/ar/el/he/hy/ja/sw/tr/ur。缺数据的
# 语向零命中，不报错——新增语向只补词表。
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-15 G-06 47 语人工全文审核回流：'续展节点' 被 8 个语向译成"
          "『里程碑/流程/修葺』词族（af hernuwingsmylpaal、he אבן דרך、el ορόσημο、"
          "ja 節目、tr kilometre taşı、ar محطات、ur مراحل、sw ufuasi、hy վերանորոգում），"
          "这些词在各自语言其他语境合法，机检此前零覆盖（P84 全库禁用表放不下，"
          "放进去会让讲里程碑/车站/翻修的下一篇整片误报）。本条按 P98 的同构做法："
          "只在母版同序块出现『续展/续期』时，查该语同序块的错配形；数据按语向登记"
          "在 phrase-block 的 renewal-block-wrong 用途，新增语向只补词表不改判据。"
          "定 warning 不定 error：错配形偶尔可作合法近义（如某些语言用『节点』指"
          "期限届满点），warning 让逐语人工终审裁定，不阻断他人稿件。",
}

# 触发词：母版该块必须在讲续展/续期，错配形才判。两个词是同义，收全避免漏触发。
_TRIGGERS = ("续展", "续期")


def _blocks(text):
    return [b.strip() for b in re.split(r"\n\s*\n", text or "") if b.strip()]


def _hits(form, mode, text):
    if not form or not text:
        return []
    if mode == "substring":
        return [form] if form.casefold() in text.casefold() else []
    return [m.group(0) for m in matcher(form, mode).finditer(text)]


def run(view, emit):
    for art in view.articles:
        if "zh" not in art.parsed:
            continue
        table = phrase_block(view, "renewal-block-wrong")
        if not table:
            continue
        base = _blocks(art.body("zh") or "")
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            rows = table.get(lg)
            if not rows:
                continue
            cur = _blocks(art.body(lg) or "")
            for i, zh_block in enumerate(base):
                if not any(t in zh_block for t in _TRIGGERS) or i >= len(cur):
                    continue
                text = cur[i]
                for form, meta in rows:
                    mode = (meta.get("mode") or "word").strip()
                    found = _hits(form, mode, text)
                    if not found:
                        continue
                    correct = (meta.get("correct") or "").strip()
                    family = (meta.get("family") or "").strip()
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块续展句命中语义错配形 %r（%d 处）%s；本语应写 %s"
                         % (i + 1, found[0], len(found),
                            ("，缺陷族：" + family) if family else "",
                            ("%r" % correct) if correct
                            else "（见词表 meta.correct）"))


def review(finding, view):
    """恒等钩子：错配形是否落在续展语义内由逐语人工裁定，判据本身不降级。

    （契约 v2 要求 review 返回 Finding 或 None；返回字符串会被
    `Finding(*rv)` 逐字符展开成几十个位置参数而整体报 C01。）
    """
    return finding