# -*- coding: utf-8 -*-
"""P194：正文出现已作废的中国税则号列（如 1509100000、1510000000）。

I-11（橄榄油 HS 编码）实测：1509100000 与 1510000000 自 2022 年版税则起
编码状态为「作废」（更新时间 2022-01-04），初榨段由 1509200000、
1509300000、1509400000 接续，其他橄榄油由 1510100000、1510900000 接续。
编写者按 2021 年及以前的资料写稿时，会把作废号当成现行号写进正文，读者
据此报关会直接卡在这一栏；而税号是纯数字，数字锚判据只比「有没有这个
数字」，不判「这个数字还有没有效」。

口径（低误伤优先）：
  * 作废号表 `_VOID` 在本文件内（税号是纯数字，无法按语向建词表）；
  * 母版已把某号明确标为作废（同段含 作废/废止/失效/已取消/不再有效）时，
    该号属「被引用的作废号」，全语跳过，避免把结论当错误；
  * 其余命中报 warning，并给出接续号；同一篇同一号只报一次；
  * 母版与译语都判。
"""
import re

RULE = "P194"
RULES = [RULE]
PHASE = 62
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

# 已作废号列（唯一真源：中国海关编码查询「编码状态」列，2022-01-04 更新为作废）。
_VOID = {
    "1509100000": "1509200000、1509300000、1509400000",
    "1510000000": "1510100000、1510900000",
}

_VOID_MARK = ("作废", "废止", "失效", "已取消", "不再有效")

RATIONALE = {
    RULE: "I-11 实测回流（2026-12-17）：1509100000 与 1510000000 自 2022 年版税则起"
          "编码状态为作废，接续号为 1509200000/1509300000/1509400000 与 "
          "1510100000/1510900000。编写者按旧资料写稿会把作废号当现行号，"
          "而数字锚判据只比数字是否存在，不判号码是否仍然有效。本条按文件内"
          "作废号表判，母版已标作废的引用跳过，其余命中报 warning 并给出接续号。",
}


def run(view, emit):
    table = dict(_VOID)
    for art in view.articles:
        mbody = getattr(art, "master_body", "") or ""
        cited_void = set()
        if mbody:
            for mblk in re.split(r"\n\s*\n", mbody):
                if any(mk in mblk for mk in _VOID_MARK):
                    for code in table:
                        if code in mblk:
                            cited_void.add(code)
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            if not body:
                continue
            seen = set()
            for code, repl in table.items():
                if code in cited_void or code in seen or code not in body:
                    continue
                seen.add(code)
                tip = ("，现行接续号：%s" % repl) if repl else ""
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "正文出现已作废的中国税则号列 %s（2022 年版税则起作废）%s"
                     "——请按现行税则重新归类后再引用" % (code, tip))
