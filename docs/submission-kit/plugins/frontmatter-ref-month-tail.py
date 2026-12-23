# -*- coding: utf-8 -*-
"""F15：references title 生效日期后的孤立「月 X」冗余尾注

红面：题录 title 在完整生效日期（含 4 位年份）之后又缀一个孤立的
「月份词 + 月份数字」尾注（如 „effective June 1, 2026, month 6)"、
„1 Haziran 2026'dan itibaren geçerli, ay 6)"、„2026. június 1-jétől,
6. hónap)"）。月份信息与日期重复，且为批量模板残留，站方契约不允许。
"""
import re

RULE = "F15"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ['frontmatter']}

# 多语月份词（B-03 回流 v1.40：45 语题录模板残留实测样本 + 常见语）
_MONTH_WORDS = (
    "month|mes|mois|monat|mês|mese|maand|månad|måned|місяць|месяц|месец|"
    "الشهر|tháng|bulan|เดือน|माह|महिना|महीना|महीने|महीनों|mwezi|miezi|"
    "hónap|kuukausi|μήνας|luna|lună|mjesec|মাস|ماه|مہینہ|"
    "மாதம்|මාසය|თვე|ամիս|muaji|ayı|חודש|月|월"
)
# 月份数字：拉丁 1-12、孟加拉/梵文系、波斯-阿拉伯、泰文
_MONTH_NUM = r"(?:1[0-2]|[1-9]|[১-৯]|১[০-২]|[۱-۹]|۱[۰-۲]|[๐-๙]|[๖-๙])"

_TAIL_MONTH = re.compile(
    r"(?:%s)\s*[.．:：]?\s*%s\s*[\)\」]?\s*[\"”]?\s*$" % (_MONTH_WORDS, _MONTH_NUM)
    + r"|\d{1,2}\s*[.．]\s*(?:%s)\s*[\)\」]?\s*[\"”]?\s*$" % _MONTH_WORDS
)
_YEAR_RE = re.compile(r"(?:19|20)\d{2}|[০-৯]{4}|[۰-۹]{4}|[๐-๙]{4}")

RATIONALE = {
    RULE: "v1.40 实测：B-03 45 语 references 第 1 条在完整生效日期后统一多出"
          "「, month 6 / , mês 6 / , الشهر 6 / , 6. hónap」式孤立月份尾注——"
          "月份信息与日期重复且为批量模板残留；zh 母版题录无生效日期，"
          "站方题录契约只保留令号短括注。",
}


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            refs = art.fm(lg).get("references") or []
            for idx, r in enumerate(refs):
                title = str(r.get("title", ""))
                if not _YEAR_RE.search(title):
                    continue
                m = _TAIL_MONTH.search(title)
                if m:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "references 第 %d 条 title 在生效日期后残留孤立月份尾注：%r"
                         % (idx + 1, m.group(0)))


