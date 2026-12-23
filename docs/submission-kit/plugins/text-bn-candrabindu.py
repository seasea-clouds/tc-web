# -*- coding: utf-8 -*-
"""P38：孟加拉文不得出现「裸辅音 + CANDRABINDU」码位形状

ঁ(U+0981) 只能跟在元音/元音符号之后；紧贴裸辅音是**不成立**的形状，几乎总是
把元音符号（如 U+09C1）批量替换打错码位。该形状也可能是合法词（辅音带固有
元音，如 বঁধু），因此档位 warning 交孟加拉语审校复核，不自动替换。

## REG321 回流：合法数字词表（judge-forms `P38|allow|bn`）

bn 序数词族的**唯一**正字就是「প + CANDRABINDU」：পঁচিশ（25）、
পঁয়ত্রিশ（35）、পঁয়তাল্লিশ（45）——P38 按「疑似码位打错」报 warning 后，
作者改写成孟加拉数字 ২৫ 会撞 P112（全篇 ASCII 数字时本语数字占比 <25%
判 error），形成两条判据的双向封堵（REG321 实录）。现按词表解封：
  - 命中 `P38|allow|bn` 词表的词形**静默**（合法，无需处置）；
  - 词表外形状仍报 warning，文案指明两条出路：①确为合法词→反馈维护者
    补词表；②确为码位错→按本语正字改写。
  - 不要把词表外形状改写成孟加拉数字——那会从 P38 跳进 P112 的同篇
    数字体例混用（两判据口径互引，见 P112 docstring）。
"""
from plugins import _lexicon
from plugins._health import _bn_chandrabindu_hits, _fmt_p38

RULE = "P38"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": ["bn"], "zones": ['body']}

RATIONALE = {
    RULE: "v1.37 实测：某语孟加拉文把「শর্ত」（条件）里的 U+09C1 批量替换成 "
                    "U+0981，得到 শঁর্ত 一类不成立的码位形状，读者看不出错在哪、只"
                    "觉得「字长得怪」。只管 Bengali 区段：同一形状在 Devanagari 里合法"
                    "（ne 后置词 सँग、hi महँगा），实测扩到 hi/ne 会误伤 29 处，因此"
                    "射程锁在 bn。扫 body 而不是剥链接后的 bare——alt 也是对外文案。"
                    "REG321 回流：bn 序数词族（পঁচিশ 等）正字含裸辅音+CANDRABINDU，"
                    "命中 judge-forms `P38|allow|bn` 词表即静默，避免与 P112 双向封堵。",
}


def run(view, emit):
    J = _lexicon.bind_judge(view, RULE)
    allow = J.judge("allow").get("bn", [])
    for art in view.articles:
        for lg in ("bn",):
            if lg not in art.parsed:
                continue
            hits = _bn_chandrabindu_hits(art.body(lg) or "", allow=allow)
            if hits:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "孟加拉文 CANDRABINDU(U+0981) 紧跟裸辅音字母，疑似批量替换打错"
                     "码位；若确为合法数字词（如 পঁচিশ），反馈维护者补 P38|allow|bn "
                     "词表，不要改写成孟加拉数字（会触发 P112 同篇体例混用）；"
                     "若确为码位错请按本语正字改写: " + _fmt_p38(hits))


