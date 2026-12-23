# -*- coding: utf-8 -*-
"""P138：契约禁用形的非锚块条件化（REG311 sw 建议）

S08 的 forbid/forbid_re 只在**锚块**判定（与 require 同射程）。REG311（食品
安全法实施条例）sw 把「备案」译成 `tangazo`（公告义）共 11 处，分布在
Kifungu 11/14/25/39/40/68/72 等**非锚块**——declaration-not-announcement
契约的 forbid 带 `forbid_licensed_by: {sw: 公告}`，但锚块只覆盖其中一处，
机检 0 报；这 11 处是 audit_prep 的「全篇 forbid 命中」疑点提示人工回读母版
才确认的。锚块只覆盖语义域的一小部分，「申报/备案/公告」同段并存是法规常态，
非锚块的语义错译完全依赖 48 语逐篇通读，人力成本随篇目线性增长。

## 判据口径（探针 tmp/p138_probe.py：当前存量 29 处真阳候选，REG311 的
11 处已清账；af 8 / sw 7 / th 14 全部为「非锚块公告义词形」类）

契约可选键 `nonanchor_trigger`（zh 正则串/列表，契约级数据，臂自洽）：
  对该契约的每个 forbid 语向，**非锚块** idx 满足：
    ① 母版同序号块命中 `nonanchor_trigger` 正则（申报/备案语义族）；
    ② 母版同块不含该契约 `forbid_licensed_by` 的任何授权来源词（公告/
       公布——母版自己在讲公告时，译文公告义词形合法）；
    ③ 译文同块命中 forbid（casefold 子串）或 forbid_re（词边界正则）；
  → 报 **warning**（报告清单层：存量 29 处不追溯，新篇命中须逐语直读
  回读 zh 原文定 KEEP/REVERT——原译本土化选择 ≠ 错误）。

许可词复用 forbid_licensed_by 的值集（它本来就是「母版来源词」语义）；
不引入第二张许可词表。未登记 `nonanchor_trigger` 的契约行为不变（S08
锚块判定照旧），本条对它们零输出——增量回流按契约逐个登记。

## 按语向授权词 forbid_licensed_by_lang（REG388 回流）
全局 forbid_licensed_by 的值集对**所有** forbid 语向合并生效；某些
「母版来源词」只在某一语向构成同形合法（sw 的 matangazo 兼表「直播」，
而 th 的 ประกาศ 仍是公告义），全局加「直播」会误放行 th 真错。契约可选键
 `forbid_licensed_by_lang`: {lang: [词...]} 只对声明语向追加授权来源词；
未声明语向与本键缺省时行为逐字不变。
"""
from __future__ import annotations

import re

from plugins._glossary import _blocks, _gloss_pats

RULE = "P138"
RULES = [RULE]
PHASE = 30
CATEGORY = "glossary"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "glossary"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG311 sw 把「备案」译成公告义 tangazo 11 处全在非锚块，S08 "
          "锚块射程 0 报，靠 audit_prep 疑点人工回读才抓出。本条把 forbid "
          "词形检查条件化扩展到非锚块：母版同块含契约登记的触发族"
          "（nonanchor_trigger，如 申报|备案）且不含 forbid_licensed_by "
          "授权词（公告/公布）时，译文块命中 forbid 即报 warning。"
          "探针存量 29 处候选（af/sw/th 公告义词形），warning 档"
          "不追溯，新篇命中须逐语直读回读 zh 原文定性。"
          "v2（REG388 回流 2026-12-06）：sw 的 matangazo 兼表「直播/直播间」，"
          "母版同块含「备案」但不含「公告」时稳定假阳。新增按语向授权词"
          "forbid_licensed_by_lang，只对声明语向追加授权来源词——sw 加「直播」"
          "放行本义，th 等未声明语向照旧报红，不全局放宽。",
}


