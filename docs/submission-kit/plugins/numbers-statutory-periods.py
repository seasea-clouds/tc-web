# -*- coding: utf-8 -*-
"""P145：法定期限（<10 的日/月/年/小时/工作日）锚数值块级比对，废次数相等。

v5（2026-12-09，REG393 47 语回流）：
  1. 屈折/双数/格变体命中的数词形视为规范写法（word_ok），不再判「数词化」；
  2. 值 1 且该语该量词类未登记词干时返回 unknown 静默，不落 missing。

v3（2026-12-08，REG355/REG371 回流）相对 v1.x 的根本变化：
  1. 母版只锚「数值 + 期限量词」对，量词集合限定为
     年/个月/月/日/天/小时/个工作日/工作日/日以内/日以前/小时以前；
     条文号（第N条/第N款/第N项）全局掩蔽，块首本地化条号标签沿用剥离，
     条号数字绝不进期限数字集；日期整串、中文序数习语（下一日/最后一月）
     继续掩蔽。
  2. 译文侧在同块内按该数值的阿拉伯写法匹配（normalize_digits 归一全角与
     非阿拉伯-印度数字族），命中即通过；量词只要求同块出现该语任意期限
     量词（语向词表），不做母版/译文量词出现次数相等比较。
  3. 仅两种报点：
     ① 母版该锚为阿拉伯数字、译文却写成数词（two/deux/zwei/два…）→
        「数词化」warning；母版本身是汉字数词（两年/七日）时，译文本语
        数词是正常对应，不报（REG355 43 条、REG371 az/ca/ka/si 4 条归零）；
     ② 同块内该数值阿拉伯数字与本语数词都缺失（且词表覆盖该语该值）→
        「丢数」warning。词表未覆盖的语向/值不臆断。
  4. 报点必须含「数值 + 量词 + 母版句/译文句摘录」，禁止只报「日7-日」。

范围边界：仍只取 <10（1–9）；≥10 的期限整数由 P19 覆盖，1–9 通用标识由
P131 覆盖。解读段（<!-- original --> 之前）不属本规则。
"""
import re

from core.consts.metadata import ORIGINAL_MARKER
from core.consts.numbers import NUMBER_WORDS
from core.textutil import cn_number_to_int, normalize_digits

RULE = "P145"
RULES = [RULE]
PHASE = 60
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG355（2026-12-08）43 语把母版「前两年内/如两年内」的汉字数词"
          "「两」与译文 two/deux/zwei/dos… 按中文量词「年」出现次数做等值"
          "比对，译文块内另有列表号 (2) 与百分比 2%，旧口径计数不等整批误报"
          "「年2-年」；REG371（2026-12-08）az/ca/ka/si 四语把「前七日内」"
          "译成 yeddi gün/set dies/შვიდი დღით/දින හතක（词形数词＋量词，"
          "ka 工具格、si 量词前置），旧词表/邻近正则漏识别而报「日7-日」，"
          "另有 24 语被降级 info 形成噪音。v3 锚定数值而非中文量词：母版取数"
          "绑定期量词并全局排除第N条/款/项；译文同块阿拉伯数字归一命中即过，"
          "量词块级宽松、彻底废除出现次数相等；仅当母版为阿拉伯数字而译文"
          "数词化、或同块彻底丢数时才报，且报点带数值、量词与所在句摘录。"
          "母版本身是汉字数词时，译文本语数词属正常对应，不逼改阿拉伯数字。"
          "仍只取 1–9，≥10 归 P19、通用个位数标识归 P131；解读段归 P77。"
          "v6（REG445 回流 2026-12-23）：母版落款日期用汉字数字（如「二○一一年四月二十八日」、"
          "「二〇一八年十一月三十日」），旧 _DATE_RE 只掩阿拉伯数字整串，把「一年」「四月」"
          "误锚为法定期限并在 45 语报「缺数」共 79 条 warning。全库 381 份 zh 母版实测 "
          "10 处汉字数字日期；日期掩蔽扩至「汉字/阿拉伯数字 + 年 + 月 + 日」整串，"
          "只掩完整三连日期，真法定期限（前七日内/两年内/2个工作日）射程不变。",
}

