# -*- coding: utf-8 -*-
"""L10：保障措施条目误用反补贴/反倾销「实质损害」词族

贸易救济分三族：保障措施（严重损害 / serious injury）、反补贴与反倾销
（实质损害 / material injury）。保障措施条目的译文里若出现反补贴/反倾销
的损害词族，就是词族串用——本轮 REG365《保障措施条例》曾把 serious injury
误写成 material injury 一族，各语人工逐语排查后固化为本判据。

词形表在受控词表 `judge-forms`：key=`L10|material-injury|<lang>`，
value=禁用的「实质损害」词形（短语，大小写/换行容错），target=本族正确词；
`L10|allow|<lang>` 为同词形无关用法的上下文白名单。新增语向只加词表行，
不改插件逻辑。
"""
from plugins import _lexicon as LX

RULE = "L10"
RULES = [RULE]
PHASE = 70
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["frontmatter", "body"]}

RATIONALE = {
    RULE: "REG365《保障措施条例》48 语人工排查：保障措施制度法定要件是"
          "「严重损害（serious injury）」，反补贴/反倾销才用「实质损害"
          "（material injury）」；本轮译文把后者词族串进保障措施条目，"
          "属跨法规族术语误用。母版锚点识别法规族，仅对保障措施条目拦"
          "反补贴/反倾销损害词族；词形按语向入受控词表，可逐语增补。",
}

_SAFEGUARD_ANCHOR = "保障措施"
_CVD_ANCHOR = "反补贴"
_AD_ANCHOR = "反倾销"


def _zh_text(art):
    fm = art.fm("zh") or {}
    return "\n".join([
        str(fm.get("title") or ""),
        str(fm.get("excerpt") or ""),
        art.body("zh"),
    ])


def regime_of(zh_text):
    """母版 → 法规族：safeguard / remedy（反补贴·反倾销）/ other。"""
    if _SAFEGUARD_ANCHOR in zh_text:
        return "safeguard"
    if _CVD_ANCHOR in zh_text or _AD_ANCHOR in zh_text:
        return "remedy"
    return "other"


def _hit_spans(blob, form):
    """短语命中：空白容错、大小写不敏感；返回 [(命中串, 起始下标)]。"""
    return LX.hits(form, "phrase", blob)


def evaluate(zh_text, lang, blob, forbidden, allowed):
    """纯函数：返回该语向命中的禁用词形列表（去重保序）。

    forbidden: {lang: [词形]}；allowed: {lang: [放行短语]}。
    放行语境：禁用词形的某次出现整体落在放行短语 span 内，则该处不算命中。
    """
    regime = regime_of(zh_text)
    if regime != "safeguard":
        return []
    hits = []
    for frag in forbidden.get(lang, []):
        frag = (frag or "").strip()
        if not frag:
            continue
        spans = _hit_spans(blob, frag)
        if not spans:
            continue
        whitelisted = False
        for aphrase in allowed.get(lang, []):
            aphrase = (aphrase or "").strip()
            if not aphrase:
                continue
            a_spans = _hit_spans(blob, aphrase)
            for _w, w_start in a_spans:
                if any(w_start <= s and s + len(frag) <= w_start + len(aphrase)
                       for _h, s in spans):
                    whitelisted = True
                    break
            if whitelisted:
                break
        if not whitelisted:
            hits.append(frag)
    return hits


def run(view, emit):
    forbidden = LX.judge_map(view, RULE, "material-injury")
    allowed = LX.judge_map(view, RULE, "allow")
    for art in view.articles:
        zh = _zh_text(art)
        if regime_of(zh) != "safeguard":
            continue
        for lg in art.langs:
            fm = art.fm(lg) or {}
            blob = " ".join([
                str(fm.get("title") or ""),
                str(fm.get("excerpt") or ""),
                art.body(lg),
            ])
            hits = evaluate(zh, lg, blob, forbidden, allowed)
            if hits:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "保障措施条目误用反补贴/反倾销「实质损害」词族：%s；"
                     "保障措施应为「严重损害（serious injury）」"
                     % "、".join(hits))


