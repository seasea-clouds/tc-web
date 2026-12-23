# -*- coding: utf-8 -*-
"""P197：年龄段上下界自相矛盾——排他上界「不到 N」与「含 N」括注并存

REG442 牙膏公告回流（2026-12-23）：母版「儿童牙膏，是指宣称适用于 12 岁以下
（含 12 岁）儿童的牙膏」（= ≤12 岁）在 10 个语向被译成
  de «unter 12 Jahren (einschließlich 12 Jahre)»、nl «jonger dan 12 jaar
  (inclusief 12 jaar)»、sv/da/no «under 12 år (inklusive/inkludert 12 år)»、
  af «onder 12 jaar (12 jaar ingesluit)»、ja「12歳未満（12歳を含む）」、
  ko「12세 미만(12세 포함)」、vi «dưới 12 tuổi (bao gồm 12 tuổi)»——
  排他上界（不含 N）与「含 N」互相打架，读者不知 12 岁算不算儿童。
机检可判的子集：同一块内，括注里有「含入」标记且含数字 N，紧邻前文用
「不到 N」型排他上界（词表见 EXCL_PRE / EXCL_POST）指向同一个 N ⇒ 报 error。
正确写法（「N 岁及以下（含 N 岁）」/ «N and under (including N)» /
「N歳以下（N歳を含む）」/「N세 이하(N세 포함)」）不含排他上界标记，天然不命中。
词表按语向内置常量；未收语向本条跳过（不误报）。
"""
from __future__ import annotations

import re

RULE = "P197"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
# 校准为 warning：全库探针实测，除 REG442 本轮已改的 25 语外，存量已交付
# REG237（儿童化妆品监督管理规定）约 25 语仍是同一形状——硬 error 会把他人
# 已交付篇目判红。先按 warning 提示复核/补译，待 REG237 存量清账后升级 error。
SEVERITY = "warning"

# 判据真实射程：法规线正文块（含解读段与官方全文）
COVERAGE = {"langs": "all", "zones": ["body"]}

# 排他上界（在数字之前，如 under 12 / 未満…）
EXCL_PRE = {
    "en": ["under", "below", "beneath", "less than", "younger than",
           "under the age of", "less than the age of", "younger than the age of"],
    "de": ["unter", "weniger als", "jünger als", "unter der altersgrenze von"],
    "nl": ["onder", "jonger dan", "minder dan", "jonger dan de leeftijd van"],
    "sv": ["under", "yngre än", "mindre än"],
    "da": ["under", "yngre end", "mindre end"],
    "no": ["under", "yngre enn", "mindre enn"],
    "af": ["onder", "jonger as", "minder as"],
    "vi": ["dưới", "nhỏ hơn", "ít hơn"],
    "es": ["menores de", "menor de", "menos de", "inferior a"],
    "pt": ["menores de", "menor de", "menos de", "inferior a"],
    "it": ["minori di", "minore di", "meno di", "inferiore a"],
    "fr": ["moins de", "inférieur à", "âgés de moins de"],
    "ca": ["menors de", "menor de", "menys de", "inferior a"],
    "ro": ["mai mic decât", "mai mică decât", "mai puțin de", "sub"],
    "pl": ["poniżej", "mniej niż", "młodsze niż", "młodszy niż"],
    "cs": ["mladší než", "mladší jak", "méně než", "pod"],
    "sk": ["mladší ako", "menej ako", "pod"],
    "sl": ["mlajši od", "mlajše od", "manj kot", "pod"],
    "hr": ["mlađi od", "mlađe od", "manje od", "ispod"],
    "sr": ["млађи од", "млађе од", "мање од", "испод"],
    "bg": ["по-млади от", "по-малко от", "под"],
    "ru": ["младше", "менее", "меньше"],
    "uk": ["молодше", "менше", "молодші за"],
    "be": ["маладзейшыя", "менш", "маладзейшыя за"],
    "fi": ["alle", "nuoremmat kuin", "nuorempi kuin", "vähemmän kuin"],
    "el": ["κάτω των", "λιγότερο από", "μικρότερα από", "μικρότεροι από"],
    "sq": ["nën", "më të vogla se", "më pak se"],
    "id": ["di bawah", "kurang dari"],
    "ms": ["di bawah", "kurang daripada", "kurang dari"],
    "tr": ["küçük yaşta"],
    "hy": ["փոքր"],
    "ka": ["ნაკლები"],
    "fa": ["کمتر از"],
    "ur": ["کم از"],
    "hi": ["से कम"],
    "bn": ["এর কম", "কম"],
    "ne": ["भन्दा कम", "कम"],
    "si": ["අඩු"],
    "ta": ["குறைவான", "கீழ்"],
    "th": ["ต่ำกว่า", "น้อยกว่า"],
    "ar": ["أقل من", "دون سن", "تحت سن"],
    "he": ["מתחת ל", "פחות מ", "מתחת לגיל"],
    "sw": ["chini ya", "chini"],
    "ja": ["未満", "に満たない"],
    "ko": ["미만"],
    "zh": ["未满", "未滿", "不满", "不滿", "不足"],
}

