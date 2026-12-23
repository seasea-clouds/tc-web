# -*- coding: utf-8 -*-
"""R65：法规落款/公告日期块以「日.」起行 → 被 Markdown 判成有序列表

REG427（市场监管总局 2025 年第 44 号公告）本轮实证：cs 落款按 P96 提示改成
`18. listopadu 2025` 后，行首 `18.` 与有序列表 `1.` 同形，core 解析把第 11 块
判成 LIST，R22/P21/P22/P23 一次连锁报 4 条 error，而真正的根因只是落款日期
写法（P96 只给 warning）。sr 同理：P109 要求「日序加点」，P96 要求「无点」，
两条互相打架；P118 已记录正解是加语言标签前缀（`Датум: 20. новембра 2026.`）。

本条把「块首日序+点」固定为 error 并给出可执行写法：
  - hu / sr / bg / hy：保留本语体例（日序加点），行首加标签词（Kelt: / Датум: /
    Дата: / Ամսաթիվ:）以脱离列表形状；
  - 其余语种：改成无点日期（`18 listopadu 2025`）。
只在单行短块内判定，多年份真列表与正文句中的日期不受影响。
"""
import re

RULE = "R65"
RULES = [RULE]
PHASE = 60
CATEGORY = "structure"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG427 逐语审核实证（2026-12-13）：cs 第 11 块 `18. listopadu 2025` 与 "
          "sr `18. новембра 2025.` 单行成块，行首日序+点被 Markdown 当作有序列表，"
          "R22/P21/P22/P23 连锁 4 条 error，R22 提示 `第11块起 PARA vs LIST`，"
          "无法定位到「只是日期写法」。P96 仅 warning 且对 sr 与 P109 冲突，"
          "P118 给出正解（加 `Датум:` 前缀）。本条把该形状定为 error 并给语言分派写法。"
          "v2（REG427 二次收口裁决落地）：非 hu/sr/bg/hy 语向的提示也改标签优先"
          "（Den:/Annettu:/Datum:/Data: 等），无点写法降为次选；与 P96 v2 同口径。",
}

_TAIL_DATE = re.compile(r"^(\d{1,2})\.\s+\S")
_MONTHISH = re.compile(r"(?i)(januar|january|listopad|listopadu|novemb|studen|prosin|siječn|"
                       r"\u043d\u043e\u044f\u0431|\u043d\u043e\u0432\u0435\u043c|\u043b\u0438\u0441\u0442\u043e\u043f|"
                       r"\u0434\u0435\u043a|\u0436\u043e\u0432\u0442|janv|févr|märz|ma\u0308rz|"
                       r"janvār|vasar|lapkri|gruod|tammi|helm|maalis|huhti|"
                       r"ינו|בנוב|\u0646\u0648\u0627\u0645\u0628\u0631|$)")
_PREFIXED = re.compile(r"(?i)^(datum|dátum|датум|дата|kelt|keltezés|амс|\u0531\u0574\u057d|\u0627\u0644\u062a\u0627\u0631\u064a\u062e|\u062a\u0627\u0631\u064a\u062e)")
_PREFIX_LANGS = ("hu", "sr", "bg", "hy")


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        for lg in sorted(art.parsed):
            for block in art.blocks(lg):
                lines = [ln for ln in block.splitlines() if ln.strip()]
                if len(lines) != 1:
                    continue
                line = lines[0].strip()
                if len(line) > 60:
                    continue
                if _PREFIXED.match(line):
                    continue
                m = _TAIL_DATE.match(line)
                if not m:
                    continue
                if not _MONTHISH.search(line):
                    continue
                if lg in _PREFIX_LANGS:
                    hint = ("请保留本语体例（日序加点），在行首加标签词"
                            "（hu: Kelt: / sr: Датум: / bg: Дата: / hy: Ամսաթիվ:）"
                            "以脱离 Markdown 有序列表形状")
                else:
                    # v2（REG427 二次收口裁决落地）：标签优先，无点为次选
                    hint = ("首选：行首加本语日期标签（de Den: / fi Annettu: / "
                            "hr・sl・cs Datum: / ro Data: / el Ημερομηνία: 等）"
                            "脱离列表形状；次选：改成无点日期"
                            "（如 18 listopadu 2025 / 18 November 2025）")
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "落款/日期块以「%s.」起行（%r）会被 Markdown 判为有序列表，"
                     "触发 R22/P21/P22/P23 连锁误报；%s" % (m.group(1), line, hint))