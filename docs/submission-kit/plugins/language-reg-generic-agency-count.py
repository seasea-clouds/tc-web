# -*- coding: utf-8 -*-
"""P116：法规解读首块「数量词 + 泛称机构词」泛称三机构（warning）

REG341（NMPA 2026 年第 112 号公告）九语（bg/hr/ka/ko/ms/sk/sl/sr/uk）解读
首块把母版三家机构全称泛化成「三部门/三机构」：Трите национални администрации
/ Tri nacionalna tijela / სამი ეროვნული უწყება / 세 부처 / Tiga agensi
kebangsaan / Tri národné orgány / Tri nacionalna telesa / Три национална
тела / Три державні відомства——监管主体被压缩成数量词加泛称，既有机检全绿。
本条只在 `<!-- original -->` 之前的解读首块命中「数量词 + 泛称机构词」且块内
未出现 NMPA/NHC/NATCM 等机构缩写时报 warning；出现全称/缩写的块不判。
"""
import re

RULE = "P119"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG341 九语（bg/hr/ka/ko/ms/sk/sl/sr/uk）人工逐语审计实证：解读首块"
           "把母版三家机构（国家药监局、国家卫生健康委、国家中医药管理局）全称"
           "泛写成「三部门/三机构」——Трите национални администрации、"
           "Tri nacionalna tijela、სამი ეროვნული უწყება、세 부처、"
           "Tiga agensi kebangsaan、Tri národné orgány、Tri nacionalna "
           "telesa、Три национална тела、Три державні відомства；机检 P 系全绿，"
           "只能逐语直读抓。监管主体被数量词加泛称代替，读者无法识别实际发文"
           "机关。定 warning：避免对存量已交付条目造成大面积假红，编写者逐条"
           "裁定回读；块内已出现 NMPA/NHC/NATCM/GACC/SAMR/CNIPA/MARA 等机构"
           "缩写或全称字样时不判。zh 母版是权威基准，跳过 zh。"
           "v2（REG374 回流 2026-12-08）：bg 解读首块「преработени са три пъти "
           "през 2010, 2016 и 2019 г. … от Министерството на здравеопазването」"
           "被 tri（三，指修订三次）与 министерств（部，指真实发文机关）异地"
           "同时命中判红。真实缺陷形状是「三＋部门/机构」紧邻短语；改为要求"
           "数量词与泛称机构词跨度 ≤30 字符，相隔过远不再判。"
           "v3（REG438 回流 2026-12-14）：ka 数量词 `სამი` 加尾部负前瞻 "
           "`(?!ნისტრო)`——`სამინისტრო`（部/部委）内含「სამი」，块内又有 "
           "`უწყებ`（部门）时构成「三＋部门」假阳（财政部 `ფინანსთა "
           "სამინისტრომ` 实测）。全库 990 份 ka 稿反证：`სამი` 3036 次，"
           "1186 次系部委词内子串（全部排除），独立数量词 1850 次全保留。",
}

_MARK = "<!-- original -->"

# 数量词（三），按语向词干；casefold 子串/词界匹配
# ka `სამი` 带尾部负前瞻 `(?!ნისტრო)`：`სამინისტრო*`（部/部委）内含「სამი」，
# 与同块 `უწყებ`（部门）即构成「三＋部门」假阳（REG438 财政部 `ფინანსთა
# სამინისტრომ` 实测）。全库 990 份 ka 稿：`სამი` 3036 次中 1186 次属部委词内
# 子串，负前瞻只排除这 1186 次，独立数量词 1850 次全部保留。
_QTY = [
    r"three", r"tres", r"três", r"trois", r"drei", r"drie", r"tre\b",
    r"kolme", r"trei", r"trzy", r"három", r"tři", r"üç", r"τρεις", r"τρία",
    r"ثلاثة", r"سه", r"שלוש", r"तीन", r"তিন", r"மூன்று", r"สาม", r"\bba\b",
    r"tatu", r"երեք", r"තුන", r"تین",
    r"трите", r"три\b", r"tri\b", r"세", r"三", r"სამი(?!ნისტრო)", r"tiga",
]

# 泛称机构词干（casefold 子串）
_AGENCY = [
    "agencies", "agensi", "bodies", "departments", "administrations",
    "administration", "institutions", "institucije", "organ", "organy",
    "orgánů", "orgány", "tijela", "telesa", "тела", "organa", "органи",
    "учреждени", "ведомств", "відомств", "администрац", "министерств",
    "부처", "기관", "机构", "部门", "უწყებ", "órganos", "organe",
]

# 已写明的发文机构缩写/全称（出现即不判）
_ISSUER = [
    "nmpa", "nhc", "natcm", "gacc", "samr", "cnipa", "mara", "mee",
    "mps", "aqsiq", "国家药品监督管理局", "国家卫生健康委员会", "国家中医药管理局",
    "海关总署", "市场监管总局", "农业农村部",
]

def _qty_pat(tok):
    """纯拉丁数量词干强制双词界，杜绝在无关词内部子串误命中。

    REG354 实证（2026-12-03）：fr「l'administration nationale **statue** sous 15
    jours」被 `tatu`（斯瓦希里语三）子串命中、ro「valabilă în**tre** 2 și 5 ani」
    被 `tre`（意大利语三）命中——两者块内既无「三」义也无三家机构，是纯子串假阳。
    原表部分词干只带尾词界（`tre\b`），前缀不设界，故 `între` 仍中。此处剥掉
    词干自带的 \b、统一按 `[A-Za-z]+` 重加 `\b…\b`；非拉丁（西里尔/天城/阿拉伯/
    CJK/希腊）词干保持原样（其词界语义不同，且本条误命中实证均来自拉丁词干）。
    """
    core = tok.replace(r"\b", "").strip()
    if re.fullmatch(r"[A-Za-z]+", core):
        return r"\b%s\b" % core
    return tok


_QTY_RE = re.compile("|".join(_qty_pat(x) for x in _QTY), re.I)


def _first_interpret_block(body):
    idx = body.find(_MARK)
    head = body[:idx] if idx >= 0 else body
    for b in head.split("\n\n"):
        s = b.strip()
        if s:
            return s
    return ""


_SPAN = 30  # 数量词与泛称机构词的最大字符跨度（v2 相邻性）


def _triggers(block):
    """纯函数：首块是否构成「三＋部门/机构」泛称；返回命中说明或 None。"""
    low = (block or "").casefold()
    if not low:
        return None
    if any(tok in low for tok in _ISSUER):
        return None
    qpos, apost = [], []
    for m in _QTY_RE.finditer(low):
        qpos.append((m.start(), m.end()))
    for stem in _AGENCY:
        p = low.find(stem)
        while p != -1:
            apost.append((p, p + len(stem)))
            p = low.find(stem, p + 1)
    if not qpos or not apost:
        return None
    for qs, qe in qpos:
        for as_, ae in apost:
            gap = as_ - qe if as_ >= qe else qs - ae
            if gap <= _SPAN:
                return "数量词 %d-%d 与机构词 %d-%d 相距 %d 字符" % (
                    qs, qe, as_, ae, gap)
    return None


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            body = art.body(lg) or ""
            if not body:
                continue
            block = _first_interpret_block(body)
            if not block:
                continue
            if _triggers(block):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "解读首块用「数量词+泛称机构词」代替三家发文机构全称"
                     "（如三部门/三机构）：监管主体未落实到具体机关，须回读"
                     "母版补齐三家机构全称")


