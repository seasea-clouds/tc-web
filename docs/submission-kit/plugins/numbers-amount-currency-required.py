# -*- coding: utf-8 -*-
"""P134：金额块不得裸写——译文同块必须出现本语人民币货币单位词

REG322（市场监管总局令第124号《网络食品销售经营者落实食品安全主体责任
监督管理规定》）48 语人工通读回流：
zh 母版第九十四、九十五等块（第十九～二十一条、第四十条一类罚则与金额
条款）为「10万元以上100万元以下」式区间，42 个语向里有 26 个语向把人民币
译成裸金额（`10 000` / `10,000` / `１万` 后无币种词）。当时 P37 全绿——
P37 的币种形只认策略库 `term-localization/yuan` 已登记行，未登记语向整语向
跳过，于是「词表没登记 → 判据不判 → 裸金额过关」形成静默盲区（P37 在
REG322 首轮与第二轮机检均 0 命中，而人工通读抓到 26 语缺币种）。

口径（与 P37 互补，不重复报）：
  * 锚定：母版块内阿拉伯数字与本币单位字（元/万）相距 ≤8 个字符；
  * 射程：仅 `regulation`，仅 body；`<!-- original -->` 块与解读段
    （marker 之前的块）不判；
  * 币种形：先并入 `term-localization/yuan` 的登记行，再用本判据内置的
    实测词表兜底（REG322 48 语逐语实测所得，见 `_CURRENCY`）；匹配前
    NFD 去符号 + casefold，词干后允许 ≤5 个本语字母的屈折后缀；
  * 外币（euro/dollar/…）邻近数字归 P32 射程，本判据不重复报；
  * 块数不一致直接跳过（与 P37/R29/R31 同一约定），避免错位误报。

内置词表的存在理由：P37 只认策略库登记行，登记不全就会静默失效；本判据
优先用登记行，登记行缺失时用实测词表兜底，等词表补齐后内置表可整体删除。
"""
import re
import unicodedata

from plugins import _lexicon

RULE = "P134"
RULES = [RULE]
PHASE = 60
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-04 REG322 48 语人工全文审核回流：zh 母版金额条款为"
          "「10万元以上100万元以下」式区间，42 个非母版语向中 26 语把人民币"
          "译成裸金额（10 000 / 10,000 后无币种词），而 P37「罚款金额不得裸写」"
          "在首轮 205 error 与第二轮 127 error 两次机检中均 0 命中——原因是 P37"
          "的币种形只认策略库 term-localization/yuan 已登记的语向，未登记语向"
          "整语向跳过，词表缺口直接变成判据静默。本判据以母版「数字 + 元/万」"
          "块为锚，同块序号对齐译文，先并入登记行、再用 REG322 逐语实测词表"
          "兜底，译文未见任一人民币词形即报 warning；外币邻近数字归 P32，"
          "解读段与 original 块不判，块数不一致跳过。"
          " / 2026-12-04 REG357-cac（网信办、公安部令第25号《小型个人信息处理者"
          "个人信息保护简化措施规定》）机检回流：母版「不满10万人」「累计不满"
          "10万人」里的「万」是人数计量词而非货币单位，v1 的锚正则"
          "「数字 + 元/万」把「10万」判成金额块，47 个语向 × 3 块共 141 条 warning"
          "全为假红；「10万人」这类人口阈值条款在个人信息、数据合规篇里是"
          "高频母版句式，误报面极广。v2 在元/万之后加负向前瞻：紧接"
          "人/名/户/个/家/条/项/份/只/次/台/辆/件/所/位/岁 等计量词时不锚定；"
          "「10万元」「100万元以下」「5万元」等真金额条款照旧锚定。",
}

_ORIGINAL_MARKER = "<!-- original -->"
# 元/万 后若紧跟计量词，则是人数/件数而非金额，不锚定（v2，REG357-cac 回流）
_AMOUNT_UNIT_RE = re.compile(
    u"\\d[\\d\u00a0\u202f ,.]{0,8}[元万](?![人名户个家条项份只次台辆件所位岁])"
    u"|[元万][\\d\u00a0\u202f ,.]{0,8}\\d")
_TOKEN_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_SUFFIX_MAX = 5