# 数值范围：<10（与 P131 的 1–9、P19 的 ≥10 分层一致）。
MAX_SMALL_PERIOD = 9

_CN_DATE_NUM = r"[0-9零〇○一二三四五六七八九十百两]+"
_DATE_RE = re.compile(
    r"(?:" + r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日"
    r"|" + _CN_DATE_NUM + r"\s*年\s*" + _CN_DATE_NUM
    + r"\s*月\s*" + _CN_DATE_NUM + r"\s*日)")
# 中文序数/指示习语里的「一」不是期限值（REG393 回流）。
_CN_IDIOM_RE = re.compile(r"(?:最后|下|前|次|同|另|每|上|头)\s*一\s*(?:日|天|月|年)")

# 全局条文号：第N条/第N款/第N项（阿拉伯或汉字数字）。
_CN_ARTICLE_RE = re.compile(
    r"第\s*[0-9零〇一二三四五六七八九十百]+\s*[条款项]")

# 块首本地化条号标签（可带前导空白与整行加粗 **）；沿用 v1.x。
_ARTICLE_LABEL_RE = re.compile(
    r"^\s*(?:\*\*)?"
    r"(?:"
    r"第\s*[0-9一二三四五六七八九十百]+\s*条"
    r"|Art(?:\.|icle|ículo)?\.?\s*[0-9]+"
    r"|[A-Z]\s*[0-9]+\.\s*cikk\."
    r"|[0-9]+\.\s*cikk\."
    r"|Հոդված\s*[0-9]+\s*։"
    r"|Maddə\s*[0-9]+"
    r"|Neni\s*[0-9]+"
    r"|Madde\s*[0-9]+"
    r")"
    r"[.\)։։]?\s*(?:cikk\.)?\s*",
    re.IGNORECASE,
)

# 期限量词（长形优先，避免「个工作日」被「工作日」截断、「日以内」被「日」截断）。
_UNIT_ALTERNATIVES = [
    "个工作日", "工作日", "小时以前", "日以内", "日以前",
    "小时", "个月", "年", "月", "日", "天",
]
_UNIT_CLASS = {
    "个工作日": "workday", "工作日": "workday",
    "小时以前": "hour", "小时": "hour",
    "日以内": "day", "日以前": "day", "日": "day", "天": "day",
    "个月": "month", "月": "month",
    "年": "year",
}
_CLASS_CN = {"day": "日", "month": "个月", "year": "年",
             "hour": "小时", "workday": "个工作日"}

_MASTER_RE = re.compile(
    r"(?<![\d.])(\d{1,3}|[零〇一二三四五六七八九十百两]+)\s*"
    r"(" + "|".join(_UNIT_ALTERNATIVES) + r")(?![\d])")

