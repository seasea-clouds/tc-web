# -*- coding: utf-8 -*-
"""R62：标题第二分句只剩一个年份（悬空尾巴，疑丢场景限定层）

REG357-cac 实证：zh 标题 `中国简化小型个人信息处理者合规义务，10万人以下企业适用`
——第二分句是**适用范围限定层**（谁被覆盖）。46 个语向里有 40 多个把第二分句写成
`…, 2026`，既不成句、也不表适用对象，读者从标题看不出适用门槛；而 R20（标题标点
逐类同构）只数逗号个数，F03 只判分隔符形状，F07 只判长度，全都放行。
本方只抓「逗号 + 四位年份」收尾这一可判定形，warning 级，交人工改写成真正的
范围分句（或删掉该分句，把范围留给摘要）。
"""
import re

RULE = "R62"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "REG357-cac 立规：法规 zh 标题的第二分句常是适用范围（「10万人以下企业适用」），"
          "译文把它换成「, 2026」后，标题字数、逗号个数、分隔符形状全部合规，"
          "但语义层丢了「谁适用」这一层。year-tail 是这类退化的共同外形，"
          "判 warning 级：既提示改写，又不把「…，2026年施行」这类合法写法判死"
          "（母版本身也以年份收尾时不报）。",
}

_TAIL_RE = re.compile(r"[,，\u060c\u3001]\s*(?:19|20)\d{2}\s*$")


def run(view, emit):
    for art in view.articles:
        zh_title = ((art.fm("zh") or {}).get("title") or "")
        if _TAIL_RE.search(zh_title.strip()):
            continue                      # 母版自己就以此收尾，不是退化
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            title = ((art.fm(lg) or {}).get("title") or "").strip()
            if not title:
                continue
            m = _TAIL_RE.search(title)
            if not m:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "标题以「逗号+年份」收尾（…%s），第二分句不成句；"
                 "zh 标题该分句是适用范围限定层，须改写成范围句或删去" % m.group(0))


