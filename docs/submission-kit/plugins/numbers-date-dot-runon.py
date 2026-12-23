# -*- coding: utf-8 -*-
"""P133：日期点连写（日.月.年 / 年.月.日 无空格形）

REG328（GACC 162 号公告）逐语审计实证：15 语施行日写成 `1.12.2026`、
hy 两处年在前 `2026.12.1`，机检全绿。全库探针（17070 文件）：点连写
119+17=136 处存量、分布在少量语向（fi `1.1.2022` / ta `2019.1.1` 等）；
而 ISO dash `2026-11-30` 全库 37135 处、每语约 775 处，是全库通行合法形，
**不在此判据射程**（REG328 建议 sv 的 ISO dash 属个案，按 R47 口径人工复核）。

正字法例外不报：cs/sk/sl `1. 12. 2026`、hu `2026. 12. 1.`——点后有空格是
本语标准点形，正则的「点后紧跟数字」形态天然放行。

存量 136 处按不追溯铁律立 **warning**：编写者见到即改成本语完整日期形，
存量篇目不强制回收。
"""
import re

from core.textutil import blocks as _blocks
from core.consts import ORIGINAL_MARKER

RULE = "P133"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG328（2026-11-28 逐语审计，reg-writer-main）：施行日/落款日期"
          "写成点连写形——15 语 `1.12.2026`（日.月.年）、hy 2 处 `2026.12.1`"
          "（年.月.日），四轮机检全绿，靠专项脚本 scan_dates.py 才抓出。全库"
          "探针（17070 文件，官方区豁免）：dot_dmy 119 处 + dot_ymd 17 处，"
          "存量少量按不追溯立 warning；cs/sk/sl `1. 12. 2026`、hu "
          "`2026. 12. 1.` 等点后带空格的本语标准形不命中（正则要求点后紧跟"
          "数字）。ISO dash 全库 37135 处是主流合法形，明确不在射程——"
          "REG328 建议的四形全报被探针证伪，只收两种点连写。"
          "v2（REG440 2026-12-21）：official 区（`<!-- original -->` 后）官方落款/"
          "施行日 `21.05.2026` 逐字保留、不得改写，warning 要求改本语日期形是错误"
          "指引；全库 26867 份反证该区命中 115 处（78.8%）全为官方日期，降 info 保"
          "可见性，正文区仍 warning。与 P36 官方块豁免、P77 月日豁免同族。",
}

# 点后紧跟数字（无空格）才判：cs/sk/sl/hu 的本语标准点形带空格，天然放行。
_DOT_DMY = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})(?![\d.])")
_DOT_YMD = re.compile(r"(?<![\d.])(\d{4})\.(\d{1,2})\.(\d{1,2})(?![\d.])")


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            blks = _blocks(body)
            # v2（REG440 2026-12-21）：official 区（`<!-- original -->` 后）官方
            # 落款/施行日 `21.05.2026` 逐字保留、不得改写，warning 要求改本语日期形
            # 是错误指引。全库 26867 份反证该区命中 115 处（78.8%）全为官方日期，
            # 降 info 保可见性，正文区仍 warning。与 P36 官方块豁免同族。
            try:
                mi = blks.index(ORIGINAL_MARKER)
            except ValueError:
                mi = -1
            for i, block in enumerate(blks):
                for pat in (_DOT_DMY, _DOT_YMD):
                    m = pat.search(block)
                    if m:
                        sev = "info" if (mi >= 0 and i > mi) else SEVERITY
                        hint = ("（official 区官方原文逐字保留，不改；此处仅留痕）"
                                if sev == "info" else
                                "——月日/年月歧义，请改用本语完整日期形（月份名，如 1 December 2026）")
                        emit(RULE, sev, "%s/%s" % (lg, art.slug),
                             "第%d块日期写成点连写 %r%s" % (i + 1, m.group(0), hint))
                        break