# 译文期限量词词干（day/month/year 沿用 v1.x 全语表；hour/workday 补核心语）。
_UNIT_STEMS = {
    "day": {
        "zh": ["日", "天"],
        "en": ["day"], "es": ["dí", "dia"], "fr": ["jour"], "de": ["tag"],
        "ja": ["日"], "ko": ["일"], "ru": ["дн", "день", "сут"], "ar": ["يوم", "أيام"],
        "it": ["giorn"], "nl": ["dag"], "tr": ["gün"], "vi": ["ngày"],
        "pt": ["dia", "dias"], "id": ["hari"], "ms": ["hari"], "th": ["วัน"], "hi": ["दिन"],
        "pl": ["dni", "dzie", "dnia"], "sv": ["dag"], "el": ["ημ"],
        "cs": ["dn", "den"], "ro": ["zi", "zile"], "hu": ["nap"],
        "fi": ["päiv"], "da": ["dag"], "no": ["dag"], "uk": ["дн", "день", "доб"],
        "bg": ["ден", "дни"], "hr": ["dan", "dana"], "sr": ["дан", "дана"],
        "sk": ["dní", "deň", "dni"], "sl": ["dni", "dan"], "ka": ["დღე", "დღ"],
        "he": ["יום", "ימים"], "sw": ["siku"], "bn": ["দিন"], "ca": ["dia", "dies"],
        "fa": ["روز"], "ur": ["دن"], "ta": ["நாள்", "நாட்கள்"],
        "af": ["dae"], "sq": ["dit"], "az": ["gün"], "hy": ["օր"],
        "be": ["дзён", "дзень"], "ne": ["दिन"], "si": ["දින"],
    },
    "month": {
        "zh": ["个月", "月"],
        "en": ["month"], "es": ["mes"], "fr": ["mois"], "de": ["monat"],
        "ja": ["か月", "ヶ月", "カ月", "箇月"], "ko": ["개월"], "ru": ["мес"],
        "ar": ["شهر", "أشهر"], "it": ["mes"], "pt": ["mês", "mes"], "nl": ["maand"], "tr": ["ay"],
        "vi": ["tháng"], "id": ["bulan"], "ms": ["bulan"], "th": ["เดือน"],
        "hi": ["माह", "महीन"], "pl": ["miesi"], "sv": ["månad"], "el": ["μήν"],
        "cs": ["měs"], "ro": ["lun"], "hu": ["hónap"], "fi": ["kuukau"],
        "da": ["måned"], "no": ["måned"], "uk": ["місяц"], "bg": ["месец"],
        "hr": ["mjesec"], "sr": ["месец", "мјесец"], "sk": ["mesiac", "mesiaca"],
        "sl": ["mesec"], "ka": ["თვე"], "he": ["חודש"], "sw": ["mwezi"],
        "bn": ["মাস"], "ca": ["mes"], "fa": ["ماه"], "ur": ["ماہ"],
        "ta": ["மாத"], "af": ["maand"], "sq": ["muaj"], "az": ["ay"],
        "hy": ["ամիս", "ամս"], "be": ["месяц"], "ne": ["महिना"], "si": ["මාස"],
    },
    "year": {
        "zh": ["年"],
        "en": ["year"], "es": ["año", "ano"], "fr": ["an", "année"], "de": ["jahr"],
        "ja": ["年"], "ko": ["년"], "ru": ["год", "лет"], "ar": ["سنة", "سنوات", "عام"],
        "it": ["ann"], "pt": ["ano"], "nl": ["jaar"], "tr": ["yıl"], "vi": ["năm"],
        "id": ["tahun"], "ms": ["tahun"], "th": ["ปี"], "hi": ["वर्ष", "साल"],
        "pl": ["rok", "lat"], "sv": ["år"], "el": ["έτ", "χρόν"],
        "cs": ["rok", "let"], "ro": ["an", "ani"], "hu": ["év"], "fi": ["vuos", "vuod"],
        "da": ["år"], "no": ["år"], "uk": ["рік", "років"], "bg": ["годин"],
        "hr": ["godin"], "sr": ["годин", "godin"], "sk": ["rok", "rokoch"],
        "sl": ["let"], "ka": ["წელ", "წლ"], "he": ["שנה", "שנים", "שנת"],
        "sw": ["mwaka", "miaka"], "bn": ["বছর"], "ca": ["any"], "fa": ["سال"], "ur": ["سال"],
        "ta": ["ஆண்ட", "வருட"], "af": ["jaar"], "sq": ["vit"], "az": ["il"],
        "hy": ["տարի", "տար"], "be": ["год", "гад"], "ne": ["वर्ष"], "si": ["වසර", "අවුරුදු"],
    },
    "hour": {
        "zh": ["小时"], "en": ["hour"], "de": ["stunde"], "fr": ["heure"],
        "es": ["hora"], "it": ["ora"], "pt": ["hora"], "ru": ["час"],
        "ar": ["ساعة"], "ja": ["時間"], "ko": ["시간"],
    },
    "workday": {
        "zh": ["个工作日", "工作日"],
        "en": ["working day", "business day"], "de": ["werktag"],
        "fr": ["jour ouvrable"], "es": ["día hábil", "dia habil"],
        "it": ["giorno lavorativo"], "pt": ["dia útil"], "ru": ["рабочий день"],
        "ar": ["يوم عمل"], "ja": ["営業日", "就業日"], "ko": ["영업일"],
    },
}

