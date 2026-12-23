# -*- coding: utf-8 -*-
"""P144：斯拉夫/西斯拉夫语数字区间的「高界介词」缺左界介词（REG381 回流）

数值区间的译法有固定配价：ru «от 1 до 5 раз»、uk «від 1 до 5 разів»、
be «ад 1 да 5 разоў»、bg «от 1 до 5 пъти»、pl «od 1 do 5 razy»、
cs/sk «od 1 do 5»。左界介词一旦写成「в/у/」或整段缺失，句子在母语读者
眼里不成立——但数字全在、块数对齐、标点正常，P131（个位数标识集合）
只判「1 与 5 是否出现」，两条都绿。

REG381 实测：ru «в 1 до 5 раз» ×3、uk «в/у 1 до 5 разів» ×3、
bg «плащане 1 до 5 пъти» ×3、be «ў 1 да 5 разоў» ×4，全部靠 46 语逐篇
直读抓出，机检 0 报。

## 判据口径
对登记语向，匹配 `<词><数字><до|да|do><数字>`：
  * 若数字左侧紧邻的介词/词形属于该语合法左界集（от/с/со、від/із/з、
    ад/са、od/od、ote…）→ 放行；
  * 若左侧是**别的介词**（в/у/ў/we/w）或**完全没有引导词** → 报 warning。

warning 档：区间在极少数文体里可写成「1 do 5」的表格行（无介词），
命中须人工看一眼上下文定性，不阻断交付。

## C-11 回流（2026-12-09，商标异议与驳回答复）
pl 的变化动词配价 «skracać/skrócić z 3 miesięcy do 2 miesięcy» 是
**正当用法**（「把 3 个月压缩到 2 个月」是语义变化而非静态区间；
波兰语静态区间才用 «od 1 do 5»，变化动词 skrócić/zmienić/zmniejszyć
的标准搭配就是 z … do …，uk 同构 «з 3 місяців до 2» 的 з 本就在
uk 合法集里所以从未误报）。本轮把 «z» 补进 pl 合法左界集：
  * «termin z 3 miesięcy do 2 miesięcy»（配动词 skracać/skrócić）→ 放行；
  * 静态区间缺介词 «3 do 2»、误用 «в 3 do 2» 仍报（豁免面不放大）；
  * cs/sk 的变化配价是 «z … na …»（高界介词不是 do），不受本改动影响，
    射程只动 pl 一行。
"""
from __future__ import annotations

import re

RULE = "P144"
RULES = [RULE]
PHASE = 62
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG381（集成电路布图设计保护条例，2026-12-07）回流：46 语直读抓到"
          "ru«в 1 до 5 раз»、uk«в/у 1 до 5 разів»、be«ў 1 да 5 разоў»、"
          "bg«1 до 5 пъти»——左界介词写成 в/у 或整体缺失，母语读者判定不成句，"
          "但 P131 只判个位数是否出现（1 与 5 都在），机检全绿。本条按"
          "「区间高界介词 do/до/да 前必须是本语合法左界介词」判，"
          "命中 warning，须人工看上下文（表格行可能合法）。"
          "REG324（2026-12-07，专利优先审查管理办法）回流：pl «przepisów od "
          "artykułów 4 do 8» 是正当配价（介词 od + 名词属格 + 数字），旧口径"
          "只看紧邻数字的词（artykułów）→ 误报 1 条 warning。本轮补「向左找 "
          "合法介词 + 名词」的放行口，射程不收窄：в/у/ў 1 до 5 与裸 1 до 5 仍红。"
          "C-11（2026-12-09，中国商标异议与驳回答复）回流：pl «skraca termin "
          "sprzeciwu z 3 miesięcy do 2 miesięcy» 是变化动词（skrócić/skracać）"
          "的标准配价 z … do …，语义是「把 3 个月压缩到 2 个月」而非静态区间，"
          "旧 pl 集合只认 od → 误报 1 条 warning。本轮把 z 补进 pl 合法左界集，"
          "静态区间缺介词与误用 в 的旧口径不变。"
          "E-09（2026-12-12，wb-article-3 回流）：负数区间 «ад -4 да 0»、"
          "«від -4 до 0» 的负号隔断 pre 捕获，正确配价被判成 «∅ 4 да 0» 假红；"
          "现加可选负号捕获组，pre 取负号之前的词；裸 «-4 да 0»、误用 «у -4 до 0» 仍红。"
          "v1.1（REG427 回流，2026-12-13，RoHS 合格评定标准过渡公告）：日期区间的左界数字是"
          "四位年份（cs «od 1. ledna 2026 do 31. července 2027»、sk/sl 同构），紧邻 do 的是"
          "年份，旧式按「pre 不在合法集」判 red 一处×3 语。现对四位年份（1900–2100）的左界数字"
          "放行；真数值区间（裸 «3 do 2»、误用 «в 1 do 5»）照红。",
}

