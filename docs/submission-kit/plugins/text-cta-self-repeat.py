# -*- coding: utf-8 -*-
"""P123：文末 CTA 链接文字不得在本语正文里字面重复

A-02 洞察线阶段 5 回流：ja 把「お問い合わせください」既写在链接外又做链接
文字（`[お問い合わせください](/ja/packages/)までお気軽にお問い合わせください。`），
同一句出现两次同一串，读起来像模板拼接错误。pt/ru/ar 的近义重复
（`fale com a nossa equipe … [fale conosco]`）词面不同，无法零误报机检，
按 R62 交逐语直读；本判据只收**字面重复**这一类。

存量预检：64 个洞察条目 × 48 语全扫，CTA 链接文字在链接外同现 = 0 命中；
官方尺（template/insight）零命中。只作用洞察线（法规线 CTA 由站点固定渲染）。
"""
import re

RULE = "P123"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight"]
NEEDS = ["body"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "A-02 逐语直读实测：ja CTA 链接文字与紧邻前文逐字相同，属模板拼接"
          "残留；同篇 pt/ru/ar 是近义短语重复（词面不同），存量预检显示若按"
          "近义判会在已过审的 A-05.pt、N4.ja 上误报，故不收。本判据只判"
          "「CTA 链接文字在链接前后 100 字符窗口里字面再现」——同一串在一句"
          "里出现两次没有任何合法语用，64 篇存量零命中。"
          "法规线 CTA 由站点固定渲染，整类豁免。",
}

_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")
_WINDOW = 100


def run(view, emit):
    for art in view.articles:
        if art.kind != "insight":
            continue
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            for m in _LINK.finditer(body):
                label, url = m.group(1).strip(), m.group(2)
                if not label or "/packages/" not in url:
                    continue
                left = body[max(0, m.start() - _WINDOW):m.start()]
                right = body[m.end():m.end() + _WINDOW]
                near = (left + " " + right).lower()
                needle = label.lower()
                if needle in near:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "CTA 链接文字 %r 在链接前后重复出现；"
                         "删除链接外的同串，只留本语链接文字" % label)


