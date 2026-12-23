# -*- coding: utf-8 -*-
"""R21：法规解读段篇幅硬上限

法规页主体是官方文本，解读只做提要。按可见字符计（剔除空白与 markdown 标记）：
CJK 300 字、其他语言 1000 字符。超出说明解读抢了官方文本的位置。

口径：解读段按「`<!-- original -->` 之前的全部内容」整体计数，也就是前三块
（三段提要）**合计**，不是逐块判。报错信息因此显式写明「前三块合计」并附
分块明细，避免把合计上限误读成每块上限。

出稿预算（报错提示用）：非 CJK 语向先按 900 字符±50 成稿，硬上限 1000；
中文解读段 ≤300 字。报错信息同时给当前值 / 上限 / 建议压缩到三个数字。
"""
import re

from core.consts import ORIGINAL_MARKER

# REG_INTERPRET_MAX_CJK（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）
# R21（v1.66）：解读篇幅硬上限。用户裁定以「已发布法规（GACC 150 号公告）解读字数
# 的一半」为基准固定下来：中文 698 字 → 一半 349 → 取整 **300 字**。
# 其他语言按同一篇实测等义篇幅折算（非 CJK 中位 2215 / 中文 698 ≈ 3.17 倍）→ **1000 字符**。
REG_INTERPRET_MAX_CJK = 300

# REG_INTERPRET_MAX_OTHER（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）

REG_INTERPRET_MAX_OTHER = 1000

# 非 CJK 语向的成稿目标预算（硬上限仍是 REG_INTERPRET_MAX_OTHER=1000）
_OTHER_DRAFT_TARGET = 900
_CJK_LANGS = ("zh", "ja", "ko")

RULE = "R21"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.66 立规：早期用「解读不得超过全文一半」判，全文很短时（只有三条"
                    "公告）解读写 400 字仍达标，页面却变成「我们讲的比条文还多」。改为"
                    "绝对字数上限：基准是已发布条款解读 698 字的一半≈349，取整 300 字"
                    "（CJK）/1000 字符（其他语言，按同篇实测等义篇幅折算）。按可见字符"
                    "计、剔除空白与 markdown 标记，避免装饰符号把篇幅判长。"
                    "v2（REG357-cac 回流 2026-12-04）：7 个语向按「每块 ≤950」压缩后"
                    "仍报红——判据实际按前 3 块合计计数，而报错只写「当前 N 字符」，"
                    "写手把它读成单块上限，白改一轮。报错改为显式标注「前三块合计」"
                    "并附分块明细；口径本身不变（解读段整体不得抢官方文本篇幅）。",
}


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            if body.count(ORIGINAL_MARKER) != 1:
                continue                       # R10/R11 管标记本身
            head = body.split(ORIGINAL_MARKER, 1)[0]
            if not head.strip():
                continue
            h_len = len(re.sub(r"[\s\*_`#>\-\[\]()]", "", head))
            is_cjk = lg in _CJK_LANGS
            limit = REG_INTERPRET_MAX_CJK if is_cjk else REG_INTERPRET_MAX_OTHER
            target = REG_INTERPRET_MAX_CJK if is_cjk else _OTHER_DRAFT_TARGET
            if h_len > limit:
                parts = [b for b in re.split(r"\n\s*\n", head) if b.strip()]
                detail = ""
                if len(parts) > 1:
                    detail = "；分块 [%s]" % "/".join(
                        str(len(re.sub(r"[\s\*_`#>\-\[\]()]", "", b)))
                        for b in parts)
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "解读段（%s块合计）过长：当前去空白 %d 字符，"
                     "上限 %d 字符%s；建议压缩到 %d 字符以内"
                     "（法规页主体是官方文本，解读只做提要；计数口径："
                     "剔全部空白与 markdown 标记，与实测脚本须同口径）"
                     % (len(parts) if len(parts) > 1 else "整", h_len, limit,
                        detail, target))


