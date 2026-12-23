# -*- coding: utf-8 -*-
"""P105：非拉丁文字「拉丁转写→码位映射」伪词形与中文词形照抄

子代理把整篇先转写成拉丁再逐字符映射回本语文字时，字形合法（L03/L04 看不见）
但词形不存在；日文则出现中日同形字里的纯中文词（L09 按字形表不收同形字）。
词形在策略库 lexicons 表（phrase-block 用途 script-artifact），按语向整词/
子串正则判，命中即 error。
"""
import re

from plugins._lexicon import phrase_block, hits

RULE = "P105"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程：词表只登记已实证 0 假红的语向（hy/ka/hi/ja），
# zones 含 frontmatter——标题/摘要同属出稿面，注入点在正文与题录都判。
COVERAGE = {"langs": ["hy", "ka", "hi", "ja"], "zones": ["body", "frontmatter"]}

RATIONALE = {
    RULE: "REG312 实测：hy/ka 首轮出稿走「拉丁转写→码位映射」，产出 "
          "ուղեծույծ/պարդտադիր/ინსტრუქწია 一类字形合法、词形不存在的伪词；"
          "hi 出现巴利形 वज्ज（漏字应 छूटे）；ja 照抄中文词「多余」（正形 余分），"
          "L09 同形字口径不收。词形按缺陷族登记在 phrase-block（script-artifact），"
          "四语向全库 10243+ 文件 0 命中自证无假红；新伪词形出现时补数据行即可，"
          "不动代码。",
}


def run(view, emit):
    table = phrase_block(view, "script-artifact")
    for art in view.articles:
        for lg, entries in sorted(table.items()):
            if lg not in art.parsed:
                continue
            fm = art.fm(lg) or {}
            blob = "\n".join([art.body(lg) or "",
                              str(fm.get("title") or ""),
                              str(fm.get("excerpt") or "")])
            for form, meta in entries:
                got = hits(form, meta.get("mode", "regex"), blob)
                if got:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "非拉丁文字伪词形/中文词形照抄（词表 pattern %r）命中 %d 处："
                         "该语向文字合法但词形不存在，疑拉丁转写→码位映射残留，"
                         "须整语重写（正形见词表 case 注记）"
                         % (form, len(got)))


