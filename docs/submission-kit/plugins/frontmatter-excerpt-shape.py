# -*- coding: utf-8 -*-
"""F07：excerpt 长度上限且不得等于 title

185 字符上限；180 起给软提示；摘要是标题的复读等于没写摘要。
"""
from core.consts import MAX_EXCERPT

RULE = "F07"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter']}

# REG401 回流（2026-12-15）：185 是硬上限，但 af/id/ms/sw/th/vi 实测初稿
# 218–340 字符、删 33–155 字符才过线——到 185 才报已经来不及组织改写。
# 180 起给 info 软提示，出稿阶段一次写对；不升 error。
_SOFT_EXCERPT = 180

RATIONALE = {
    RULE: "v1.15 实测：某语摘要 300+ 字符（把首段整段粘进 excerpt），"
                    "列表页卡片被撑破；另一语摘要与标题逐字相同，列表页标题重复两遍。"
                    "两个红面合并成一条，是因为修复动作同源：重写这行摘要文案。"
                    "REG401 回流：180–185 区间给 info 软提示（含超出量），"
                    "提示先于 error，便于出稿阶段收敛。",
}


def run(view, emit):
    for art in view.articles:
        for lg in art.langs:
            fm = art.fm(lg)
            title = str(fm.get("title") or "")
            excerpt = str(fm.get("excerpt") or "")
            if len(excerpt) > MAX_EXCERPT:
                # REG322 回流（2026-12-04 第 1 批）：出稿侧按同串自测
                # 84/184 却被判 86/186——口径不明只能反复跑机检试错。
                # 消息直接给出计数口径与计数字符串前 40 字符。
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "excerpt 超长（%d > %d；Python len 原始码点计数，"
                     "计引号/换行/组合符；计数字符串前 40 字符 %r）"
                     % (len(excerpt), MAX_EXCERPT, excerpt[:40]))
            elif len(excerpt) > _SOFT_EXCERPT:
                emit(RULE, "info", "%s/%s" % (lg, art.slug),
                     "excerpt 接近上限（%d/%d，超软阈值 %d 字符；先于 185 硬上限"
                     "提示，便于一次改到位）"
                     % (len(excerpt), MAX_EXCERPT, len(excerpt) - _SOFT_EXCERPT))
            if excerpt and excerpt.strip() == title.strip():
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "excerpt 不能与 title 相同")


