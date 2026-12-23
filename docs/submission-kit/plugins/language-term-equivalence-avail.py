# -*- coding: utf-8 -*-
"""P124：药学术语「生物等效性」被译成本语「生物利用度」（error）

REG321（NMPA 2026 年第 50 号公告《药物临床试验质量管理规范（2026 年修订）》）
47 语人工审核实证：母版第二十八条第二款、第三十八条两处「生物等效性试验」在
fr 里被译成 `essais de biodisponibilité`（生物利用度试验），语义是另一回事——
生物利用度是药代参数，生物等效性是两种制剂的比对结论；在注册审评语境里混用
会让读者以为监管要求做的是药代试验而不是等效性桥接。

既有判据拦不住这一类：词库只收「有据且唯一」的概念（P75 概念合并判据要有
concept-family 词族配置，本条概念对未入族），language-term-near-miss 只比首选形，
两个词各自都「像那么回事」，机器无从判断哪一个才是母版说的那个概念。

判据（只判有证据的一侧）：
1. 锚点取中文母版：块内出现「生物等效性」。
2. 若同一块**同时**出现「生物利用度」（母版自己对举两概念），整块跳过——这种
   块里两个词本来就都该出现，不构成误译证据。
3. 译文块出现本语「生物利用度」词形（表内 lang→stems，未收录的语向不查）→ 报。
4. 反向（母版写「生物利用度」而译文写「生物等效性」）同样处理，本表另列。
5. 表内只收人工核对过的高置信词形；某语若无把握就留空，宁可漏判不误判。

射程：只查 regulation 的 body，langs: all。
"""
RULE = "P124"
RULES = [RULE]
PHASE = 42
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG321 47 译语逐语全文审核实证：fr 两处「生物等效性试验」被译成 "
           "biodisponibilité（生物利用度），是概念近邻误译，语义跨到另一个药代参数；"
           "de/pl/cs/sk 等语的人工审核也反复出现同一对概念（等效性 vs 利用度）的"
           "词形混淆。既有判据里 P75 要靠 concept-family 词族且这对概念未入族，"
           "language-term-near-miss 只比首选形、两个词各自都成立，故本条前移到"
           "「母版锚点 + 对立概念词形互斥」：母版块说等效性时，译文块不得出现"
           "利用度词形（母版自己同块对举则跳过）。词表只收人工核对过的高置信词形，"
           "未收录语向不查——宁漏不误。",
}

# 本语「生物利用度」词形（小写子串）；未列出的语向不做检查
AVAIL = {
    "en": ["bioavailab"],
    "es": ["biodisponibil"],
    "fr": ["biodisponibilit"],
    "de": ["bioverfügbark", "bioverfuegbark"],
    "it": ["biodisponibil"],
    "pt": ["biodisponibil"],
    "ca": ["biodisponibilitat"],
    "nl": ["biologische beschikbaarheid"],
    "da": ["biotilgængelig"],
    "no": ["biotilgjengelig"],
    "sv": ["biotillgänglig"],
    "fi": ["hyötyosuus"],
    "pl": ["biodostępn"],
    "cs": ["biologická dostupnost", "biologické dostupnosti"],
    "sk": ["biologická dostupnosť", "biologickej dostupnosti"],
    "sl": ["biološka uporabnost", "biološke uporabnosti"],
    "hr": ["bioraspoloživ"],
    "sr": ["биорасположив"],
    "bg": ["бионаличност"],
    "ru": ["биодоступ"],
    "uk": ["біодоступ"],
    "be": ["біядаступ"],
    "ro": ["biodisponibilit"],
    "hu": ["biohasznosul"],
    "el": ["βιοδιαθεσιμ"],
    "tr": ["biyoyararlan"],
    "af": ["biobeskikbaarheid"],
    "id": ["bioavailabilit"],
    "ms": ["bioavailabilit", "ketersediaan hayati"],
    "vi": ["sinh khả dụng"],
    "th": ["ชีวปริมาณออกฤทธิ์"],
    "ja": ["バイオアベイラビリティ", "生物学的利用能"],
    "ko": ["생물학적 이용률", "생체이용률"],
    "ar": ["التوافر الحيوي", "توافر حيوي"],
    "fa": ["فراهمی زیستی"],
    "ur": ["حیاتیاتی دستیابی"],
    "hi": ["जैव उपलब्धता", "जैवउपलब्धता"],
    "bn": ["জৈব উপলভ্যতা"],
    "ne": ["जैविक उपलब्धता"],
    "ta": ["உயிரியல் கிடைக்கும்"],
    "hy": ["կենսամատչելի"],
    "sq": ["biodisponueshm"],
    "ka": ["ბიოწვდომადობ"],
    "he": ["זמינות ביולוגית"],
}

# 本语「生物等效性」词形（用于母版说利用度时的反向判定）
EQUIV = {
    "en": ["bioequivalen"],
    "es": ["bioequivalen"],
    "fr": ["bioéquivalen"],
    "de": ["bioäquivalen"],
    "it": ["bioequivalen"],
    "pt": ["bioequivalen"],
    "ca": ["bioequivalen"],
    "nl": ["bio-equivalen", "bioequivalen"],
    "da": ["bioækvivalen"],
    "no": ["bioekvivalen"],
    "sv": ["bioekvivalen"],
    "fi": ["bioekvivalen"],
    "pl": ["biorównoważn"],
    "cs": ["bioekvivalen"],
    "sk": ["bioekvivalen"],
    "sl": ["bioekvivalen"],
    "hr": ["bioekvivalen"],
    "sr": ["биоеквивалент"],
    "bg": ["биоеквивалент"],
    "ru": ["биоэквивалент"],
    "uk": ["біоеквівалент"],
    "be": ["біяэквівалент"],
    "ro": ["bioechivalen"],
    "hu": ["bioekvivalen"],
    "el": ["βιοϊσοδυναμ"],
    "tr": ["biyoeşdeğer"],
    "id": ["bioekvivalen"],
    "ms": ["bioekvivalen"],
    "vi": ["tương đương sinh học"],
    "ja": ["生物学的同等性"],
    "ko": ["생물학적 동등성"],
    "ar": ["التكافؤ الحيوي"],
    "fa": ["زیست‌هم‌ارزی", "هم‌ارزی زیستی"],
    "hi": ["जैव समतुल्यता"],
}

ZH_EQUIV = "生物等效性"
ZH_AVAIL = "生物利用度"


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        zh = art.blocks("zh") or []
        if not zh:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            avail = AVAIL.get(lg)
            equiv = EQUIV.get(lg)
            if not avail and not equiv:
                continue
            bb = art.blocks(lg) or []
            for i, z in enumerate(zh):
                if i >= len(bb):
                    break
                t = bb[i]
                low = t.lower()
                if ZH_EQUIV in z and ZH_AVAIL not in z and avail:
                    hit = [s for s in avail if s.lower() in low]
                    if hit:
                        emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                             "第%d块：母版说「生物等效性」，译文用了本语「生物利用度」"
                             "词形 %s（两概念互斥：利用度是药代参数，等效性是制剂比对"
                             "结论）" % (i + 1, "、".join(hit[:3])))
                elif ZH_AVAIL in z and ZH_EQUIV not in z and equiv:
                    hit = [s for s in equiv if s.lower() in low]
                    if hit:
                        emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                             "第%d块：母版说「生物利用度」，译文用了本语「生物等效性」"
                             "词形 %s" % (i + 1, "、".join(hit[:3])))