# 排他上界（在数字之后，如 12歳未満 / 12 év alatti / 12 yaşından küçük）
EXCL_POST = {
    "ja": ["未満"],
    "ko": ["미만"],
    "hu": ["alatti"],
    "tr": ["küçük"],
    "hy": ["փոքր"],
    "ka": ["ნაკლები"],
    "hi": ["से कम"],
    "bn": ["এর কম", "কম"],
    "ne": ["भन्दा कम"],
    "si": ["අඩු"],
    "ta": ["குறைவான"],
    "fa": ["کمتر"],
    "ur": ["کم"],
}

# 「含入」标记（括注内）
INCL = {
    "en": ["including", "included", "inclusive", "incl."],
    "de": ["einschließlich", "inklusive", "eingeschlossen", "inkl."],
    "nl": ["inclusief", "inbegrepen", "incl."],
    "sv": ["inklusive", "inkluderat", "inkl."],
    "da": ["inklusive", "inkluderet", "inkl."],
    "no": ["inklusive", "inkludert", "inkl."],
    "af": ["ingesluit", "insluitend", "insluit"],
    "vi": ["bao gồm", "kể cả"],
    "es": ["incluidos", "incluido", "incluida", "incluidas", "inclusive"],
    "pt": ["incluindo", "incluído", "incluídos", "inclusive"],
    "it": ["inclusi", "incluso", "inclusa", "compresi"],
    "fr": ["y compris", "compris", "inclus"],
    "ca": ["inclosos", "inclòs", "incloses", "incloent"],
    "ro": ["inclusiv", "inclus"],
    "pl": ["włącznie", "łącznie", "w tym"],
    "cs": ["včetně"],
    "sk": ["vrátane"],
    "sl": ["vključno", "vključuje"],
    "hr": ["uključujući", "uključeno"],
    "sr": ["укључујући", "укључено"],
    "bg": ["включително"],
    "ru": ["включительно", "включая"],
    "uk": ["включно", "включаючи"],
    "be": ["уключна", "улучаючы"],
    "hu": ["beleértve"],
    "fi": ["mukaan lukien", "mukaanluettuna"],
    "el": ["συμπεριλαμβανομένων", "συμπεριλαμβανομένου", "μαζί με"],
    "sq": ["përfshirë", "duke përfshirë"],
    "id": ["termasuk"],
    "ms": ["termasuk"],
    "tr": ["dahil", "dâhil"],
    "az": ["daxil olmaqla", "daxil"],
    "ka": ["ჩათვლით", "მათ შორის"],
    "hy": ["ներառյալ"],
    "fa": ["از جمله", "با احتساب"],
    "ur": ["بشمول", "سمیت"],
    "hi": ["सहित", "शामिल"],
    "bn": ["সহ", "অন্তর্ভুক্ত"],
    "ne": ["सहित", "समेत"],
    "si": ["ඇතුළුව", "සහිතව"],
    "ta": ["உட்பட"],
    "th": ["รวมถึง"],
    "ar": ["بما في ذلك", "بما فيها", "شاملاً", "شاملًا", "بمن فيهم", "بمن فيها"],
    "he": ["כולל"],
    "sw": ["ikiwemo", "ikiwa ni pamoja na", "pamoja na"],
    "ja": ["含む", "含める", "含めた"],
    "ko": ["포함"],
    "zh": ["含"],
}

_BRACKET_RE = re.compile(r"[(\uFF08]([^()\uFF08\uFF09]{1,60})[)\uFF09]")
_NUM_RE = re.compile(r"\d+")