def evaluate(base_blocks, loc_blocks, t, trigger_re, lic_extra=None,
            lang_lic=None):
    """纯函数：{lg: [(块号从 1, 命中词形)]}；供自检臂直测。

    lic_extra：调用方补充的授权来源词（一般留 None——许可词统一取契约
    forbid_licensed_by 值集，不引入第二张许可词表）。
    lang_lic：{lang: [词...]}，按语向追加的授权来源词；只对该语向生效。
    REG388：sw 的 matangazo 同形表「直播」，母版含「直播」时合法；
    不可全局化，否则 th 的公告义词形被误放行。
    """
    anchor = str(t.get("zh") or "").strip()
    if not anchor or trigger_re is None:
        return {}
    scope = str(t.get("scope") or "block").strip().lower()
    if scope == "all":
        idxs = {i for i, b in enumerate(base_blocks) if anchor in b}
    else:
        first = next((i for i, b in enumerate(base_blocks) if anchor in b),
                     None)
        idxs = set() if first is None else {first}
    forb = t.get("forbid") or {}
    forb_re = t.get("forbid_re") or {}
    lic = set(lic_extra or ())
    for v in (t.get("forbid_licensed_by") or {}).values():
        if isinstance(v, str):
            lic.add(v)
        else:
            lic.update(v or [])
    out = {}
    for lg in sorted(set(list(forb) + list(forb_re))):
        my_lic = set(lic)
        for v in ((lang_lic or {}).get(lg) or ()):
            my_lic.add(v if isinstance(v, str) else str(v))
        blocks = loc_blocks.get(lg)
        if not blocks:
            continue
        banned = _gloss_pats(forb, lg)
        banned_re = _gloss_pats(forb_re, lg)
        for idx, raw in enumerate(blocks):
            if idx in idxs or idx >= len(base_blocks):
                continue
            zhb = base_blocks[idx]
            if not trigger_re.search(zhb):
                continue
            if any(w in zhb for w in my_lic):
                continue
            hit = None
            cf = raw.casefold()
            for p in banned:
                if p.casefold() in cf:
                    hit = p
                    break
            if not hit:
                for p in banned_re:
                    try:
                        if re.search(p, raw):
                            hit = p
                            break
                    except re.error:
                        continue
            if hit:
                out.setdefault(lg, []).append((idx + 1, hit))
    return out


def run(view, emit):
    ctx = getattr(view, "ctx", None)
    spec = getattr(ctx, "glossary", None) if ctx is not None else None
    if not spec:
        return
    terms = spec.get("terms") if isinstance(spec, dict) else spec
    if not isinstance(terms, list):
        return
    for art in view.articles:
        parsed = art.parsed
        anchor_lang = ("zh" if "zh" in parsed else
                       "en" if "en" in parsed else
                       (sorted(parsed)[0] if parsed else None))
        if not anchor_lang:
            continue
        base_blocks = _blocks(parsed[anchor_lang][1])
        loc_blocks = dict((lg, _blocks(parsed[lg][1])) for lg in parsed)
        slug = art.slug
        for t in terms:
            if not isinstance(t, dict):
                continue
            trig = t.get("nonanchor_trigger")
            if not trig:
                continue
            trig_s = trig if isinstance(trig, str) else "|".join(
                str(x) for x in trig)
            try:
                trigger_re = re.compile(trig_s)
            except re.error:
                emit(RULE, "error", slug,
                     "术语契约配置错误：%s 的 nonanchor_trigger 正则无效：%r"
                     % (t.get("id"), trig_s))
                continue
            res = evaluate(base_blocks, loc_blocks, t, trigger_re,
                           lang_lic=t.get("forbid_licensed_by_lang"))
            for lg, rows in res.items():
                shown = rows[:6]
                tail = ("；等共 %d 块" % len(rows) if len(rows) > 6 else "")
                emit(RULE, SEVERITY, "%s/%s" % (lg, slug),
                     "契约 %s 禁用形出现在非锚块（母版同块含触发族「%s」且无"
                     "授权来源词）：第%s块 命中 %s%s——逐语直读回读 zh 原文"
                     "定性（原译本土化选择不一定是错）"
                     % (t.get("id"), trig_s[:20],
                        ",".join(str(n) for n, _ in shown),
                        " / ".join(f for _, f in shown[:3]), tail))


