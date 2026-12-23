# -*- coding: utf-8 -*-
"""P150：中文概念在译语被替换为相邻概念（近义概念替换）

REG398（市场监管总局 国家卫生健康委 2026 年第 38 号公告，酚丁（酚汀）类、
比沙可啶类纳入食品中可能添加的非食用物质名录，2026-12-09）逐语终审实证：
母版解读段「宣称减肥、排毒、**排油**」里的「排油」在 25 个语向被译成
「燃烧脂肪 / 消耗脂肪」义，污染源是 en 基准稿写成 `fat-burning`，其余语向
据此推导整片继承。语义从「油脂排出体外」偏到「脂肪被代谢」，与减肥类食品
广告里的「排油」不是一回事。

机检全绿：用词合法、语法正确、块数不变、数字锚齐全，P36（数字锚）不看
语义，P37（术语/币种）只覆盖登记术语，P107 只比同篇近形异写，
**没有任何判据比较「同一中文概念在译语是否被换成相邻概念」**。
这类错误除逐语人工读之外没有出口。

口径：
  * 射程：regulation / insight 正文，逐块与 zh 母版同序对齐；
  * 触发：zh 同块出现概念锚词（如「排油」），译语同块出现该语「相邻概念」
    词干（如 en `fat-burn`/`burn fat`），且不属于该概念允许词干集合；
  * 命中报 warning，逐语逐块一条，附概念与命中词干；
  * 只收「中文锚词 → 各语相邻概念」已实证的词对，不整类放行；
    未登记语向不判。

定级 warning：语义等值最终由人工裁定（原文可能同时出现「燃烧」语境），
判据只负责把「概念被换掉」的块摆到审核面前，不阻断交付。

扩展位：`_CONCEPTS` 追加词对即可覆盖其它概念（备案≠批准、查验≠检验、
留存≠规定、宣称≠证明），新词对必须先跑存量探针确认误报面再入库。
"""
import re

RULE = "P150"
RULES = [RULE]
PHASE = 70
CATEGORY = "text"
APPLIES_TO = ["regulation", "insight"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-09 REG398 逐语终审回流：「排油」在 25 个语向被译成"
          "「燃烧/消耗脂肪」（污染源 en 基准稿 `fat-burning`），机检 0 error。"
          "既有判据只比数字锚、登记术语与同篇近形异写，没有「中文概念 → "
          "译语相邻概念」的比对面。本条按「zh 块含锚词 + 译语块含相邻概念"
          "词干」命中，报 warning 供终审裁定。",
}

_CONCEPTS = [
    {
        "name": "排油（油脂排出，不是燃烧脂肪）",
        "zh": ("排油",),
        "forbid": {
            "en": ("fat-burn", "fat burn", "burn fat", "burning fat", "combust"),
            "de": ("fettverbrenn",),
            "fr": ("brûle-graisse", "brûlage de graisse", "brûler les graisses",
                   "combustion des graisses"),
            "es": ("quemagrasa", "quema de grasa", "quemar grasa"),
            "pt": ("queima de gordura", "queimar gordura", "queimador de gordura"),
            "it": ("brucia grassi", "combustione dei grassi"),
            "nl": ("vetverbrand", "verbranding van vet"),
            "pl": ("spalanie tłuszczu", "spalania tłuszczu"),
            "cs": ("spalování tuku", "spalování tuků"),
            "sk": ("spaľovanie tuku", "spaľovanie tukov"),
            "sl": ("izgorevanje maščob", "izgorevanje maščobe"),
            "hr": ("sagorijevanje masti", "izgaranje masti"),
            "sr": ("сагоревање масти", "сагоревање масти"),
            "ro": ("arderea grăsimilor", "ardere de grăsimi"),
            "hu": ("zsírégetés", "zsírégető"),
            "el": ("καύση λίπους", "καύση λιπών"),
            "bg": ("изгаряне на мазнини", "изгаряне на тлъстини"),
            "ru": ("сжигание жира", "сжигание жиров"),
            "uk": ("спалювання жиру", "спалювання жирів"),
            "be": ("спальванне тлушчу", "спальванне тлушча"),
            "tr": ("yağ yak",),
            "az": ("yağ yandır",),
            "sq": ("djegie e yndyr", "djegja e yndyr"),
            "ca": ("crema de greix", "cremar greix"),
            "da": ("fedtforbrænd",),
            "no": ("fettforbrenn",),
            "sv": ("fettförbränn",),
            "fi": ("rasvanpoltto", "polttaa rasvaa"),
            "id": ("pembakaran lemak", "bakar lemak"),
            "ms": ("pembakaran lemak", "bakar lemak"),
            "sw": ("kuchoma mafuta", "uchomaji wa mafuta"),
            "vi": ("đốt cháy mỡ", "đốt mỡ", "đốt cháy chất béo"),
            "th": ("เผาผลาญไขมัน",),
            "ja": ("脂肪燃焼", "脂肪を燃焼"),
            "ko": ("지방 연소", "지방을 연소"),
            "ar": ("حرق الدهون", "حرق الشحوم"),
            "he": ("שריפת שומן", "שריפת שומנים"),
            "fa": ("سوزاندن چربی", "چربی‌سوزی", "چربی‌سوز", "چربی سوزی"),
            "ur": ("چربی جلانا", "چربی جلانے"),
            "hi": ("वसा जलाना", "फैट बर्न", "वसा जलाने"),
            "bn": ("চর্বি পোড়ানো", "ফ্যাট বার্ন"),
            "ta": ("கொழுப்பு எரிப்பு", "கொழுப்பை எரிக்க"),
            "ne": ("बोसो जलाउने", "फ्याट बर्न"),
            "si": ("මේද දහනය",),
            "ka": ("ცხიმის წვა",),
            "hy": ("ճարպի այրում", "ճարպ այրել"),
        },
    },
]

_CJK = set(["zh", "ja", "ko"])


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip()) if b.strip()]


def run(view, emit):
    for art in view.articles:
        if not art.langs or "zh" not in art.langs:
            continue
        zh_blocks = _blocks(art.body("zh"))
        if not zh_blocks:
            continue
        for lang in art.langs:
            if lang == "zh":
                continue
            blocks = _blocks(art.body(lang))
            if not blocks:
                continue
            low = [b.casefold() for b in blocks]
            for concept in _CONCEPTS:
                stems = concept["forbid"].get(lang) or ()
                if not stems:
                    continue
                for i, zblk in enumerate(zh_blocks):
                    if i >= len(blocks):
                        break
                    if not any(a in zblk for a in concept["zh"]):
                        continue
                    hit = [s for s in stems if s.casefold() in low[i]]
                    if not hit:
                        continue
                    emit(RULE, SEVERITY, "%s/%s" % (lang, art.slug),
                         "第 %d 块 zh 母版讲「%s」，译语写成本语「燃烧/消耗」义（%s），"
                         "疑似把「排出」换成相邻概念，请回读确认"
                         % (i + 1, "/".join(concept["zh"]), hit[0]))
