# -*- coding: utf-8 -*-
"""P189：日期字段名被截断成 `Den:` 的残留（P188 的补位判据）

背景（REG439，GB 29921-2021 预包装食品致病菌限量，2026-12-15 摘要复审）：
de 摘要与正文都写成 `China veröffentlichte am Den: 7. September 2021 …`、
`wurde am Den: 7. September 2021 veröffentlicht`——上游采集表的日期字段名被
截成 `Den:` 连同介词抄进了正文。语义无损、长度未超，F07/F17/P133 全绿。

与 P188 的分工（cv3954 起 P188 已上线）：
  * P188 收「完整字段名 + 冒号 + 数字」（`Dated:`/`Dateret:`/`Datert:`/
    `Annettu:` 等），射程为摘要与「非末块」正文；
  * `Den` 在德语/丹麦语/挪威语里是高频冠词（`den 7. september 2021` 完全合法），
    P188 不敢收，于是 de 的 `am Den:` 漏检——本判据只补这一形态。
  * 因此本判据**不重复** P188 已覆盖的 `Dated:/Dateret:/Datert:`，避免同一处
    字符串被两条判据各报一次。

口径：`Den` 后接冒号与数字才命中（`Den:` 后无数字的多为冠词误写，不属本判据）；
**末块（落款块）放行**，与 P188 同规则——落款行首的日期标签是体例零件，不是残留
（REG439 实测：de 落款 `Den: 7. September 2021` 曾被本条误报，故补末块豁免；
de 落款正形与 REG437 一致用 `Stand: …`）。
`Datum:`/`Data:`/`Дата:` 等存量表格体例不进射程（全库 45 处，不追溯）。
"""
import re

RULE = "P189"
RULES = [RULE]
PHASE = 20
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点）
COVERAGE = {"langs": "all", "zones": ["frontmatter", "body"]}

RATIONALE = {
    RULE: "REG439（2026-12-15）摘要复审：de 摘要与正文均为 `China veröffentlichte "
          "am Den: 7. September 2021 …`，即上游采集表日期字段名被截成 `Den:` 后"
          "随介词抄入。P188 已覆盖完整字段名（Dated:/Dateret:/Datert:/Annettu:），"
          "但 `Den` 在德/丹/挪三语里兼作冠词（`den 7. september 2021` 合法），P188 "
          "刻意不收，本判据补位：只认「Den + 冒号 + 数字」。全库探针 24371 文件命中 "
          "仅本篇（已改稿），零误伤。",
}

# `am Den: 7.` / `den Den: 7.` / 行首 `Den: 7.`
_LABEL = re.compile(r"(?<![^\W\d_])(?:(?:am|den|der|Den)\s+)?Den\s*[:：]\s*(?=\d)")


def scan(text):
    """纯函数：返回命中片段列表；供自检臂直测。"""
    return [m.group(0) for m in _LABEL.finditer(text or "")]


def run(view, emit):
    for art in view.articles:
        for lg in sorted(getattr(art, "langs", []) or []):
            hits = []
            try:
                fm = art.fm(lg) or {}
            except Exception:
                fm = {}
            for k, v in fm.items():
                for h in scan(str(v)):
                    hits.append(("frontmatter.%s" % k, h))
            try:
                body = art.body(lg) or ""
            except Exception:
                body = ""
            # 末块 = 落款块：行首日期标签是体例零件（与 P188 同规则），放行
            blocks = [b for b in re.split(r"\n\s*\n", body) if b.strip()]
            head = "\n\n".join(blocks[:-1]) if len(blocks) > 1 else ""
            for h in scan(head):
                hits.append(("正文", h))
            if hits:
                where = "、".join("%s 的 %r" % (w, h) for w, h in hits[:4])
                more = "；等共 %d 处" % len(hits) if len(hits) > 1 else ""
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "出现日期字段名残留 %d 处（%s）——上游表单的日期字段名被截成 "
                     "`Den:` 后连同介词抄入句子，属无意义残留，应删除标签、只保留"
                     "完整日期句%s" % (len(hits), where, more))