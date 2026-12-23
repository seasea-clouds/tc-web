# -*- coding: utf-8 -*-
"""I10：正文引用的图片必须存在于包内 images/<slug>/

I06 只判「包内已有的图是否被正文引用」（防白占体积），I05 只判路径形状。
两者都过、但正文引用的文件名在 images/<slug>/ 里根本不存在时，机检全绿，
站点图集装配后裂图 404——B-10 实测：正文引 b-10-cover.webp 而包内只有
cover.webp（清单同一致），三条判据各自为真，裂图无人报。

本条与 I05 分开：I05 管「路径写法」，这条管「引用目标存在」；与 I06 分开：
I06 管「包内图不闲着」，这条管「引用不悬空」。修复动作不同：
I05 改路径写法，I06 删图或补引用，本条补文件或改文件名。
"""
import re

RULE = "I10"
RULES = [RULE]
PHASE = 80
CATEGORY = "assets"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "images"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['images', 'body']}

RATIONALE = {
    RULE: "B-10 实测（2026-12-03）：zh 母版正文引用 b-10-cover.webp，"
          "包内实际只有 cover.webp（封面按 I02 契约重命名，正文引用忘了跟着改）。"
          "I05 形状合法、I06 三个包内图都有人引、M08 清单与实际一致，三条各自"
          "为真、机检 0 error，而站方按 slug 装配图集后正文那格裂图 404。"
          "「正文引用的文件名 ∈ 包内 images/<slug>/」这个方向此前无人判："
          "I06 是反向（图→正文），M08 是清单→实际，I05 只看形状。故单列一条，"
          "逐语判正文所有图片引用，凡不在 art.images 里的文件名即报。",
}


def run(view, emit):
    for art in view.articles:
        known = set(art.images.keys())
        for lg in art.langs:
            tag = "%s/%s" % (lg, art.slug)
            for i, ln in enumerate(art.body(lg).split("\n"), 1):
                for m in re.finditer(r"!\[[^\]]*\]\(([^)\s]+)", ln):
                    url = m.group(1)
                    if re.match(r"^https?://", url):
                        continue
                    mm = re.match(r"^/images/insights/%s/([^/]+\.webp)$"
                                  % re.escape(art.slug), url)
                    if not mm:
                        continue  # 形状由 I05 管
                    if mm.group(1) not in known:
                        emit(RULE, SEVERITY, tag,
                             "第 %d 行引用的图片 %s 在包内 images/%s/ 不存在（站点装配后裂图）"
                             % (i, mm.group(1), art.slug))


