# -*- coding: utf-8 -*-
"""P103：同块本语俗名与拉丁学名指向不一致（已知错形表命中）

法规原文的检疫性有害生物/商品名是「本语俗名 ＋ 官方拉丁学名」形状。译稿
把拉丁学名逐字保住、本语俗名却写成近缘物种或另一事物时，读者看到的名字
与括号里的学名不是同一个东西——P65 只查「学名在不在」，学名在就全绿；
P31 只查「英文照抄没本地化」，本语词写错了它看不见；P64 只查「正误两形
同篇并见」，全篇一致写错时一声不响。三道路线全部漏过，故另立本条。

判据口径（窄口径，只认实证）：
  * 块内出现拉丁学名（属名在 latin-taxon 词表内，或「属名 种加词」整串在
    zh 母版里逐字出现——与 P30 的学名识别同一套）；
  * 同块本语正文命中 `term-variant` 里 meta.kind=taxon-vernacular 的**错形**；
  * 两条同时满足才报，档位 warning（俗名用词仍可能属方言/异体，人工裁定）；
  * `<!-- original -->` 块、命中 official-en-literal 的英文声明块豁免（那两块
    本来就没有本语俗名可比）；拉丁学名本身不参与词形匹配。

错形/正形对存 `data/glossary.db` 的 `term-variant`（key=语向，value=错形，
target=正形，meta.kind=taxon-vernacular），增补语向只改库、不改代码。
"""
import json
import re

from core.consts import SCI_BINOMIAL_RE, SCI_STOPWORDS
from plugins import _lexicon

RULE = "P103"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["body"]
SEVERITY = "warning"
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

KIND = "taxon-vernacular"

_GENUS_RE = re.compile(r"\b[A-Z][A-Za-z\-]{2,}\b")

RATIONALE = {
    RULE: "REG225（2026-11-25，GACC 公告 2025 年第 225 号 进口瑞典燕麦）阶段 4 "
                    "人工全文审核实测：he 全篇 15 个正文块把「燕麦」译成 שיפון（黑麦），"
                    "共 19 处（含阴性配合），而同一块的学名 Avena sativa 逐字在位；"
                    "hi 5 处把「进口」写成 आयत（矩形，应为 आयात）；th 1 处把「动物粪便」"
                    "写成 สัตว์ขี้（应为 มูลสัตว์）。三语机检全绿：P65 只判学名在不在、"
                    "P31 只判英文照抄、P64 只判同篇正误并见——「学名正确、本语俗名错成"
                    "近缘物种/另一事物」没有判据。本条把已实证的错形收进 term-variant，"
                    "按「同块学名 ＋ 错形」两条同时成立才报，只收实证、不做全语种泛化。",
}


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", body or "") if b.strip()]


def _taxon_pairs(view):
    """语向 → ((错形, 正形), ...)；只取 meta.kind=taxon-vernacular 的行。"""
    out = {}
    for r in _lexicon.rows(view, "term-variant"):
        raw = r.get("meta_json") or "{}"
        try:
            meta = json.loads(raw)
        except (TypeError, ValueError):
            continue
        if meta.get("kind") != KIND:
            continue
        wrong, right = str(r.get("value") or ""), str(r.get("target") or "")
        if wrong and right:
            out.setdefault(str(r.get("key") or ""), []).append((wrong, right))
    return out


def _declared_block(blk, official_rx):
    """`<!-- original -->` 块、命中官方英文声明整句的块：无本语俗名可比，豁免。"""
    if "<!-- original -->" in blk:
        return True
    return bool(official_rx is not None and official_rx.search(blk))


def _taxon_in_block(blk, taxa, master):
    """块内是否出现拉丁学名；返回命中串（空串＝没有）。

    两条来源与 P30 一致：属名在 latin-taxon 词表内（结构可判），或
    「属名 种加词」整串在 zh 母版里逐字存在（词表没收的新属名）。
    """
    for g, e in SCI_BINOMIAL_RE.findall(blk):
        if g in SCI_STOPWORDS or e in SCI_STOPWORDS:
            continue
        pair = "%s %s" % (g, e)
        if g.lower() in taxa or (master and pair in master):
            return pair
    for m in _GENUS_RE.finditer(blk):
        if m.group(0).lower() in taxa:
            return m.group(0)
    return ""


def scan_block(blk, lg, pairs, taxa, master, official_rx=None):
    """纯函数：返回 [(错形, 正形, 学名)]；自检臂直接调它做正反例断言。"""
    if not pairs or _declared_block(blk, official_rx):
        return []
    taxon = _taxon_in_block(blk, taxa, master)
    if not taxon:
        return []
    out = []
    for wrong, right in pairs:
        pat = _lexicon.term_rx(wrong, lg, loose=True)
        if pat is not None and pat.search(blk):
            out.append((wrong, right, taxon))
    return out


def run(view, emit):
    _lexicon.set_official_en(view)
    official = _lexicon.official_en()
    taxa = _lexicon.latin_taxon(view)
    pairs_by_lang = _taxon_pairs(view)
    for art in view.articles:
        master = art.master_body or ""
        for lg in sorted(art.parsed):
            pairs = pairs_by_lang.get(lg, ())
            if not pairs:
                continue
            for i, blk in enumerate(_blocks(art.body(lg) or ""), 1):
                for wrong, right, taxon in scan_block(
                        blk, lg, pairs, taxa, master, official):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "第%d块本语俗名与拉丁学名 %s 指向不一致：%r 命中已知错形"
                         "（应为 %r）" % (i, taxon, wrong, right))


def review(finding, view):
    return finding
