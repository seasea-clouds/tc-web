# -*- coding: utf-8 -*-
"""P156：母版「轻则…重则…」的分级结构不得被压平成「有时…有时…」

母版用分档句式说明后果轻重（轻则补料、重则整批退运），译语若改用同一个
频率副词重复两遍（soms … soms / sometimes … sometimes / சில நேரங்களில் …
சில நேரங்களில்），读者读到的是「概率两种」，不是「程度两档」——法律与
关务文案里这两件事完全不同：前者是说有时这样有时那样，后者是说后果有轻重。

D-08（《灰皮与浸酸皮进境》，2026-12-11）实测：af 写「soms is bykomende
materiaal nodig en soms word die hele besending teruggestuur」、ta 写
「சில நேரங்களில் … சில நேரங்களில் …」，级差整段丢失；块数、数字、标点
全绿，机检 0 报，靠直读抓出。

## 判据口径
只在母版该块同时含「轻则」与「重则」时生效；取译语同序号块，统计该语
频率副词（有时/parfois/soms/…）出现次数 ≥2 → warning，报块号与命中词。
频率副词表按语向登记在本文件内，一次实证、逐语可扩。
"""
import re

RULE = "P156"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "D-08（2026-12-11）回流：母版「轻则补料、重则整批退运」是后果分档，"
          "af 译成「soms … soms …」、ta 译成「சில நேரங்களில் … சில நேரங்களில் …」，"
          "把程度差异读成概率差异。块数、数字锚、标点、术语都在，机检 0 报，"
          "只有逐语直读才看得出。本条按「母版同块含轻则+重则 → 译语同序号块频率"
          "副词出现 ≥2 次」判 warning：同一频率副词在分档句里重复出现，正是压平"
          "的机器可见特征；母版没有轻则/重则时整条不判，避免把正常概率陈述判红。",
}

_MASTER = re.compile(r"轻则")
_MASTER2 = re.compile(r"重则")

# 语向 → 频率副词（「有时」义）
_ADV = {
    "en": ["sometimes", "at times", "now and then"],
    "zh": ["有时", "有的时候"],
    "ca": ["de vegades", "a vegades"],
    "es": ["a veces", "en ocasiones"],
    "fr": ["parfois", "quelquefois"],
    "pt": ["às vezes", "por vezes"],
    "it": ["a volte", "talvolta"],
    "de": ["manchmal", "zuweilen"],
    "nl": ["soms", "soms weleens"],
    "af": ["soms", "partykeer"],
    "da": ["nogle gange", "undertiden"],
    "sv": ["ibland", "stundom"],
    "no": ["noen ganger", "iblant"],
    "fi": ["joskus"],
    "pl": ["czasem", "niekiedy"],
    "cs": ["někdy"],
    "sk": ["niekedy"],
    "sl": ["včasih"],
    "hr": ["ponekad", "katkad"],
    "sr": ["некада", "понекад"],
    "bg": ["понякога"],
    "ro": ["uneori", "câteodată"],
    "hu": ["néha", "olykor"],
    "el": ["μερικές φορές", "κάποιες φορές"],
    "ru": ["иногда", "порой"],
    "uk": ["іноді", "подеколи"],
    "be": ["часам", "іншы раз"],
    "tr": ["bazen", "kâh"],
    "az": ["bəzən", "hərdən"],
    "ka": ["ზოგჯერ"],
    "hy": ["երբեմն"],
    "he": ["לפעמים", "לעתים"],
    "ar": ["أحيانًا", "بعض الأحيان"],
    "fa": ["گاهی", "بعضی وقت‌ها"],
    "ur": ["کبھی", "بعض اوقات"],
    "hi": ["कभी-कभी", "कई बार"],
    "bn": ["মাঝে মাঝে", "কখনো কখনো"],
    "ne": ["कहिलेकाहीँ", "कहिले"],
    "si": ["සමහර විට"],
    "ta": ["சில நேரங்களில்", "சில சமயங்களில்"],
    "th": ["บางครั้ง"],
    "vi": ["đôi khi", "có khi"],
    "id": ["kadang", "terkadang"],
    "ms": ["kadang-kadang", "kadangkala"],
    "sw": ["wakati mwingine", "mara nyingine"],
    "ja": ["時々", "ときどき"],
    "ko": ["때때로", "가끔"],
}

_PAT = {lg: re.compile("|".join(re.escape(w) for w in ws), re.I)
        for lg, ws in _ADV.items()}


def _blocks(art, lg):
    try:
        return art.blocks(lg)
    except Exception:                                       # noqa: BLE001
        return [b for b in re.split(r"\n\s*\n", art.body(lg) or "") if b.strip()]


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        mbody = getattr(art, "master_body", "") or ""
        if not master or not mbody:
            continue
        mblocks = _blocks(art, master)
        tier = [i for i, b in enumerate(mblocks)
                if _MASTER.search(b) and _MASTER2.search(b)]
        if not tier:
            continue
        for lg in art.langs:
            if lg == master:
                continue
            pat = _PAT.get(lg)
            if pat is None:
                continue
            tblocks = _blocks(art, lg)
            hits = []
            for i in tier:
                if i >= len(tblocks):
                    continue
                found = pat.findall(tblocks[i])
                if len(found) >= 2:
                    hits.append((i + 1, "、".join(found[:3])))
            if not hits:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "母版为「轻则…重则…」分档句，译文用同一频率副词重复 %s，"
                 "级差被压平成概率：第%s块——请按「轻则…重则…」两档重写"
                 % ("、".join("第%d块「%s」" % (b, s) for b, s in hits),
                    "、".join(str(b) for b, _s in hits)))
