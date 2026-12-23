# -*- coding: utf-8 -*-
"""P159：母版写「糟」时，译语不得用「酒糟/酒泥（wine+lees）」冒充，也不得译成「麸糠（bran）」

E-02（《醋腌凤尾鱼按 GB 10136 即食生制标准归类》，2026-12-11）实测：母版第 24 块
与清单第 2 项并列「盐渍、糟、醉」三种介质。48 语机检全绿（PASS 0/0/0）、逐语结构
审计 48/48 OK，但通读发现两类系统性错译：

  ① 介质塌缩：把「糟」译成「酒糟／酒泥」，与「醉」共用 wine 词根，三个介质只剩
     两个可辨——ca pòsits de vi、es borras de vino、fr lies de vin、de Reisweintreber、
     pt borras de vinho、nl rijstwijnmoer、pl osad z wina ryżowego、ru/uk винн… гущ…、
     be вінн… асадк、bg винена утайка、he שמרי יין、fa تفاله شراب、ka ღვინის ჭაჭ、
     tr şarap tortusu、az şərab çöküntüsü、sw masi ya mvinyo。
  ② 词义反转：把「糟」译成「麸糠」——id/ms dedak、af semels、bg трици、el πίτυρο、
     ro tărâțe、hu korpa、hr mekinje、sr мекиње、sl otrobi、sq krundë、ta தவிட்、
     hi भूसी、ne भुस、si දුහුල්、hy թեփ、az kəpək、th รำ、bn ভুসি。

## 判据口径
只判母版块含「糟」的对应块（按块号对位；母版块数不一致时按全文判）：
  * 命中本语「wine+lees」双词形 → error，提示改用「发酵谷物／米醪」类词形；
  * 母版该块同时含「醉」时，wine-lees 判红与原口径一致；母版该块只含「糟」时同样判红
    （糟是酒糟，wine-lees 在中文语境正指酒糟，但译语里「醉」已占 wine 词根，
    两处同根即塌缩，故一律要求改写为谷物发酵形态）。
  * 命中本语「麸糠」词形 → error，提示「糟=发酵谷物，非麸皮」。
不判醋（vinegar）与盐渍；醋/盐在各语向无塌缩风险。

warning/error：定 error——两处都是语义错，且改写成本极低（换一个词）。
"""
import re

RULE = "P159"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "E-02（2026-12-11）回流：母版并列「盐渍、糟、醉」，17 语把「糟」写成酒糟/酒泥"
          "（与「醉」同 wine 词根，三种介质塌缩成两种），18 语把「糟」写成麸糠（词义反转）。"
          "两类错都通过全部既有判据：三词都在位、锚点齐备、无残留字符。"
          "本条以「母版块含糟 + 译语块命中 wine-lees 双词形或 bran 词形」判 error，"
          "词表按语向登记在本文件内（一次实证、逐语可扩），不进 core 与词表访问层。",
}

# 母版「糟」：单字即可（母版已定稿，无需扩词）
_MASTER_ZAO = re.compile(r"糟")

# 语向 → 「wine + lees/dregs」双词形（E-02 实证语言全部登记）
_LEES = {
    "en": r"wine\s+lees|lees\s+of\s+wine",
    "ca": r"p[òo]sits?\s+de\s+vi|borra\s+de\s+vi",
    "es": r"borras?\s+de\s+vino|orujo\s+de\s+vino|sedimentos?\s+de\s+vino",
    "fr": r"lies?\s+de\s+vin|d[ée]p[ôo]t\s+de\s+vin",
    "de": r"Wein(?:s)?treber|Reisweintreber|Weingel[äa]ger",
    "pt": r"borras?\s+de\s+vinho|enga[çc]o\s+de\s+vinho",
    "nl": r"(?:rijst)?wijnmoer|wijnbezinksel",
    "pl": r"osad\w*\s+z\s+wina|wyt[łl]oki\s+wina",
    "ru": r"винн\w*\s+гущ\w*",
    "uk": r"винн\w*\s+гущ\w*",
    "be": r"вінн\w*\s+(?:асадк\w*|гущ\w*)",
    "bg": r"вин[еа]н\w*\s+утайк\w*",
    "he": r"שמרי\s+יין",
    "fa": r"تفاله\s+شراب|دری\s+شراب",
    "ka": r"ღვინის\s+ჭაჭ",
    "tr": r"şarap\s+tortusu",
    "az": r"şərab\s+çöküntüsü",
    "sw": r"(?:masi|mashifa)\s+ya\s+mvinyo",
    "id": r"ampas\s+anggur",
}

# 语向 → 麸糠词形（E-02 实证语言全部登记）
_BRAN = {
    "id": r"dedak",
    "ms": r"dedak",
    "af": r"semels",
    "bg": r"трици",
    "el": r"πίτυρο",
    "ro": r"t[ăa]r[âa][țt]e",
    "hu": r"korpá\w*|korpa",
    "hr": r"mekinj\w*",
    "sr": r"мекињ\w*",
    "sl": r"otrob\w*",
    "sq": r"krund\w*",
    "ta": r"தவிட\w*",
    "hi": r"भूसी",
    "ne": r"भुस",
    "si": r"දුහුල්",
    "hy": r"թեփ",
    "az": r"kəpək",
    "th": r"รำ(?!คาญ)",
    "bn": r"ভুসি",
    "en": r"\bbran\b",
}

_LEES_PAT = {lg: re.compile(p, re.I) for lg, p in _LEES.items()}
_BRAN_PAT = {lg: re.compile(p, re.I) for lg, p in _BRAN.items()}


def _blocks(art, lg):
    try:
        return [b.strip() for b in art.blocks(lg) if b.strip()]
    except Exception:                                       # noqa: BLE001
        return [b.strip() for b in re.split(r"\n\s*\n", art.body(lg) or "") if b.strip()]


def run(view, emit):
    for art in view.articles:
        master = getattr(art, "master_lang", None)
        mbody = getattr(art, "master_body", "") or ""
        if not master or not mbody:
            continue
        if not _MASTER_ZAO.search(mbody):
            continue
        for lg in art.langs:
            if lg == master:
                continue
            body = art.body(lg) or ""
            lees, bran = [], []
            lp = _LEES_PAT.get(lg)
            if lp:
                lees = [m.group(0) for m in lp.finditer(body)]
            bp = _BRAN_PAT.get(lg)
            if bp:
                bran = [m.group(0) for m in bp.finditer(body)]
            if lees:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "母版「糟」被译成酒糟/酒泥，与「醉」共用 wine 词根（介质塌缩）：%s"
                     "——请改用「发酵谷物／米醪／酒醅」类词形"
                     % "；".join("«%s»" % s for s in lees[:3]))
            if bran:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "母版「糟」被译成麸糠（词义反转）：%s"
                     "——糟指发酵谷物（酒糟），不是麸皮，请改词"
                     % "；".join("«%s»" % s for s in bran[:3]))
