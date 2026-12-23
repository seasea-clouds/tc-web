# -*- coding: utf-8 -*-
"""P185：非 zh/ja 语向正文的裸汉字残留

REG401 实证（db-write-2，2026-12-09 提出，2026-12-15 落地）：fa 残留「委托」、
th 残留「要求/构成」、ka/bn/hi/ta/ne/si 照抄英文 `;` 全部机检全绿——子代理
译稿把母版实词直接留在译文句子里，机检零覆盖（P08 只看混文字 token，
P30 只看拉丁残留比例）。人工逐语直读才能发现，成本极高。

判据：非 zh/ja 语向 body 块内出现 CJK 统一表意文字（U+4E00–9FFF）即报
warning，除非命中点处于以下**合法保留上下文**（全库 24,076 份稿实测豁免后
剩余 0 处）：
  A. 命中串后 8 字符内有 ®/™/©（商品名商标符，如「速解灵®」）；
  B. 命中点前后 24 字符窗口内有引号/书名号/括号（«»“”„"'「」『』〈〉《》（），
     覆盖商品名、公司名、官方证件名如「港澳居民來往內地通行證」）；
  C. 所在块为表格行（≥2 个 | ，证号/商品列照抄母版）；
  D. 命中串匹配证书号模式（后接 字号/证字/备字/字第 或「第…号」，如
     「外兽药证字47号」「国妆原备字」）；
  E. 命中串后 4 字符内有「+」（编号组装规则说明，如「国妆特字 + 4자리 연도」）。

报 warning 不阻断：剩余命中绝大多数是真漏翻，但汉字在拉丁/阿拉伯等语向
也可能出现在罕见专名里，留人工裁定。
"""
import re

RULE = "P185"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG401 回流（2026-12-15 落地）：fa/th/ka/bn/hi/ta/ne/si 正文残留"
          "母版汉字实词（委托/要求/构成），机检全绿。P08 只判混文字 token"
          "（同一词内两种字母系统），P30 只看拉丁残留比例，「整词中文残留」"
          "两者都不覆盖。本条按块扫 CJK 统一表意文字，商标/引号/表格/证号/"
          "组装规则五类豁免后全库剩余 0 处（RAW 251 → 豁免 244），报 warning"
          "供人工裁定。",
}

_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")
_QUOTE = re.compile(r"[«»“”„‟\"'「」『』〈〉《》（）]")
_MARK = re.compile(r"[®™©]")
_CERT = re.compile(r"[\u4e00-\u9fff]{0,12}(?:字号|证字|备字|字第|第[0-9０-９一二三四五六七八九十]{0,6}号)")
_SKIP = ("zh", "ja")


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), text)
    return text


def _ctx(blk, a, b):
    return blk[max(0, a - 24):b + 24].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            if lg in _SKIP:
                continue
            hits = []
            for bi, blk in enumerate(getattr(art, "blocks")(lg), 1):
                if "<!-- original -->" in blk:
                    continue
                mb = _mask(blk)
                is_table = mb.count("|") >= 2
                for m in _CJK_RUN.finditer(mb):
                    a, b = m.start(), m.end()
                    tail = mb[b:b + 8]
                    if _MARK.search(tail):
                        continue                    # A 商标
                    if (_QUOTE.search(mb[max(0, a - 24):a])
                            or _QUOTE.search(mb[b:b + 24])):
                        continue                    # B 引号窗口
                    if is_table:
                        continue                    # C 表格
                    if _CERT.match(mb[a:a + 16]) or _CERT.search(mb[max(0, a - 16):b + 8]):
                        continue                    # D 证号（含「外兽药证字47号」被数字断开后的「号」残段）
                    if "+" in mb[b:b + 40]:
                        continue                    # E 组装规则（含括注较长的「国妆网备进字(약칭) + 4자리」形）
                    hits.append((bi, _ctx(blk, a, b)))
            if not hits:
                continue
            parts = ["第%d块 …%s…" % (b, x[:40]) for b, x in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "%s 正文残留中文实词 %d 处（母版词漏翻/照抄；引号、表格、商标、"
                 "证号上下文已豁免）—— %s%s" % (lg, len(hits), "；".join(parts), more))