# 1/2 数词补充（NUMBER_WORDS 从 3 起；核心 11 语覆盖 1–12 与常见十位）。
# 屈折/阴性/格变体一并登记，匹配走子串或整词边界。
_WORD_EXTRA = {
    "en": {1: ("one",), 2: ("two",)},
    "de": {1: ("ein", "eine", "einer", "eines", "einem"), 2: ("zwei",)},
    "fr": {1: ("un", "une"), 2: ("deux",)},
    "es": {1: ("un", "una"), 2: ("dos",)},
    "it": {1: ("un", "uno", "una"), 2: ("due",)},
    "pt": {1: ("um", "uma"), 2: ("dois", "duas")},
    "ru": {1: ("один", "одна", "одного", "одной", "одном", "одну", "одним"),
           2: ("два", "две")},
    "ar": {1: ("واحد", "واحدة", "أحد", "احد"),
           2: ("اثنان", "اثنتان", "اثنين")},
    "zh": {1: ("一",), 2: ("二", "两")},
    "ja": {1: ("一",), 2: ("二",)},
    "ko": {1: ("하나", "한"), 2: ("둘", "두")},
}

# 既有值 1 词形表（其余语向复用；核心 11 语已在 _WORD_EXTRA 显式登记）。
_WORD_ONE = {
    "ar": ("واحد", "واحدة", "أحد", "احد"),
    "he": ("אחד", "אחת"),
    "en": ("one",), "de": ("ein", "eine", "einer", "eines", "einem"),
    "es": ("un", "una"), "fr": ("un", "une"), "it": ("un", "uno", "una"),
    "pt": ("um", "uma"), "ca": ("un", "una"), "nl": ("een",),
    "da": ("et", "en"), "no": ("ett", "en"), "sv": ("ett", "en"),
    "fi": ("yksi",), "ro": ("un", "o"), "el": ("ένα", "μία", "ένας"),
    "pl": ("jeden", "jedna", "jednego", "jednej", "jednym"),
    "cs": ("jeden", "jedna", "jednoho", "jedné", "jedním"),
    "sk": ("jeden", "jedna", "jedného", "jednej", "jedným"),
    "sl": ("en", "ena", "enega", "ene", "enem"),
    "hr": ("jedan", "jedna", "jednog", "jedne", "jednom"),
    "sr": ("један", "једна", "једног", "једне", "једном"),
    "bg": ("един", "една", "едного", "една"),
    "uk": ("один", "одна", "одного", "однієї", "одним"),
    "ru": ("один", "одна", "одного", "одной", "одном", "одну", "одним"),
    "be": ("адзін", "адна", "аднаго", "адной"), "tr": ("bir",), "az": ("bir",),
    "hy": ("մեկ",), "ka": ("ერთი",), "sw": ("moja",), "bn": ("একটি", "এক"),
    "hi": ("एक",), "ne": ("एक",), "si": ("එක",), "th": ("หนึ่ง",),
    "vi": ("một",), "id": ("satu",), "ms": ("satu",), "ja": ("一",),
    "ko": ("한",), "ur": ("ایک",), "fa": ("یک",), "ta": ("ஒரு",),
    "af": ("een",), "sq": ("një",),
}

