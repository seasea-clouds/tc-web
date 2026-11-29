# -*- coding: utf-8 -*-
"""M04：日期字段必须是真实日期且在绝对区间内

博客判 date（区间 2000-01-01..2100-12-31）；法规判 publishedAt 与
effectiveAt。REG313 回流：法规线存在 1997 年发布、2016 年第二次修订的
现行有效国务院令（海关稽查条例），故法规线日期下界放宽到 1800-01-01；
仍为绝对区间、仍用 strptime 验真，不依赖当前时间（可复现）。
"""
from datetime import datetime
import re

from core.textutil import _valid_iso_date as valid_iso_date

RULE = "M04"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["meta"]
SEVERITY = "error"
ENABLED = True

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter', 'metadata']}

RATIONALE = {
    RULE: "v1.33 实测：曾用 datetime.now() 判「不得晚于今天」，导致同一包在跨日"
                    "零点前后结论不同（可复现性失效）；另有 2026-13-45 这种不存在的日期"
                    "被 strptime 之外的写法放过。改绝对区间 + 真实日历校验后两问题同时消失。"
                    "REG313 回流：1997 年发布、2016 年修订的现行有效国务院令被 2000 下界"
                    "误判，法规线日期下界放宽到 1800（博客 date 仍 2000），仍绝对区间可复现。",
}


def _valid_reg_date(s):
    """法规线日期：真实日历校验 + 1800-01-01..2100-12-31 绝对区间。"""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(s or "").strip()):
        return False
    try:
        d = datetime.strptime(str(s).strip(), "%Y-%m-%d").date()
    except ValueError:
        return False
    return 1800 <= d.year <= 2100


def run(view, emit):
    for art in view.articles:
        if art.meta_state not in ("ok", "empty"):
            continue
        meta = art.meta
        keys = ["publishedAt", "effectiveAt"] if art.is_reg else ["date"]
        for k in keys:
            v = str(meta.get(k, "") or "").strip()
            if not v:
                if art.is_reg:
                    emit(RULE, SEVERITY, art.slug,
                         "%s 必填且应为 YYYY-MM-DD" % k)
                else:
                    emit(RULE, SEVERITY, art.slug, "date 应为 YYYY-MM-DD")
            elif art.is_reg and not _valid_reg_date(v):
                emit(RULE, SEVERITY, art.slug,
                     "%s 不是合法日期或超出 1800-01-01..2100-12-31（当前 %r）"
                     % (k, v))
            elif not art.is_reg and not valid_iso_date(v):
                emit(RULE, SEVERITY, art.slug,
                     "%s 不是合法日期或超出 2000-01-01..2100-12-31（当前 %r）"
                     % (k, v))


def review(finding, view):
    return finding
