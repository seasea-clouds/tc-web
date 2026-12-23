# -*- coding: utf-8 -*-
"""P146：非英语向正文残留英文时间单位词（数字＋days/months/years）

REG324《专利优先审查管理办法》实证：ru/ar/ko/it/nl/tr 六语把法定期限写成
「45 days」「1 year」「2 months」「1 month」「15 days」——数字对、句子其余部分
已本地化，只有单位词是英文。若译文来自「照抄英译清单」，就会整篇留下这种
半英文短语；P117 只认法令引用词（Order/Decree + No.），P30 的词频阈值够不到
month/year 这类 4–5 字母短词，P31 只查英文语法词，三类判据全绿放行。

判定口径（写窄控误报）：
  ① 只认「阿拉伯数字 + 英文时间单位词」（day/days/week/weeks/month/months/
     year/years），两侧须是非词边界；
  ② 排除 en（英文篇本来就用英文），排除 zh（母版侧由其它判据管）；
  ③ 数字与单位词之间允许一个空格或连字符（`2-3 months` 只认 `3 months`）；
  ④ 不认本语单位词（месяц / mois / Monat / 개월 不触发），也不认英文月份名
     （January… 不在词表）。

SEVERITY 取 warning：存量 47 语语料可能已有同形残留，判红会打断他人稿件；
warning 保证逐篇人工能看见，并在成稿前清账。
"""
import re

from core.textutil import _line_of

RULE = "P146"
RULES = [RULE]
PHASE = 61
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG324《专利优先审查管理办法》（局令第 85 号）成稿实证：ru/ar/ko/it/nl/tr "
          "六语正文残留「45 days / 1 year / 2 months / 1 month / 15 days」共 14–16 处/语，"
          "分布在解读段与第十五、十六、二十二条。数字与句子都本地化了，只有单位词是英文；"
          "P117 只认法令引用词、P30 词频阈值够不到 month/year、P31 只查语法词，机检全绿。"
          "本判据只认「数字＋英文时间单位词」这一窄形，本语单位词与英文月份名都不报。",
}

_PAT = re.compile(r"(?<!\w)(\d{1,3})(?:\s*[-–—]\s*\d{1,3})?\s*"
                  r"(days?|weeks?|months?|years?)(?!\w)", re.IGNORECASE)
_SKIP = ("en", "zh")


def hits(body):
    """[(行号, 命中串)]；供 run 与自检臂共用。"""
    return [(_line_of(body, m.start()), m.group(0)) for m in _PAT.finditer(body or "")]


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            if lg in _SKIP:
                continue
            found = hits(art.body(lg))
            if not found:
                continue
            sample = "、".join(sorted({h for _ln, h in found})[:6])
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "正文残留英文时间单位词 %d 处（%s）：期限单位必须写本语词，"
                 "数字保留阿拉伯数字" % (len(found), sample))