# 屈折/双数/名词类一致/语序变体（REG371/REG364 实证回流）。
# 这些语向的数词在属格/前置格/工具格、双数或名词类一致下不呈主格形，
# 仅靠 NUMBER_WORDS 主格会把「译文期限在位」误判成丢数。
# 只登记实测出现与常见格变体；不做无边界词干前缀匹配（避免 семья 类误伤）。
_WORD_INFLECT = {
    "ru": {
        2: ("двух", "двум", "двумя"),
        3: ("трех", "трем", "тремя"),
        4: ("четырех", "четырем", "четырьмя"),
        5: ("пяти", "пятью"),
        6: ("шести", "шестью"),
        7: ("семи", "семью"),
        8: ("восьми", "восемью"),
        9: ("девяти", "девятью"),
        10: ("десяти", "десятью"),
        11: ("одиннадцати", "одиннадцатью"),
        12: ("двенадцати", "двенадцатью"),
    },
    "ar": {
        # 双数属格/宾格：سنتين（两年）、عامين（两年，عام 变体）、
        # شهرين（两个月）、يومين（两天）。
        2: ("سنتين", "عامين", "شهرين", "يومين"),
    },
    "be": {
        2: ("двух", "двум", "двума"),
        5: ("пяці", "пяцьцю"),
        6: ("шасці", "шасцю"),
        7: ("сямі", "сямю"),
    },
    "fi": {
        3: ("kolmen",), 4: ("neljän",), 5: ("viiden",),
        6: ("kuuden",), 7: ("seitsemän",), 8: ("kahdeksan",),
        9: ("yhdeksän",), 10: ("kymmenen",),
    },
    "sl": {
        2: ("dve", "dveh", "dvema"),
        5: ("petih", "petimi"),
        6: ("šestih", "šestimi"),
        7: ("sedmih", "sedmimi"),
    },
    "sw": {
        # 斯瓦希里数词随名词类一致：miaka miwili（两年，class 4）、
        # miezi sita（六个月）；2 的通用形 mbili。
        2: ("mbili", "miwili"),
        3: ("tatu",), 4: ("nne",), 5: ("tano",), 6: ("sita",),
    },
}

# 不做拉丁式整词边界的语向：
#  - CJK（zh/ja/ko）词内相邻汉字；
#  - 阿拉伯/希伯来系（ar/he/fa/ur）前缀/后缀粘连；
#  - 印度系与泰/格鲁吉亚等黏着语（hi/bn/ta/ne/si/th/ka）：格后缀直接拼在
#    数词后（如 si හතකට = හත+කට、ka შვიდით），整词边界会漏匹配。
# 这些语向改用子串匹配；拉丁/西里尔/希腊等空格分词语言仍走 Unicode 整词边界，
# 以免 twenty 误含 two、семье 误含 семь。
_SUBSTRING_SCRIPTS = {
    "zh", "ja", "ko", "ar", "he", "fa", "ur",
    "hi", "bn", "ta", "ne", "si", "th", "ka",
}


def _blank(m):
    return " " * len(m.group(0))


def _mask_articles(text: str) -> str:
    """全局掩蔽「第N条/款/项」与块首本地化条号标签；条号数字不进期限集。"""
    text = _CN_ARTICLE_RE.sub(_blank, text or "")
    text = _ARTICLE_LABEL_RE.sub(_blank, text, count=1)
    return text


def _strip_label(text: str) -> str:
    """兼容旧调用：仅剥块首条号标签。"""
    return _ARTICLE_LABEL_RE.sub("", text or "", count=1)


def master_anchors(block: str) -> dict:
    """母版块 → {(val, cls): {unit, arabic, span, n}}（块级去重，n 仅兼容旧调用）。

    先掩日期、中文序数习语、条文号，再抓「数值 + 期限量词」；只保留 1–9。
    """
    text = _DATE_RE.sub(_blank, block or "")
    text = _CN_IDIOM_RE.sub(_blank, text)
    text = _mask_articles(text)
    out = {}
    for m in _MASTER_RE.finditer(text):
        raw, unit = m.group(1), m.group(2)
        val = int(raw) if raw.isdigit() else cn_number_to_int(raw)
        if val is None or val <= 0 or val > MAX_SMALL_PERIOD:
            continue
        cls = _UNIT_CLASS[unit]
        key = (val, cls)
        rec = out.get(key)
        if rec is None:
            rec = {"unit": unit, "arabic": raw.isdigit(),
                   "span": m.group(0), "n": 0}
            out[key] = rec
        rec["n"] += 1
        if raw.isdigit():
            # 只要块内出现过阿拉伯数字形，就按严格（阿拉伯母版）口径处理。
            rec["arabic"] = True
            rec["span"] = m.group(0)
            rec["unit"] = unit
    return out


