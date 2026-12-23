# -*- coding: utf-8 -*-
"""P43：禁用译法（词形合法、语法通顺、其余判据全绿，只有「该用哪个词」能拦）

全篇匹配、不分块：正文 + title + excerpt + references 标题四个面。
"""
from plugins._glossary import glossary_findings

RULE = "P43"
RULES = [RULE]
PHASE = 30
CATEGORY = "glossary"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "glossary"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body", "frontmatter"]}

RATIONALE = {
    RULE: "r5 审读实证：vi 把「进场」写成 vào sân（进院子的字面义）、ta 把"
          "「诊断」写成 நோயறிதல்（疾病诊断）、si 写成 රෝග විනිශ්චය（疾病判别）——"
          "三处词形合法、语法通顺、其余判据全绿，只有「这个概念在本篇只能用"
          "哪个词」能拦。禁用语必须四个面全扫：只扫正文时，title/excerpt/"
          "references 的残留被正文层掩盖，列表页仍显示错误词形。匹配按词形"
          "分档（单字整词、短语与带 * 词干子串、zh/ja/th 子串），源自 hy "
          "«ՉՈՒՆ»⊂«չունի» 的自碰事故。"
          "v1.95（REG370/af 回流 2026-12）：A12 zh 锚条款只查锚块（避免误伤"
          "该词在别处的合法本义，射程不放宽），锚块外命中只计不报——编写者"
          "按「全篇实际出现次数」写修复断言时与机检条数静默偏差（af "
          "ouditverslag 实测全篇 4 处报 3 处，assert count==3 直接失败）。"
          "v1.95 报点补对账读数：锚块模式且全篇计数 > 射程内计数时，报点"
          "追加「全篇实际 M 处，锚块射程外 K 处未计（修复后按全篇计数核对）」；"
          "判定面不变，只改输出层。"
          "v1.96（E-04 ur 回流 2026-12）：重复词对形禁用词（两 token casefold "
          "相同，如 banned:ur-redup-idiom «ایک ایک»）改按**整词边界**判——"
          "«ایک ایکسپورٹر»（一个出口商）曾被词内命中成 «ایک ایک»，改写后"
          "语感受损；该形状在任何文字系统都不该是更长词的词内片段。其余"
          "多词短语维持子串口径（屈折语格尾需要子串宽容），收窄面只限"
          "重复词对这一类（共享层 plugins/_glossary.py `_ban_spec`）。",
}


def run(view, emit):
    for rule, sev, loc, detail in glossary_findings(view):
        if rule == RULE:
            emit(rule, sev, loc, detail)
