# -*- coding: utf-8 -*-
"""P37：罚款条款的金额不得裸写——译文同块必须出现人民币币种词形

REG297（GACC 令第 249 号《进出口食品安全管理办法》）48 语人工通读实证：
zh 母版 B165–B168（第六十八至七十一条）四款罚款均为「处 1 万元以下罚款」，
8 个语向（be/cs/ko/pl/ro/ru/sk/uk）把人民币译成裸金额——
`да 10 000.`(be)、`do 10 000.`(cs/pl)、`10,000 이하`(ko)、
`până la 10 000.`(ro)、`до 10 000.`(ru/uk)、`do výšky 10 000.`(sk)，
币种词整词丢失。当时 P32 全绿：P32 只查「金额误用外币」（euro/yen/рубл…），
不查「金额缺币种词」，裸金额恰好落在两条判据之间的盲区。

口径：
  * 以母版块为锚：块内出现「罚款」语境且含阿拉伯数字金额（数字紧邻 元/万
    等货币单位字）；条号、日期、批次号、比例等非罚款数字所在块不锚定；
  * 对齐块数不一致直接跳过，避免错位误报（与 R29/R31 同一约定）；
  * 译文同块命中本语人民币词形即放行。币种形的**唯一真源**是策略库
    `term-localization` 的 `yuan` 行（同语向可登记多个拼写变体行，如
    ro `yuan`/`iuan`、pl `juan`/`yuan`、sl `yuan`/`juan`）；匹配前统一
    NFD 剥离组合符号 + casefold，词干之后允许 ≤5 个本语字母的屈折后缀
    （juana / juanów / yuani / јуана / iuans …）；判据代码里不维护第二份
    硬编码人民币词表——硬编码必然漏，缺形只补词表；
  * 命中 forbidden-currency 外币词且邻近数字的，属 P32「误用外币」射程，
    本条不再重复报；
  * 未在 `yuan` 词表登记的语向跳过（不开空表硬判；新语向先补词表）；
  * `<!-- original -->` 标记块本身不参与判定。

已知误伤边界（实测登记，勿在判据里写死窄句式）：
  * ko 金额后接限定词（`10,000위안 이하`）：币种词在数字与限定词之间，
    子串包含即可命中，不要求数字紧贴币种；
  * ja 用汉字「元」（`1万元以下の罰金`）；vi 用 `nhân dân tệ`；
  * 「万元」「美元」等合法表述不误伤：本条只要求币种词在场，不限制币种种类；
  * 本语已把人民币成本币误译的情形由 P32 拦，本条不重复。
"""
import re
import unicodedata

from plugins import _lexicon

RULE = "P37"
RULES = [RULE]
PHASE = 60
CATEGORY = "numbers"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-01 REG297 48 语人工全文审核回流：zh 母版 B165–B168 四款"
          "罚款均为「处 1 万元以下罚款」，be/cs/ko/pl/ro/ru/sk/uk 八语把"
          "人民币译成裸金额（до 10 000. / do 10 000. / 10,000 이하 等），"
          "币种词整词丢失；P32 只拦「误用外币」，不拦「缺币种词」，裸金额"
          "当时机检全绿。本判据以母版「罚款 + 阿拉伯金额」块为锚，按同块序号"
          "对齐译文，译文块未见本语人民币词形即报 warning；外币邻近数字归 P32。"
          "币种形只认策略库 term-localization/yuan 登记行（同语向多变体并列），"
          "NFD 去符号 + casefold，词干后允许短屈折后缀；代码不另存硬编码词表。"
          "块数不一致跳过、未登记语向跳过、original 标记块跳过；ko 限定词"
          "后置、ja 用「元」、vi 用 nhân dân tệ 均按子串包含放行。",
}