def master_periods(block: str) -> dict:
    """兼容旧接口：{(val, cls): 出现次数}。v3 判定本身不使用次数。"""
    return {k: v["n"] for k, v in master_anchors(block).items()}


def _word_forms(lang: str, val: int):
    """该语该值的数词候选（NUMBER_WORDS 3–100 + 1/2 补充 + 值 1 词形表）。"""
    forms = []
    nw = NUMBER_WORDS.get(lang) or {}
    if val in nw:
        forms.append(nw[val])
    extra = (_WORD_EXTRA.get(lang) or {}).get(val) or ()
    forms.extend(extra)
    inflect = (_WORD_INFLECT.get(lang) or {}).get(val) or ()
    forms.extend(inflect)
    if val == 1:
        forms.extend(_WORD_ONE.get(lang, ()))
    seen, out = set(), []
    for f in forms:
        if f and f not in seen:
            seen.add(f)
            out.append(f)
    return out


def _word_in_text(text_low: str, word: str, lang: str) -> bool:
    if not word:
        return False
    if lang in _SUBSTRING_SCRIPTS:
        return word.lower() in text_low
    # \w 为 Unicode 词字符（含西里尔/希腊等），避免 семье 误匹配 семь、
    # twenty 误匹配 two 这类前缀/后缀粘连；标点/空白处仍是边界。
    pat = r"(?<!\w)" + re.escape(word.lower()) + r"(?!\w)"
    return re.search(pat, text_low) is not None


def _digit_present(masked_text: str, val: int) -> bool:
    """块内是否有该值的独立阿拉伯数字 token（小数位防护，条号已掩）。"""
    pat = r"(?<![\d.])%d(?![\d])(?![.,]\d)" % val
    return re.search(pat, masked_text) is not None


def _block_units(lang: str, text: str):
    """同块出现的任意期限量词词干（块级宽松，不要求与数值相邻/同量词类）。"""
    low = (text or "").lower()
    found = []
    for cls, stems in _UNIT_STEMS.items():
        for s in stems.get(lang, ()):  # type: ignore[union-attr]
            if s and s.lower() in low:
                found.append(s)
    return found


def decide(lang: str, block: str, val: int, arabic_master: bool, cls: str = None):
    """译文块判定 → (status, matched_word)。

    status: digit / word_ok / word_converted / missing / unknown。
    v4：值 1 单独处理——母版写「1 个月/1 个工作日」只是中文排版习惯，
    译语写 one month / شهر واحد / kuukausi（单数无形标记）都是正常对应，
    故 1 不再判「数词化」，且块内出现本语量词词干即视为在位（防丢数不误伤）。
    v5（REG393 回流）：
      ① 屈折/双数/格变体（ar سنتين/شهرين、ru двух、sw miwili…）是该语表示该数的
         规范写法、数值精确，不算「数词化」——v4 把 ar「2 个月」写成 شهرين
         一律报数词化，47 语里 ar 独占 4 条纯噪音；
      ② 值 1 且本规则未登记该语该量词词干（workday 仅 11 语）时返回 unknown
         静默，不再落 missing——REG393 30 余语「第一个工作日」被误报，根因是
         「量词词表没覆盖却按丢数论」，与「数词表未覆盖不臆断」同一原则。
    """
    norm = normalize_digits(block or "")
    masked = _mask_articles(norm)
    if _digit_present(masked, val):
        return "digit", None
    matched = None
    for w in _word_forms(lang, val):
        if _word_in_text(norm.lower(), w, lang):
            matched = w
            break
    if matched is not None:
        # 屈折/双数/格变体＝本语规范写法，数值精确，不算「数词化」。
        if matched in ((_WORD_INFLECT.get(lang) or {}).get(val) or ()):
            return "word_ok", matched
        # 母版为汉字数词时，译文本语数词是正常对应；母版为阿拉伯数字时才算数词化。
        # v4：值 1 的数词形（one month / واحد / egy hónap）不再判数词化。
        if val == 1:
            return "word_ok", matched
        return ("word_converted" if arabic_master else "word_ok"), matched
    # v4：值 1 的单数形在多数语言无数字标记（kuukausi / hónap / شهر），
    # 块内只要出现本语该量词词干即视为期限仍在位，不判丢数。
    if val == 1 and cls:
        stems = (_UNIT_STEMS.get(cls, {}) or {}).get(lang, ())
        low = norm.lower()
        for s in stems:
            if s and s.lower() in low:
                return "word_ok", s
        # v5：该语该量词类未登记词干 → 无从判定，静默（不落 missing）。
        if not stems:
            return "unknown", None
    # 词表覆盖该语该值却仍无数字/数词 → 丢数；词表不覆盖则不臆断。
    if _word_forms(lang, val):
        return "missing", None
    return "unknown", None


