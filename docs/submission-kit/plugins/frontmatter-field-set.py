# -*- coding: utf-8 -*-
"""F02：frontmatter 字段集合恰好等于白名单

缺字段、多字段分两条报。法规多一个 related_service 合法字段。
"""

# FRONTMATTER_KEYS（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）

FRONTMATTER_KEYS = ["title", "slug", "date", "category", "excerpt", "references"]

# FRONTMATTER_KEYS_REG（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）
# v1.59：法规（kind="regulation"）用另一套 frontmatter / 必填字段。
# 两类共用同一个检查脚本与其余全部规则，只有以下差异。
# v1.66（用户裁定）：法规只有两个日期 —— 发布日 published_at、施行日 effective_at。
# 原来那个 date（「投稿日期」）与 published_at 语义重复，是 R16 报错的根源，直接删掉。
FRONTMATTER_KEYS_REG = ["title", "slug", "category", "excerpt",
                        "doc_number", "issuer", "published_at", "effective_at",
                        "status", "source_url", "related_service"]

# FRONTMATTER_REQUIRED_REG（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）
# related_service 允许缺省；其余必须齐
FRONTMATTER_REQUIRED_REG = [k for k in FRONTMATTER_KEYS_REG if k != "related_service"]


RULE = "F02"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter']}

RATIONALE = {
    RULE: "v1.15 实测：某语多写了 `cover:` 字段（旧模板残留），站方 gray-matter"
                    "把它当正文数据透传，页面里多出一行裸文本；另一语把 references 写坏后"
                    "整字段消失，只报「少了 1 条参考」看不出是字段没了。"
                    "缺/多两侧分别报，因为修复动作不同（补字段 vs 删字段）。",
}


def run(view, emit):
    for art in view.articles:
        keys = FRONTMATTER_KEYS_REG if art.is_reg else FRONTMATTER_KEYS
        required = FRONTMATTER_REQUIRED_REG if art.is_reg else FRONTMATTER_KEYS
        for lg in art.langs:
            fm = art.fm(lg)
            missing = [k for k in required if k not in fm]
            if missing:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "frontmatter 缺字段: %s" % ", ".join(missing))
            extra = [k for k in fm if k not in keys]
            if extra:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "frontmatter 多出字段: %s（只允许 %s）"
                     % (", ".join(extra), ", ".join(keys)))


