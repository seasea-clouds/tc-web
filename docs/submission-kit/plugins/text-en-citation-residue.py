# -*- coding: utf-8 -*-
"""P117：非英语向正文残留英文法令引用词（Order/Decree + No. + 数字）。

REG353（NMPA 2026 年第 111 号公告）人工审核实证：13 个语种把
《药品注册管理办法》（市场监管总局令第27号）写成 `(SAMR Order No. 27)`，
整句其余部分已本地化，只有「Order No. 27」这一小段是英文原样。
P30 只按「拉丁词 > 阈值」统计，`Order`/`No.` 这类 4–5 字母短词进不了
词频阈值；P31 只查英文语法词；P54/P78 只管文号年份介词——三类判据
全绿放行，48 语机检 0 error 出稿。

判定口径（写窄控误报）：
  ① 只认英文法令词 Order / Decree / Announcement / Circular / Bulletin
     紧跟 `No.` + 数字，或 `No.` + 数字紧跟这些词的写法（`Order No. 27`）；
  ② 排除 en（英文篇本来就用英文）；zh 若整段引用英文标题属官方逐字串，
     由 zh 侧 P30 处理，本判据不重复报；
  ③ 各语本地化的「号」词（No./Nr./č./št./бр./نمبر）不在英文词表内，
     印尼/马来 `Perintah SAMR No. 27`、德 `Verordnung Nr. 27` 不触发；
  ④ 括号内的纯英文标题引用（`(Order No. 27)` 之外无本地化词）仍报——
     这正是 REG353 的缺陷形。

SEVERITY 取 warning：存量语料可能有「官方英文名 + 本地文号」并存的
合法引用，判红会误伤；warning 保证逐篇人工能看见。
"""
import re

from core.textutil import _line_of

RULE = "P117"
RULES = [RULE]
PHASE = 41
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

# FEEDBACK 2026-12-04 回流：judge-forms P117|example|<lang> 存本语令形
# 正例（REG322 13 语实测），报错时附示例，避免每篇重新发明。
from plugins import _lexicon as _lx

RATIONALE = {
    RULE: "REG353（NMPA 2026 年第 111 号公告，8 品种转非处方药）人工审核回流："
          "af/az/bn/ca/cs/da/de/el/es/fa/fi/fr/he/hi/hr/hu/hy/it/ka/ne/nl/no/pl/pt/"
          "ro/ru/si/sk/sl/sq/sr/sv/sw/ta/tr/uk/ur 等语种把「市场监管总局令第27号」"
          "保留成 `(SAMR Order No. 27)`；P30 因 `Order`/`No.` 短词不达词频阈值、"
          "P31 只查英文语法词、P54/P78 只管年份介词，全数放行。"
          "本判据只认「英文法令词 + No. + 数字」这一窄形，"
          "本地化写法（Perintah SAMR No. 27 / Verordnung Nr. 27 / 命令第27号）不报。",
}

_EN_WORDS = r"(?:Order|Decree|Announcement|Circular|Bulletin|Ordinance)"
_PAT = [
    re.compile(r"\b" + _EN_WORDS + r"\s+Nos?\.?\s*\d+"),
    re.compile(r"\bNos?\.\s*\d+\s+(?:of\s+)?" + _EN_WORDS + r"\b"),
]


def run(view, emit):
    J = _lx.bind_judge(view, "P117")
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg in ("en", "zh"):
                continue
            body = art.body(lg) or ""
            hits = []
            for pat in _PAT:
                for m in pat.finditer(body):
                    hits.append((_line_of(body, m.start()), m.group(0)))
            if not hits:
                continue
            seen, items = set(), []
            for ln, s in hits:
                if s in seen:
                    continue
                seen.add(s)
                items.append("L%s %s" % (ln, s))
            example = J.judge("example").get(lg) or []
            hint = ("；本语令形示例：%s" % example[0]) if example else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "正文残留英文法令引用词（疑似未本地化）: "
                 + "；".join(items[:6]) + hint)


