# -*- coding: utf-8 -*-
"""P192：母版含「蜂产品」的块，译语不得窄化为「蜂蜜产品/蜂蜜制品」。

F-07（蜂产品在华注册，2026-12-13）终审实测：11 语把「蜂产品」（含蜂蜜、
蜂花粉、蜂王浆、蜂胶）译成「蜂蜜产品」，语义从四类收窄到一类，而全篇术语
自洽、数字锚与块结构全绿，机检零覆盖。

2026-12-16 维护者线全库反证（tmp/REG440-wb/probe_bee_narrow.py）：
zh 母版含「蜂产品」5 篇，正形 150 处、窄化形仅 4 处，4 处全为真缺陷
（tr bal ürünleri / hi शहद उत्पाद / az bal məhsulları 在母版锚块，
ko 꿀 제품 待复核），零合法用例误伤。判据可安全落地。

判据口径：
  * 仅 term-zh/蜂产品 已登记正形的 11 语（hi/bn/ne/si/ta/tr/az/he/ur/ja/ko）；
  * 母版块含「蜂产品」才生效，其余块不判（避免误伤真正的蜂蜜制品表述）；
  * 译语同序号块含正形词干 → 放行；不含正形且命中本语蜂蜜窄化形 → warning；
  * 正形唯一真源＝glossary term-zh/蜂产品，不自造词表。
"""
import re

RULE = "P192"
RULES = [RULE]
PHASE = 62
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "warning"

COVERAGE = {
    "langs": ["hi", "bn", "ne", "si", "ta", "tr", "az", "he", "ur", "ja", "ko"],
    "zones": ["body"],
}

# term-zh/蜂产品 正形词干（唯一真源；词表行 target）。
# 取词干（去屈折尾）以覆盖格/数变化；与 glossary 登记值一一对应。
_CORRECT = {
    "hi": "मधुमक्खी", "bn": "মৌমাছি", "ne": "मौरी", "si": "මී මැසි",
    "ta": "தேனீ", "tr": "arı ürünleri", "az": "arı məhsulları",
    "he": "דבורים", "ur": "مکھی کی مصنوعات", "ja": "蜂産品", "ko": "양봉산물",
}

# 窄化形（蜂蜜产品/蜂蜜制品）——全库反证过的真缺陷形 + 常见屈折变体。
_NARROW = {
    "hi": ["शहद उत्पाद", "मधु उत्पाद", "शहद के उत्पाद"],
    "bn": ["মধু পণ্য", "হানি পণ্য"],
    "ne": ["मह उत्पादन", "मौरी मह"],
    "si": ["මී පැණි නිෂ්පාදන"],
    "ta": ["தேன் தயாரிப்பு"],
    "tr": ["bal ürünleri", "bal ürünü"],
    "az": ["bal məhsulları", "bal məhsulu"],
    "he": ["מוצרי דבש"],
    "ur": ["شہد کی مصنوعات"],
    "ja": ["蜂蜜製品", "はちみつ製品"],
    "ko": ["꿀 제품", "꿀제품"],
}

RATIONALE = {
    RULE: "F-07（2026-12-13）终审：11 语把「蜂产品」（蜂蜜+蜂花粉+蜂王浆+蜂胶）"
          "译成「蜂蜜产品」，语义窄化，机检全绿。2026-12-16 全库反证：5 篇母版"
          "含蜂产品，正形 150、窄化 4 处全真缺陷、零误伤。按「母版块含蜂产品 + "
          "译语同块缺正形词干且含蜂蜜窄化形」判 warning；正形唯一真源＝"
          "term-zh/蜂产品（v3948，11 语）。APPLIES_TO 仅这 11 语，其余语向"
          "无正形登记，判据不启用，避免误报。",
}


def _blocks(art, lg):
    try:
        return art.blocks(lg)
    except Exception:                                       # noqa: BLE001
        return [b for b in re.split(r"\n\s*\n", art.body(lg) or "") if b.strip()]


def _ctx(block, kw, width=24):
    k = block.find(kw)
    if k < 0:
        k = 0
    return block[max(0, k - width):min(len(block), k + len(kw) + width)].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        mbody = getattr(art, "master_body", "") or ""
        if master != "zh" or "蜂产品" not in mbody:
            continue
        mblocks = _blocks(art, "zh")
        for lg in COVERAGE["langs"]:
            correct = _CORRECT.get(lg)
            narrow = _NARROW.get(lg, [])
            if not correct or not narrow:
                continue
            tblocks = _blocks(art, lg)
            for i, mb in enumerate(mblocks):
                if "蜂产品" not in mb or i >= len(tblocks):
                    continue
                tb = tblocks[i]
                if correct in tb:
                    continue                                  # 正形在场
                for nf in narrow:
                    if nf in tb:
                        emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                             "第 %d 块母版「蜂产品」被译成「%s」（蜂蜜窄化，"
                             "丢失蜂花粉/蜂王浆/蜂胶义），应改本语正形「%s」：…%s…"
                             % (i + 1, nf, correct, _ctx(tb, nf)))
                        break
