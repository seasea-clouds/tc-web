# -*- coding: utf-8 -*-
"""P176：段内相邻句近重复（合并块把同一段语义写两遍）

E-11 回流（2026-12-12）实证：末块由母版 p7 与 p8 合并成一段后，41 个语向把
p8 收尾语义写了两遍（仅 "both packs" / "inner and outer" 微差），40 语
difflib ≥0.89 命中；机检 0 error / 0 warning——P114 只判相邻**整段**复制，
段内重复没有任何判据覆盖。合并块是洞察线固定动作（末块含 CTA），「p8 收尾
＋CTA」每篇都会遇到。

判定（两段式，E-11 探针标定）：
  - 同块相邻句、两句可见字符各 ≥50（去空白）；
  - **预筛**：5-gram Jaccard ≥0.75（单阈值直接判会在全库命中 231/12779
    文件，含合法的并列句式，噪声过大）；
  - **确认**：difflib.SequenceMatcher ≥0.88（Jaccard 预筛后在 847 文件
    抽样中 0 命中，双闸合并后逼近零误伤）。
两闸同时命中 → warning（合并块改写属改稿义务，但存在合法的排比/呼应变体，
交人工裁定，不升 error）。

句切分按终止符（。！？…；；।۔։؛ 与西文 .!? 后接空白）；小数/缩写点后
无空白不切，产生的短碎片被 ≥50 门槛自然过滤。句对只在**同一行内**比较
（全库探针 22,677 文件实测：行间比较唯一命中族是 O9 的并列列表项 18 处
假阳，收窄行内后归零）。th 依赖空格分句，本语极少用终止符，召回受限不
误报（E-11 同口径，另扫交人工）。
"""
import difflib
import re

RULE = "P176"
RULES = [RULE]
PHASE = 70
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "E-11 回流（2026-12-12）：末块合并后 41 语把 p8 收尾语义写两遍"
          "（40 语 difflib ≥0.89），机检全绿——P114 只判相邻整段复制，"
          "段内重复无面。两段式判定（5-gram Jaccard ≥0.75 预筛 ＋ difflib"
          " ≥0.88 确认）为 E-11 探针标定：Jaccard 单阈值全库命中 231/12779"
          " 文件（合法并列句式），预筛后确认档在 847 文件抽样中 0 命中。"
          "全库探针（22,677 文件）：行间比较仅命中 O9 并列列表项一族 18 处"
          "假阳，收窄为行内相邻句后 0 命中。"
          "warning 级：排比/呼应变体属合法修辞，交人工裁定不升 error。",
}

_MIN_VISIBLE = 50
_NGRAM = 5
_JACCARD = 0.75
_RATIO = 0.88

# 句终止符：CJK/南亚/阿拉伯系单字符终止后任意空白；西文 .!? 须后接空白或行尾
#（小数 3.5、缩写 čl. 30 的点后紧跟非空白，不切）
# 枚举/附件块：相邻项是不同公文名或并列条件，模板化长句高度相似属合法；
# REG436 全库探针 81/81 命中均为并列项假阳（另 138 条非枚举命中保留）。
_ENUM = re.compile(r"(?:^|\s)(?:[1-9][.)]|[（(][一二三四五六七八九十1-9][)）])\s")

_SENT_SPLIT = re.compile(
    r"(?<=[。！？…；;।۔։؛])\s*|(?<=[.!?])(?=\s+|$)|(?<=[．。])\s*")
_WS = re.compile(r"\s+")


def _line_sentences(block):
    """(行号, [句…])：句对只在同一行内比较。

    探针修正（2026-12-13，O9 全库探针 18/18 假阳）：并列列表项
    （`-Yiwu, Zhejiang, …` vs `-Hangzhou, Zhejiang, …`）各占一行、
    同属一个块，跨行相邻比较会把合法排比列表当成相邻句复写；收窄为
    **行内**相邻句后该族归零（列表项各自成句不成对），E-11 的合并段
    是单行段落，行内覆盖不受影响。
    """
    for li, line in enumerate((block or "").split("\n")):
        sents = [raw for raw in _SENT_SPLIT.split(line) if raw]
        if sents:
            yield li, sents


def _visible(s):
    return _WS.sub("", s)


def _grams(v, n=_NGRAM):
    if len(v) < n:
        return set()
    return set(v[i:i + n] for i in range(len(v) - n + 1))


def _pair_hit(a, b):
    va, vb = _visible(a), _visible(b)
    if len(va) < _MIN_VISIBLE or len(vb) < _MIN_VISIBLE:
        return False, 0.0, 0.0
    ga, gb = _grams(va), _grams(vb)
    if not ga or not gb:
        return False, 0.0, 0.0
    j = len(ga & gb) / float(len(ga | gb))
    if j < _JACCARD:
        return False, j, 0.0
    r = difflib.SequenceMatcher(None, va, vb).ratio()
    return r >= _RATIO, j, r


def _short(s, n=24):
    v = _visible(s)
    return v if len(v) <= n else v[:n] + "…"


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            for bi, block in enumerate(art.blocks(lg)):
                if len(_ENUM.findall(block or "")) >= 2:
                    continue
                for li, sents in _line_sentences(block):
                    for i in range(len(sents) - 1):
                        hit, j, r = _pair_hit(sents[i], sents[i + 1])
                        if not hit:
                            continue
                        emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                             "第 %d 块相邻句近重复（5-gram Jaccard %.2f、"
                             "difflib %.2f）：「%s」与「%s」——同块内把同一段"
                             "语义写了两遍，删一句或改写为互补表述"
                             % (bi + 1, j, r,
                                _short(sents[i]), _short(sents[i + 1])))
                        break               # 每行只报首条，防刷屏，防刷屏
