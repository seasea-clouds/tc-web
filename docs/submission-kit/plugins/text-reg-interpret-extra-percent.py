# -*- coding: utf-8 -*-
"""R44：法规解读段不得凭空多出母版解读段没有的百分比

REG327（商务部《货物进口许可证管理办法》）实证：任务书数字锚把官方第18条
「溢装数量不得超过 5%」误写进解读段出稿规格，前 35 语忠实照写，在解读段
b03 补出「bulk goods may exceed … 5%」一句；母版解读段根本无此数、无此事实。
R21 只管长度、P36/P77 只管母版数字**丢失**，W02 只管段长，三道全绿；
只有逐语回读 zh 母版才发现解读段多了官方条文的事实。

口径：
  * 只看 marker（`<!-- original -->`）之前的解读段；
  * 母版解读段全文没有 `%`／`％`／`percent` 字样时，任一译语解读段出现
    百分比即 warning（可能是把官方条文事实搬进解读）；
  * 母版解读段本身含百分比时本条不判（避免误伤确有百分比的解读）；
  * 块数与母版不一致时跳过；只作用于法规。
"""
import re

RULE = "R44"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG327 逐语审计实证：母版解读段只讲一证一关/有效期/延期/骗领处罚，"
          "无百分比；35 语解读段 b03 却多出「bulk goods may exceed … 5%」——"
          "源头是任务书数字锚误把官方第18条 5% 写进解读段规格。R21 管长度、"
          "P36/P77 管母版数字丢失、P43 管词形，均看不见「解读段多出母版没有的"
          "百分比」这一方向。通用化为：母版解读段无百分比而译语解读段有即提示"
          "回读，不替代表述判定，档位 warning。",
    RULE + "/v2": "REG440 回流：母版解读段用汉字数词「万分之五」（=0.05%），"
                  "译语忠实写 0.05% 却被本条按「母版无 % 而译语有」报 warning，"
                  "全库解读段同类命中 9 处（万分之五、百分之二/一/三十）。"
                  "v2 母版侧识别汉字数词 万分之N/千分之N/百分之N，视同母版自带百分比放行；"
                  "译语仍是 ASCII/文字百分比时不再误报。真增写（母版无任何百分比信号）"
                  "射程不变。",
}

_MARKER = "<!-- original -->"
_PCT_RE = re.compile(r"(?:\d| thousand | percent|procent|por ciento|pour cent|"
                     r"per cent|von hundert|percento|prozent|процент|پورسنت|"
                     r"सत प्रतिशत|précents|prosent|prosenttia)", re.I)
# 母版汉字数词百分比：万分之N / 千分之N / 百分之N（REG440 万分之五 = 0.05%，
# REG215/32/37/39 百分之二/一，REG321 百分之三十）。译语用阿拉伯数字 + % 属
# 忠实换算，不得因母版无 ASCII % 而报「解读段多出母版没有的百分比」。
_CN_PCT_RE = re.compile(r"[万千百]分之[一二三四五六七八九十百千万零〇0-9]+")


def _interpret(text):
    head = (text or "").split(_MARKER, 1)[0]
    return [b.strip() for b in head.split("\n\n") if b.strip()]


def _master_has_pct(mblocks):
    """母版解读段是否出现百分比信号（含汉字数词 万分之N/千分之N/百分之N）。"""
    for b in mblocks:
        if "%" in b or "％" in b:
            return True
        if re.search(r"percent|процент|pour cent|por ciento", b, re.I):
            return True
        if _CN_PCT_RE.search(b):
            return True
    return False


def _target_pct(block):
    if "%" in block or "％" in block:
        return True
    return bool(re.search(r"percent|procent|prozent|процент|por ciento|"
                          r"pour cent|per cent|prosent|prosenttia| самым",
                          block, re.I))


def evaluate(mblocks, tblocks):
    """纯函数：返回 [(块号, 明细)]；供自检臂直测。"""
    findings = []
    if not mblocks or len(tblocks) != len(mblocks):
        return findings
    if _master_has_pct(mblocks):
        return findings
    for i, tb in enumerate(tblocks):
        if _target_pct(tb):
            findings.append((i, "解读段第%d块出现母版解读段没有的百分比：%s"
                             % (i + 1, (tb or "").strip()[:90])))
    return findings


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml or ml not in art.parsed:
            continue
        mblocks = _interpret(art.body(ml))
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            for idx, detail in evaluate(mblocks, _interpret(art.body(lg))):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)