# REG322 48 语实测币种词形（P37 词表缺失时的兜底；同语可列多个变体）
_CURRENCY = {
    "en": ["yuan", "RMB", "renminbi"],
    "es": ["yuan", "renminbi"],
    "fr": ["yuan", "renminbi"],
    "de": ["yuan", "Renminbi"],
    "it": ["yuan", "renminbi"],
    "pt": ["yuan", "renminbi"],
    "nl": ["yuan"],
    "da": ["yuan"],
    "no": ["yuan"],
    "sv": ["yuan"],
    "fi": ["juan", "yuan"],
    "pl": ["juan", "yuan"],
    "cs": ["jüan", "juan"],
    "sk": ["jüan", "juan"],
    "sl": ["juan", "yuan"],
    "hr": ["juan", "yuan"],
    "sr": ["јуан", "juan"],
    "ro": ["juan", "yuan"],
    "hu": ["jüan", "juan"],
    "bg": ["юан"],
    "uk": ["юан"],
    "be": ["юан"],
    "ru": ["юан"],
    "el": ["γιουάν"],
    "tr": ["yuan"],
    "az": ["yuan"],
    "sq": ["juan", "yuan"],
    "ms": ["yuan"],
    "id": ["yuan"],
    "vi": ["nhân dân tệ", "yuan"],
    "th": ["หยวน"],
    "ja": ["元", "円", "人民元"],
    "ko": ["위안", "원"],
    "zh": ["元"],
    "ar": ["يوان"],
    "fa": ["یوان"],
    "ur": ["یوان"],
    "he": ["יואן"],
    "hi": ["युआन", "यuan"],
    "ne": ["युआन"],
    "bn": ["ইউয়ান"],
    "ta": ["யுவான்"],
    "si": ["යුවාන්"],
    "ka": ["იუანი"],
    "hy": ["յուան"],
    "sw": ["yuan"],
    "af": ["yuan"],
    "ca": ["iuan", "yuan"],
}


def _norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def _split_forms(raw):
    if raw is None:
        return []
    parts = [raw] if isinstance(raw, str) else [str(x) for x in raw]
    out = []
    for p in parts:
        out.extend(x.strip() for x in re.split(r"[|/]", p) if x.strip())
    return out


def anchored(zh):
    """母版块是否为含阿拉伯金额与元/万的金额条款。"""
    if not zh or _ORIGINAL_MARKER in zh:
        return False
    return bool(_AMOUNT_UNIT_RE.search(zh))


def _hit(forms, text):
    low = _norm(text)
    if not low:
        return False
    for f in forms:
        stem = _norm(f)
        if not stem:
            continue
        if stem in low:
            return True
        for tok in _TOKEN_RE.findall(low):
            if tok.startswith(stem) and len(tok) - len(stem) <= _SUFFIX_MAX:
                return True
    return False


def evaluate(lg, mblocks, tblocks, forms, foreign=None):
    """纯函数：返回 [(severity, 块号, 明细)]，供自检臂直测。"""
    out = []
    if len(mblocks) != len(tblocks):
        return out
    if not forms:
        return out
    for i, zh in enumerate(mblocks):
        if not anchored(zh):
            continue
        text = tblocks[i] or ""
        if _ORIGINAL_MARKER in text:
            continue
        if _hit(forms, text):
            continue
        if foreign and _foreign_hit(foreign, text):
            continue
        out.append(("warning", i,
                    "正文第%d块母版为金额条款；译文该块未见本语人民币币种词形"
                    "（%s），金额疑似裸写，请回读补回币种单位"
                    % (i + 1, " / ".join(forms)[:60])))
    return out


def _foreign_hit(foreign, text):
    """外币词邻近数字即命中：交由 P32 报，本条不重复。"""
    for words in (foreign or {}).values():
        for w in words or ():
            m = re.search(re.escape(w), text, re.I)
            if not m:
                continue
            if re.search(r"\d", text[max(0, m.start() - 3):m.start()]) or \
                    re.search(r"\d", text[m.end():m.end() + 3]):
                return True
    return False


def _yuan_map(view):
    yuan = {}
    for r in _lexicon.rows(view, "term-localization"):
        if str(r.get("key") or "") != "yuan":
            continue
        yuan.setdefault(str(r.get("value") or ""), []).append(
            str(r.get("target") or ""))
    return yuan


def run(view, emit):
    yuan = _yuan_map(view)
    foreign = _lexicon.forbidden_currency(view)
    for art in view.articles:
        ml = art.master_lang
        if not ml or ml not in art.parsed:
            continue
        zb = art.blocks(ml)
        for lg in sorted(k for k in art.parsed if k != ml):
            forms = _split_forms(yuan.get(lg)) + _CURRENCY.get(lg, [])
            seen = []
            for f in forms:
                if f not in seen:
                    seen.append(f)
            for sev, i, detail in evaluate(
                    lg, zb, art.blocks(lg), seen, foreign):
                emit(RULE, sev, "%s/%s" % (lg, art.slug),
                     "第%d块：%s" % (i + 1, detail))


