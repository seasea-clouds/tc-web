# -*- coding: utf-8 -*-
"""P165：frontmatter 闭合分隔线后必须空行（块序错一格守卫）

REG401 复检回流（2026-12）：27 语 frontmatter 闭合 `---` 后缺空行，Markdown
解析上 frontmatter 与首段粘成一块（列表页摘要可能被吞），且所有按块号对位的
规则（P21-P26、P77 数字锚、S08 术语块）整体错一格；单篇 check 全绿——错位对
所有规则是同一方向。verify 按 \\n\\n 切块也看不出来（frontmatter 与首段算作
一块）。本条独立判「闭合 --- 行后紧跟非空行」，一次性拦住块序错一格的连锁假绿。
"""
import re

RULE = "P165"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["fm_errors"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "REG401 复检回流（2026-12-11）：27 语（af az be bg ca da de el es fi fr "
          "hy id it ja ka ko ms nl pl ro ru sl sq sv ta uk）frontmatter 闭合 `---` "
          "后缺空行，frontmatter 与首段粘成一块，所有按块号对位的规则（P21-P26、"
          "P77 数字锚、S08 术语块）整体错一格；单篇 check 全绿因为错位对所有规则"
          "是同一方向，逐语块数统计（86 vs 85）才暴露。verify 按 \\n\\n 切块看不出"
          "（frontmatter 与首段算作一块）。本条独立判「闭合 `---` 行后紧跟非空行」——"
          "比任何块级规则都便宜，一次性拦住块序错一格的连锁假绿。与 P97（闭合线"
          "缺失/字段键进正文）同族互补：P97 管「没有闭合线」，本条管「闭合线后没空行」。"
          "健康文件 `---` 后必须空行；官方尺 template 基线为零。",
}

_CLOSE = re.compile(r"(?m)^-{3,}\s*$")


def run(view, emit):
    for art in view.articles:
        for lg, info in sorted(art.mdx_info.items()):
            text = info.get("text") or ""
            if not text:
                continue
            closes = [m.start() for m in _CLOSE.finditer(text)]
            if len(closes) < 2:
                continue          # 未闭合由 F01/P97 管
            nl = text.find("\n", closes[1])
            if nl == -1:
                continue          # 文件以闭合线结束（空正文另案，不属本条）
            nxt = text[nl + 1:nl + 2]
            if nxt and nxt != "\n":
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "frontmatter 闭合 `---` 后缺空行（frontmatter 与首段粘成一块，"
                     "所有按块号对位的判据整体错一格）——`---` 后紧跟 %r，"
                     "补一个空行即可" % text[nl + 1:nl + 21])