# 阿拉伯金额：1 / 10 000 / 10,000 / 10.000（千分位点）；不匹配纯年份以外的串。
_AMOUNT_RE = re.compile(r"\d[\d  ,.]*\d|\d")
# 数字紧邻货币单位字（元 / 万）：锚定「金额」而非「条号/日期/比例」。
_UNIT_NEAR_RE = re.compile(r"\d[\d  ,.]{0,8}[元万]|[元万][\d  ,.]{0,8}\d")
_ORIGINAL_MARKER = "<!-- original -->"
# 屈折后缀：词干之后允许的本语字母长度上限（-a/-ów/-i/-ов/-ан 等变格尾）。
_TOKEN_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_SUFFIX_MAX = 5


def _norm(text):
    """NFD 剥离组合符号后 casefold；希腊语 ώ/ώ、俄语 ё/е 类可比对。"""
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


def anchored(zh):
    """母版块是否属于「罚款 + 阿拉伯金额」条款。"""
    if not zh or "罚款" not in zh:
        return False
    if not _AMOUNT_RE.search(zh):
        return False
    return bool(_UNIT_NEAR_RE.search(zh))


def _split_forms(raw):
    """词形输入规整为列表：兼容登记行列表、单串、串内 | 分隔变体。"""
    if raw is None:
        return []
    if isinstance(raw, str):
        parts = [raw]
    else:
        parts = [str(x) for x in raw]
    out = []
    for p in parts:
        out.extend(x.strip() for x in re.split(r"[|/]", p) if x.strip())
    return out


def _yuan_hit(forms, text):
    """文本是否命中任一登记人民币词形（子串或词干 + 屈折后缀）。

    词形全部来自策略库 `term-localization/yuan`；这里只做归一化与短后缀
    容忍，不内置任何人民币拼写常量。
    """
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


def _foreign_hit(foreign, text):
    """外币词邻近数字即命中（与 P32 同一邻近口径；同形词由 P32 跳过）。"""
    for words in foreign.values():
        for w in words:
            m = re.search(re.escape(w), text, re.I)
            if not m:
                continue
            start, end = m.start(), m.end()
            if re.search(r"\d", text[max(0, start - 3):start]) or \
                    re.search(r"\d", text[end:end + 3]):
                return True
    return False


def evaluate(mblocks, tblocks, yuan_map, foreign, lang, slug):
    """纯函数：返回 [(severity, where, detail)]，便于自检臂直测。"""
    out = []
    forms = _split_forms(yuan_map.get(lang))
    if not forms or len(mblocks) != len(tblocks):
        return out
    for i, (zh, other) in enumerate(zip(mblocks, tblocks)):
        if not anchored(zh):
            continue
        text = other or ""
        if _ORIGINAL_MARKER in text:
            continue
        if _yuan_hit(forms, text) or _foreign_hit(foreign, text):
            continue
        out.append(("warning", "%s/%s" % (lang, slug),
                    "正文第%d块母版为罚款金额条款（…元罚款）；译文该块未见"
                    "本语人民币币种词形（%s），金额疑似裸写，请回读补回币种单位"
                    % (i + 1, " / ".join(str(f) for f in forms)[:70])))
    return out


def run(view, emit):
    # 直接取原始行按语向分组：term-localization 整形层同语向后写覆盖先写，
    # 而同语向的多个拼写变体行（ro yuan/iuan 等）必须全部参与匹配。
    yuan = {}
    for r in _lexicon.rows(view, "term-localization"):
        if str(r.get("key") or "") != "yuan":
            continue
        yuan.setdefault(str(r.get("value") or ""), []).append(
            str(r.get("target") or ""))
    foreign = _lexicon.forbidden_currency(view)
    for art in view.articles:
        ml = art.master_lang
        if not ml or ml not in art.parsed:
            continue
        zb = art.blocks(ml)
        for lg in sorted(k for k in art.parsed if k != ml):
            for severity, where, detail in evaluate(
                    zb, art.blocks(lg), yuan, foreign, lg, art.slug):
                emit(RULE, severity, where, detail)