_SENT_SPLIT_RE = re.compile(r"(?<=[。！？!?；;])\s*|\n+")


def _sentences(text: str):
    return [s.strip() for s in _SENT_SPLIT_RE.split(text or "") if s.strip()]


def _clip(text: str, maxlen: int = 150) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    return text if len(text) <= maxlen else text[:maxlen] + "…"


def _excerpt(text: str, prefer=(), maxlen: int = 150) -> str:
    """取含优先词（数值/数词/量词）的句子；都不中则取首句。"""
    sents = _sentences(text)
    if not sents:
        return _clip(text, maxlen)
    low_all = (text or "").lower()
    for needle in prefer:
        if not needle:
            continue
        nl = str(needle).lower()
        for s in sents:
            if nl in s.lower():
                return _clip(s, maxlen)
    return _clip(sents[0], maxlen)


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        mblocks = art.blocks(ml)
        start = 0
        for i, blk in enumerate(mblocks):
            if ORIGINAL_MARKER in (blk or ""):
                start = i + 1
                break
        per_bi = {}
        for bi in range(start, len(mblocks)):
            anchors = master_anchors(mblocks[bi])
            if anchors:
                per_bi[bi] = anchors
        if not per_bi:
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            tblocks = art.blocks(lg)
            for bi, anchors in per_bi.items():
                if bi >= len(tblocks):
                    # 块数/对齐由 P23 等管，P145 不越块臆断。
                    continue
                tblock = tblocks[bi] or ""
                for (val, cls), info in anchors.items():
                    status, word = decide(lg, tblock, val, info["arabic"], cls)
                    if status in ("digit", "word_ok", "unknown"):
                        continue
                    zh_ex = _excerpt(
                        mblocks[bi],
                        prefer=[info.get("span", ""), info["unit"], str(val)])
                    if status == "word_converted":
                        t_ex = _excerpt(tblock, prefer=[word])
                        detail = (
                            "法定期限「%d %s」在 %s 同块被写成数词「%s」"
                            "（母版句：%s；译文句：%s）"
                            % (val, info["unit"], lg, word, zh_ex, t_ex))
                    else:  # missing
                        units = _block_units(lg, normalize_digits(tblock))
                        t_ex = _excerpt(tblock, prefer=units)
                        detail = (
                            "法定期限「%d %s」在 %s 同块未见阿拉伯数字或本语数词"
                            "（母版句：%s；译文块：%s）"
                            % (val, info["unit"], lg, zh_ex, t_ex))
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), detail)


def _class_cn(cls):
    return _CLASS_CN.get(cls, "日")


def _unit_cn(cls):
    return _CLASS_CN.get(cls, "日")
