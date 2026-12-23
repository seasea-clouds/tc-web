# -*- coding: utf-8 -*-
"""F03：标题形态（空值 / 超长 / 分隔符形状）

只禁「作分隔用」的标点：词内连字符（e-commerce）、数字区间（2–4）、数字之间的
冒号（比例/时间）放行；副标题冒号、破折号、贴空白连字符判红。

v1.42：超长时**追加一条改法**。REG427/REG428 人工终审实证：标题撞上限时旧报点
只给「%d > %d」与计数字符串，编写者只能逐字试删（ka 94→80 靠删并列项、
ne 89/si 98 同理）。改为在既有判定之外多报一条「需删 N 字符 + 可删素材顺序」，
判定口径不变（仍是 error，仍是 85 上限）。
"""
from core.consts import MAX_TITLE
from plugins._title import title_shape_errors

RULE = "F03"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter']}

RATIONALE = {
    RULE: "v1.41 立规：标题写成「Title - Subtitle」时，列表页卡片按 en dash 截断，"
                    "副标题挤到第二行且字号不一致；另有标题用冒号做副标题分隔（与站方"
                    "「标题不设副标题」的版式冲突）。放行口径经过两轮误伤修正：e-commerce "
                    "的词内连字符、2–4 的数字区间、10:30 的数字冒号都合法，一律禁会把"
                    "正确标题判红。亚美尼亚 ֊、希伯来 ־ 等文字系统自带词内连字符不在"
                    "射程（不在 TITLE_HYPHENS 表内）。"
                    "v1.42（REG427/REG428 回流）：超长报点追加一条「需删 N 字符 + 可删"
                    "素材顺序」（括注→关于/有关→品类并列→机构并列），只因旧报点无"
                    "可执行改法，编写者要逐字试删；判定与档位不变。",
}


def run(view, emit):
    for art in view.articles:
        for lg in sorted(art.parsed):
            title = (art.fm(lg) or {}).get("title", "")
            for msg in title_shape_errors(title):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)
            over = len(title) - MAX_TITLE
            if title.strip() and over > 0:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "改法：需删 %d 字符（当前 %d，上限 %d）——优先删括注，其次"
                     "「关于/有关」类赘语，再把品类并列压成单一上位词"
                     "（「A、B 和 C 类」→「A 类」）；国名与动作词（调整/修订/废止）"
                     "必留，并列处用逗号不用破折号" % (over, len(title), MAX_TITLE))
