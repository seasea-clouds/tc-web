# -*- coding: utf-8 -*-
"""P116：前置行尾 LF 与段间空行硬检查（error，先于分块类判据）

REG341 人工改稿期间，bg/hr/sk/sl/uk 五语被并行写盘成 CRLF 且段间空行丢失，
30 块塌成 1 块；却要等到 S07/P22/P23 才暴露，误诊链太长。本条在分块之前先
判两个原文事实：
  ① mdx 原文含 CR（CRLF 或单独 CR）→ 行尾必须为 LF；
  ② frontmatter 之后正文仍为多行、却没有任何空行分隔（`\\n\\s*\\n` 命中 0）
     → 段间空行丢失，正文会塌成 1 块，下游块级判据全线误报。

S07 已把关行尾/BOM 卫生；本条与之并列做前置兜底，并补上 S07 尚未覆盖的
「空行丢失」形状。PHASE 取最小可用值，先于分块类判据报错。

v1.81（K-08 实证，2026-12-22）：射程从 regulation 扩到 insight。博客线同样
由子智能体并行落盘 47 语，ca/fa/ur/ta 四语实测落盘成 CRLF、正文 23 块塌成
1 块——与 REG341 法规线完全同形的缺陷，却因本条 APPLIES_TO 只挂 regulation
而全程静默，靠人工核盘脚本才暴露。CRLF 面 S07 已双线下发，本条的「段间空行
丢失」臂（纯 LF 文件丢空行时 S07 不报）此前只在法规线兜底，insight 线同样
需要。两臂逻辑不变，只解除 is_reg 守卫。
"""
import re

RULE = "P116"
RULES = [RULE]
PHASE = 5
CATEGORY = "structure"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["line_issues"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["frontmatter", "body"]}

RATIONALE = {
    RULE: "REG341 实测：bg/hr/sk/sl/uk 五语在主编人工改稿期间被子智能体并行重写，"
           "落盘成 CRLF 且段间空行一并丢失，30 块并成 1 块；P22/P23 等块级判据"
           "要等分块失败才报，误诊链把行尾/排版问题误读成内容缺失。本条在分块"
           "之前直接看 mdx 原文：CRLF/单独 CR 即 error；正文多行却无空行分隔即"
           "error「段间空行丢失，正文会塌成 1 块」。S07 是行尾/BOM 卫生既有先例"
           "（CRLF 会使 P21-P24/P27 全线误报），本条前置兜底并补空行丢失形状；"
           "流程口径：人审阶段必须冻结对应语向写盘，仅保留未落盘语向给子智能体。"
           "v1.81（K-08 实证，2026-12-22）：insight 线派单翻译 ca/fa/ur/ta 四语"
           "被子智能体落盘成 CRLF，23 块塌成 1 块；本条此前只挂 regulation，"
           "insight 线空行丢失臂完全静默，靠人工核盘才暴露。缺陷形状与 REG341 "
           "同形（并行写盘 CRLF+塌块），射程扩到双线下发；两臂判据不变。",
}

_MDX_LANG_RE = re.compile(r"/content/([^/]+)/")
_BLANK_RE = re.compile(r"\n\s*\n")


def run(view, emit):
    for art in view.articles:
        # ① 行尾 CR（CRLF / 单独 CR），事实来源同 S07（按原始字节判）
        for tail, issues in sorted(art.line_issues.items()):
            if not tail.lower().endswith(".mdx"):
                continue
            crlf = [i for i in issues if "CRLF" in i or "CR 行尾" in i]
            if crlf:
                m = _MDX_LANG_RE.search(tail.replace("\\", "/"))
                lg = m.group(1) if m else "?"
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "行尾不得为 CRLF/CR（必须为 LF）：%s；CRLF 会使下游分块判据"
                     "P21-P24/P27 全线误报" % "；".join(crlf))
        # ② 段间空行丢失：正文多行但无空行分隔
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            if not body:
                continue
            norm = body.replace("\r", "")
            if norm.count("\n") >= 1 and not _BLANK_RE.search(norm):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "段间空行丢失：正文仍为多行却没有空行分隔，会塌成 1 块，"
                     "下游块级判据将全线误报（按空行切块，块间必须留一个空行）")
