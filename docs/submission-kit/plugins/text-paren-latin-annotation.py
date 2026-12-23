# -*- coding: utf-8 -*-
"""P106：非拉丁语向正文的英文括注（概念注解未本地化）

zh 母版「注册（registration）」类双语标注在译文层应只留本语词形；
子代理常把括注里的英文原样带进 bn/hi/ne/si/ta/ur/th 等非拉丁正文。
P30 按「拉丁词≥2 次」计数放行单次括注，本条按结构（小写英文整词括注）
补位。法定逐字英文串（官方英文名/附件名）由 phrase-block 用途
paren-latin-exempt 数据行豁免；罗马数字与带点 URL/文件名不判。
"""
import re

from core.consts import NON_LATIN_SCRIPT_LANGS
from plugins._lexicon import phrase_block

RULE = "P106"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

# 判据真实射程：全部非拉丁语向（词表豁免行按 * 全语向生效）；
# 只扫正文块（题录层英文括注由 R27/人工审校管）。
COVERAGE = {"langs": ["ar", "be", "bg", "bn", "el", "fa", "he", "hi", "hy",
                      "ja", "ka", "km", "ko", "lo", "my", "ne", "ru", "si",
                      "sr", "ta", "th", "uk", "ur", "zh"],
            "zones": ["body"]}

RATIONALE = {
    RULE: "REG312 实测：bn/hi/ne/si/ta/ur 把「注册（registration）」「备案（filing）」"
          "的英文括注原样带进非拉丁正文，th 残留「QR code」——P30 按拉丁词≥2 次计数，"
          "单次括注全部放行。本条按**结构**补位：非拉丁语向正文里整段小写英文词的圆括注"
          "即报。法定逐字英文串（REG310 官方英文名 (third amendment)、o047 声明内 "
          "(country or area)、附件名 (xls)/(docx)）由 phrase-block 用途 "
          "paren-latin-exempt 数据行豁免；罗马数字括注与带点 URL/文件名不判。"
          "warning 级：存量他线条目（franchising/traceability 等 8 处）由各自负责人"
          "裁定，不阻塞打包；本线新稿见一条清一条。",
}

_PAREN = re.compile(r"\(([a-z][a-z ,&/-]{1,40})\)")
_TOKEN = re.compile(r"[a-z]+")
_ROMAN = set("ivxlcdm")


def run(view, emit):
    ex = {v for v, _m in phrase_block(view, "paren-latin-exempt").get("*", ())}
    for art in view.articles:
        ml = art.master_lang
        for lg in sorted(art.parsed):
            if lg not in NON_LATIN_SCRIPT_LANGS or lg == ml:
                continue
            body = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", art.body(lg) or "")
            for s in ex:
                body = body.replace("(" + s + ")", " ")
            for m in _PAREN.finditer(body):
                seg = m.group(1)
                toks = _TOKEN.findall(seg)
                if not toks or not any(len(t) >= 3 for t in toks):
                    continue
                if all(set(t) <= _ROMAN and t for t in toks):
                    continue
                ln = body.count("\n", 0, m.start()) + 1
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "非拉丁语向第 %d 行出现英文括注「(%s)」：概念注解应写本语词形；"
                     "若属法定逐字英文串，登记 paren-latin-exempt 数据行豁免"
                     % (ln, seg))