# 「或」/「and」类并列词：出现在数字与后置排他标记之间时，是「N 或更少 / N and
# below」的包含式写法（如 bn「12 বছর বা কম」、tr「12 yaş ve altı」），不算排他。
OR_WORDS = {
    "en": ("or",), "de": ("oder",), "nl": ("of",), "sv": ("eller",),
    "da": ("eller",), "no": ("eller",), "af": ("of",), "es": ("o",),
    "pt": ("ou",), "it": ("o",), "fr": ("ou",), "ca": ("o",), "ro": ("sau",),
    "pl": ("lub",), "cs": ("nebo",), "sk": ("alebo",), "sl": ("ali",),
    "hr": ("ili",), "sr": ("или",), "bg": ("или",), "ru": ("или",),
    "uk": ("чи",), "be": ("або",), "hu": ("vagy",), "fi": ("tai",),
    "el": ("ή",), "sq": ("ose",), "id": ("atau",), "ms": ("atau",),
    "tr": ("veya", "ve"), "vi": ("hoặc",), "th": ("หรือ",), "hi": ("या",),
    "bn": ("বা",), "ne": ("वा",), "si": ("හෝ",), "ta": ("அல்லது",),
    "sw": ("au",), "he": ("או",), "fa": ("یا",), "ur": ("یا",),
    "ar": ("أو",), "ka": ("ან",), "hy": ("կամ",),
}

RATIONALE = {
    RULE: "REG442 牙膏公告 47 语人工终审（2026-12-23）：母版「12 岁以下（含 12 岁）」"
          "（含本数，≤12）在 de/nl/sv/da/no/af/ja/ko/vi 等 10 语写成「under 12"
          "（including 12）」类排他上界 + 含入括注，术语表与数字类判据全绿，只有"
          "「排他上界与含入括注并存」这一形状能抓。判据只看同一块内括注含含入标记"
          "且含数字 N、紧邻前文（≤46 字符）有排他上界指向同一 N 的情形；正确写法"
          "「N 及以下（含 N）」/«N and under (including N)»/「N歳以下（N歳を含む）」"
          "不含排他上界标记，不命中。词表按语向内置，未收语向跳过。",
}

_WIN = 46


def _token_hit(win, n, pre, post, orwords=()):
    """窗口内是否有绑定到同一数字 n 的排他上界标记。命中返回该标记。"""
    num = re.escape(n)
    for t in pre:
        pat = r"(?<!\w)(?:%s)(?!\w)[^\d]{0,20}(?<!\d)%s(?!\d)" % (re.escape(t), num)
        for mm in re.finditer(pat, win, re.UNICODE):
            before = win[max(0, mm.start() - 8):mm.start()]
            if any(re.search(r"(?<!\w)%s\s*$" % re.escape(ow), before)
                   for ow in orwords):
                continue                   # 「pari o inferiore a N」类包含式
            return t
    for t in post:
        pat = r"(?<!\d)%s(?!\d)([^\d]{0,16})%s(?!\w)" % (num, re.escape(t))
        for mm in re.finditer(pat, win, re.UNICODE):
            gap = mm.group(1).strip().lower()
            if any(ow in gap.split() for ow in orwords):
                continue                   # 「N 或更少 / N and below」包含式
            return t
    return None


def scan_block(lang, text):
    """返回本块命中的 (括注原串, 排他标记, 数字) 列表。"""
    hits = []
    pre = EXCL_PRE.get(lang, ())
    post = EXCL_POST.get(lang, ())
    incl = INCL.get(lang, ())
    orw = OR_WORDS.get(lang, ())
    if not pre and not post:
        return hits
    low = text.lower()
    for m in _BRACKET_RE.finditer(text):
        inner = low[m.start(1):m.end(1)]
        if not any(t in inner for t in incl):
            continue
        for nm in _NUM_RE.finditer(m.group(1)):
            n = nm.group(0)
            win = low[max(0, m.start() - _WIN):m.start()]
            tok = _token_hit(win, n, pre, post, orw)
            if tok:
                hits.append((m.group(0), tok, n))
    return hits


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            if not body:
                continue
            blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
            for bi, blk in enumerate(blocks, 1):
                for grp, tok, n in scan_block(lg, blk):
                    msg = ("年龄段上下界自相矛盾（块 %d）：括注「%s」说含 %s，"
                           "紧邻前文却用排他上界「%s %s」把 %s 排除在外；"
                           "含本数应写成「%s 及以下（含 %s）」类包含式"
                           % (bi, grp, n, tok, n, n, n, n))
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)