# 语向: (高界介词正则片段, 合法左界词集合)
RANGE = {
    "ru": (("до",), {"от", "с", "со", "от:"}),
    "uk": (("до",), {"від", "ід", "з", "із", "зі"}),
    "be": (("да",), {"ад", "з", "са"}),
    "bg": (("до",), {"от", "до"}),
    "sr": (("до",), {"од", "из", "са"}),
    "mk": (("до",), {"од", "до"}),
    "pl": (("do",), {"od", "od:", "z"}),
    "cs": (("do",), {"od"}),
    "sk": (("do",), {"od"}),
    "sl": (("do",), {"od"}),
    "hr": (("do",), {"od"}),
    "bs": (("do",), {"od"}),
}

_TAIL = r"\s*(?:\u2013|\u2014|-|\u2012)?\s*"


def _pattern(hi_forms):
    hi = "|".join(re.escape(h) for h in hi_forms)
    # E-09 回流（2026-12-12）：负数区间的左界介词被负号隔断——
    # be «ад -4 да 0 градусаў»、uk «від -4 до 0 градусів» 的 pre 捕获到空串
    # （紧邻 4 的是 "-"，不是介词），旧式把正确配价判成「∅ 4 да 0」假红。
    # 现加入可选负号捕获组：pre 仍取负号之前的词，sign 吸收负号，
    # 之后照常查合法左界集；误用介词与裸区间照红，防线不削弱。
    sign = r"[-\u2212\u2013\u2014\u2012]"
    return re.compile(
        r"(?<!\w)(?P<pre>[^\W\d_]{0,12})?[\s\u00a0]*(?P<sign>" + sign + r")?"
        r"[\s\u00a0]*(?P<a>\d+)"
        r"[\s\u00a0]*(" + hi + r")(?!\w)[\s\u00a0]*(?P<b>\d+)", re.U)


def _blocks(body):
    return [b.strip() for b in re.split(r"\n\s*\n", (body or "").strip())
            if b.strip()]


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        for lg in art.langs:
            spec = RANGE.get(lg)
            if not spec:
                continue
            hi_forms, ok_left = spec
            pat = _pattern(hi_forms)
            hits = []
            for bi, blk in enumerate(_blocks(art.body(lg)), 1):
                for m in pat.finditer(blk):
                    # v1.1（REG427 回流，2026-12-13）：日期区间的左界数字是四位年份
                    # （«od 1. ledna 2026 do 31. července 2027»），紧邻 do 的是年份而非
                    # 数值区间左界；旧式按「pre=ledna 不在合法集」报假红（cs/sk/sl 各 1 处）。
                    a = m.group("a")
                    if len(a) == 4 and a.isdigit() and 1900 <= int(a) <= 2100:
                        continue
                    pre = (m.group("pre") or "").strip().casefold()
                    if pre in ok_left:
                        continue
                    # REG324（专利优先审查管理办法，2026-12-07）实证：区间左界可以
                    # 「介词 + 名词（属格）+ 数字」表达——pl «na podstawie przepisów
                    # od artykułów 4 do 8»、ru «от пунктов 4 до 8»，此时紧邻数字的是
                    # 名词（pre=«artykułów»），合法介词被名词隔开，旧口径按「pre 不在
                    # ok_left」判红，译文越规范越红。改成先看紧邻词，若不是合法介词，
                    # 再向左找「合法介词 + 名词 + 空白」的配价形；找到即放行。
                    left_ctx = blk[max(0, m.start("a") - 60): m.start("a")]
                    if re.search(
                            r"(?<!\w)(?:%s)\s+[^\W\d_]{2,}\s*$"
                            % "|".join(re.escape(w) for w in ok_left),
                            left_ctx, re.U):
                        continue
                    # 千分位空格（«5 000 до 10 000»）里的后半截不是区间左界，
                    # 不能按「缺介词」判——前一个字符是数字或「空格+数字」即跳过。
                    left = blk[max(0, m.start("a") - 3):m.start("a")]
                    if left[-1:].isdigit():
                        continue
                    if left[-1:] in (" ", "\u00a0") and left[-2:-1].isdigit():
                        continue
                    hits.append((bi, "%s %s %s" % (
                        pre or "∅", m.group("a"), blk[m.end("a"):m.end("b")])))
            if not hits:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "数字区间缺本语左界介词或误用他介词：%s（共 %d 处）——"
                 "应为 «%s 1 %s 5» 型配价，请逐处回读上下文"
                 % ("；".join("第%d块 «%s»" % (b, s) for b, s in hits[:4]),
                    len(hits), sorted(ok_left)[0], hi_forms[0]))
