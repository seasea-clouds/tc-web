# -*- coding: utf-8 -*-
"""P152：法规正文关键语义锚点词形守卫（方向反转 / 合格歧义 / 词首错拼）

REG400《海关进出境动物和动物遗传物质检验检疫监督管理办法》47 语逐语全文
审计实证三族**机检全绿但语义反转/错写**的错误，现有判据均不在射程：

  ① 方向反转：id / nl / vi 第 8 条把「输华动物和遗传物质生产、加工、存放
     企业」译成「在中国境内的企业」（di Tiongkok / in China / tại Trung
     Quốc），而同一篇解读段却用「对华出口」介词——同语内部自相矛盾。
     P137 只管**标题**方向，正文第 8 条无人守。
  ② 合格歧义：ru 第 15/24 条把「检验检疫合格」译成
     `с положительным результатом`（检出阳性），与同语下句「不合格」形成
     相反对照。R48 只查解读段要件锚点，正文合格表述无人守。
  ③ 词首错拼：sl 第 2 条 `živalskim garskim materialom`（正形 genskim）。
     P107 只比对共享前 4 / 后 3 字符的近形词，词首差异（gar/gen）不在射程。

判据口径：
  * 词表 `judge-forms`，key `P152|<role>|<lang>`，target = 母版中文锚词；
    value = 该语**错误词形**。放行集用同 role 加后缀 `-good` 登记正形；
  * 母版块含锚词才检查译文同序号块（块数由 P22 保证一致），块级对齐
    避免把其他条款中合法的同形词误伤；
  * 命中错误词形、且该块没有任何登记正形 → warning；正形在位即放行
    （改稿只改一半时正形仍在，交人工复核而非直接判红）；
  * 未登记语向/锚点不判（宁宽勿误杀，靠语料增量补形）。

档位 warning：语义反转是实质错误，但词形表按语向增量维护，存量篇目
未登记语向不能因缺表而漏判；登记语向的真错误稳定报红，人工据报告修复。
"""
from plugins import _lexicon

RULE = "P152"
RULES = [RULE]
PHASE = 60
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG400 47 语逐语全文审计实证三族机检盲区：id/nl/vi 第 8 条"
          "「输华企业」误作「境内企业」（与同语解读段自相矛盾，P137 只管标题）；"
          "ru 第 15/24 条「检验检疫合格」误作 `с положительным результатом`"
          "（检出阳性，与下句「不合格」相反）；sl 第 2 条 `garskim` 词首错拼"
          "（P107 只查共享前后缀的近形词，词首差异漏检）。母版锚词定位同序号"
          "正文块，命中登记错误词形且无登记正形即 warning；未配语向不判。"
          "词形入 judge-forms（P152|<role>|<lang> / -good 放行集），新增错误"
          "族只加行不改代码。",
}

_GOOD_SUFFIX = "-good"


def _specs(rows, lang):
    """按 role 聚合 {anchor, bad:[], good:[]}，只取指定语向。"""
    out = {}
    for r in rows:
        if r["lang"] != lang:
            continue
        role = r["role"] or ""
        if not role:
            continue
        is_good = role.endswith(_GOOD_SUFFIX)
        base = role[:-len(_GOOD_SUFFIX)] if is_good else role
        s = out.setdefault(base, {"anchor": r["target"] or "",
                                  "bad": [], "good": []})
        # 同一 role 多行 target 必须一致，否则锚点歧义，宁可不判。
        if s["anchor"] and r["target"] and s["anchor"] != r["target"]:
            s["anchor"] = None
        val = (r["value"] or "").strip()
        if val:
            s["good" if is_good else "bad"].append(val)
    return {k: v for k, v in out.items() if v["anchor"] and v["bad"]}


def evaluate(master_blocks, target_blocks, rows, lang):
    """返回 [(块序号(1-based), role, 母版锚词)]；纯函数供自检直测。"""
    specs = _specs(rows, lang)
    if not specs or not master_blocks or not target_blocks:
        return []
    out = []
    for i, block in enumerate(target_blocks):
        if i >= len(master_blocks):
            break
        zh = master_blocks[i] or ""
        low = (block or "").casefold()
        if not low:
            continue
        for role, spec in specs.items():
            if spec["anchor"] not in zh:
                continue
            if not any(w.casefold() in low for w in spec["bad"]):
                continue
            if any(w.casefold() in low for w in spec["good"]):
                continue
            out.append((i + 1, role, spec["anchor"]))
    return out


def run(view, emit):
    rows = _lexicon.judge_rows(view, RULE)
    if not rows:
        return
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        try:
            zb = art.blocks(ml) or []
        except Exception:                        # noqa: BLE001 - 无母版块侧跳过
            continue
        if not zb:
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            tb = art.blocks(lg) or []
            for bi, role, anchor in evaluate(zb, tb, rows, lg):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "第%d块「%s」语义锚点误写（%s）：命中登记的错误词形且"
                     "同块无正形放行。请回读中文母版同序块，核对方向/"
                     "合格/术语正形；确属词表误伤则补 judge-forms 正形"
                     % (bi, anchor, role))
