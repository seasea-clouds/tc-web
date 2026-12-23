# -*- coding: utf-8 -*-
"""P125：单块篇幅相对本语中位数异常偏长（补写 / 增层 / 自造叙述的通用筛）

REG357 cs/ko 实证：译者为把过「块长阈值」的启发式闸门，把母版只有一句话的
短条（第五条、第四十一条）扩写成两三句「说明性叙述」，条号、块数、数字锚
全部对齐，机检全绿。P83 只筛压缩方向（块比自身中位数明显偏薄），反方向的
增写此前无人比。

判据与 P83 同一思路、反向取值：不拿译文与中文比绝对长度（各语膨胀率差异
太大），先算**该语全部块的字数比中位数**，再找显著高于自身中位数的单块。
warning 级只筛待回读，不代替人工逐语直读；列表块与 `<!-- original -->`
块不参与（列举项天然长度波动大）。
"""
import re
import statistics

RULE = "P125"
RULES = [RULE]
PHASE = 60
CATEGORY = "parity"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG357 立规（ko 第 5/41 条为凑块长阈值补写叙述、年余多语同病）："
                    "增写与压缩相反——块数、条号、数字锚全对，机器无感，只有逐句回读"
                    "才看得出母版没有的那一层。用「同语向块间相对值」筛出明显偏厚的"
                    "单块，交给人工只回读这几块。绝对比值会被语向膨胀率淹没，故不用。"
                    "v1.1（B-16 回流，2026-12-05）：标题块与图片块排除。母版标题"
                    "「标签返工比重打提单贵」13 字，译文标题 45–76 字属必然，"
                    "比值 350–583% 全语被判 warning（28 条），把体裁差异当成增层。"
                    "排除后仍判正文叙述块的增写，射程不变。"
                    "v1.2（REG427 回流，2026-12-13，电器电子产品 RoHS 合格评定标准过渡公告）："
                    "落款块母版「市场监管总局　工业和信息化部」13 个可见字符、日期块 11 个字符，"
                    "都不含句读，36 语译文被判 546–838%「疑似补写」——机构全称在拉丁/西里尔/"
                    "南亚语必然比中文长 5–8 倍，属体裁性长度差（与 B-16 标题块同族）。"
                    "v1.2 增判 _is_label：可见字符 < 25 且不含任何句读的标签型短块不参与比值判定，"
                    "长条增写（REG357 五条/四十一条型）的射程不变。",
}

_MIN_MASTER = 10      # 母版块太短不参与（比值噪声大）
_MIN_GAP = 20         # 译块比母版多这么多字符才判（避免短块抖动）
_RATIO_CEIL = 2.0     # 高于本语中位比的 2 倍才判
_LIST_RE = re.compile(r"(?<!\d)\d{1,2}[.)．]")


def _is_list(block):
    """列举项块天然比同篇叙述块更短，反向比较同样不参与。"""
    return len(_LIST_RE.findall(block)) >= 3


def _is_markup(block):
    """标题块与图片块不参与比值判定：母版标题往往 10–15 字，译文标题
    天然长 2–5 倍，比值只反映「标题必须短」这一体裁事实，不反映增层。"""
    b = (block or "").strip()
    return b.startswith("#") or b.startswith("![")


_LABEL_PUNCT = re.compile(u"[\u3002\uff01\uff1f\uff1b\uff1a\u3001\uff0c,.!?;:]")


def _is_label(block):
    """落款/日期/标题碎片这类「标签型短块」不参与比值判定：
    REG427 实证——母版落款「市场监管总局　工业和信息化部」13 个可见字符、
    日期「2025 年 11 月 18 日」11 个字符，两者都不含句读；机构全称在拉丁/
    西里尔/南亚语里必然长 5–8 倍，比值只反映「标签必须短」这一体裁事实。"""
    b = (block or "").strip()
    return _chars(b) < 25 and not _LABEL_PUNCT.search(b)


def _chars(s):
    return len("".join((s or "").split()))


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
            ratios = []
            for i, mb in enumerate(base):
                mlen = _chars(mb)
                if (mlen >= _MIN_MASTER and i < len(cur)
                        and not _is_list(mb) and not _is_markup(mb)
                        and not _is_label(mb)
                        and "<!-- original -->" not in mb):
                    ratios.append(_chars(cur[i]) / float(mlen))
            if len(ratios) < 3:
                continue
            med = statistics.median(ratios)
            for i, mb in enumerate(base):
                mlen = _chars(mb)
                clen = _chars(cur[i]) if i < len(cur) else 0
                if (mlen < _MIN_MASTER or clen - mlen < _MIN_GAP
                        or _is_list(mb) or _is_markup(mb) or _is_label(mb)
                        or "<!-- original -->" in mb):
                    continue
                if clen / float(mlen) > med * _RATIO_CEIL:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块篇幅为母版 %d%%，高于本语中位比 %.0f%% 的 %.0f 倍"
                         "（疑似补写/增层，须逐句回读母版是否有对应句）"
                         % (i + 1, round(100.0 * clen / mlen),
                            round(100.0 * med), _RATIO_CEIL))


