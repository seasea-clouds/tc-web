# -*- coding: utf-8 -*-
"""R42：B35「可不提交」被译成禁止提交（义务方向反转）

REG298 审计发现 it 把「可不提交本条第（二）和（三）项内容」译成
「non devono essere presentati」——豁免变成禁止，权利义务方向相反，但
句法、块数、术语都正常。本条以中文母版含「可不提交」的块为锚，逐语同块序
扫禁止性短语；命中即 error。

只扫否定义务短语，不扫一般「不」字，避免误伤「不满足条件」等条件句。
"""
import re

RULE = "R42"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG298 逐语审计实证（2026-11-27）：B35 中文「可不提交本条第（二）"
          "和（三）项内容」是豁免，it 译成「non devono essere presentati」"
          "（不得提交），义务方向完全相反；旧机检 0 error。REG16 也出现过"
          "「可不提交」→「must not submit」的反转，故立通用块级判据。",
}

_FORBID = (
    "must not", "shall not", "may not submit", "may not be submitted",
    "not permitted", "not allowed", "prohibited", "interdit", "verboten",
    "vietato", "proibido", "verboden", "non devono", "non deve",
    "non possono", "non può", "no deben", "não devem", "não pode",
    "ne doivent pas", "ne doit pas", "ne peuvent pas", "ne peut pas",
    "dürfen nicht", "darf nicht", "nicht gestattet", "nesmí", "nesmú",
    "nesmie", "nesmějí", "ne smí", "ne sme", "ne smiju", "ne smeju",
    "nie wolno", "nie mogą", "nie może", "nem szabad", "nem lehet",
    "ei saa", "ei tohi", "ei või", "må ikke", "må ikkje", "får ikke",
    "får inte", "får icke", "не должны", "не должен", "не мають",
    "не має", "не павінны", "не павінен", "не сме", "не смеят",
    "не смију", "не смеју", "забранено", "забранен", "запрещено",
    "заборонено", "забаронена", "yasak", "qadağan", "ممنوع",
    "निषिद्ध", "নিষিদ্ধ", "තහනම්", "விலக்கப்பட்ட", "నిషేధ",
    "ನಿಷೇಧ", "നിരോധ", "bị cấm", "không được phép", "dilarang",
    "tidak dibenarkan",
)


# 站方 11-29 回流：禁止短语必须与「提交」动作同句才算义务反转。
# REG298 的 it「non devono essere presentati」有 present；而 cnipa-trademark
# 的 de「sie darf nicht einfach eine Fotokopie sein」（不能简单复印）无提交
# 动作，是合法禁止，旧判据扫整块误报 16 语。
_SUBMIT_WORDS = (
    "submit", "submitted", "submission", "present", "presented", "presentation",
    "file", "filed", "filing", "einreich", "vorleg", "vorgeleg", "vorlage", "übermitt",
    "presenta", "presentar", "entreg", "sousmet", "soumet", "dépos", "depos",
    "podáv", "předlo", "predlo", "prilo", "wymagane", "zło", "benyújt", "beküld",
    "инsend", "indsende", "levere", "presentera", "læg", "anmeld",
    "подач", "представ", "отправ", " Mandatory", "szükséges", "kell",
    "töz", "tész", "esetén", "kérvény",
)


def _sentences(text):
    return re.split(r"(?<=[.;;!?。！？；])\s+|\n+", text or "")


def _has_submit(sent):
    low = sent.lower()
    return any(w.lower() in low for w in _SUBMIT_WORDS)


def run(view, emit):
    for art in view.articles:
        zblocks = art.blocks("zh")
        if not zblocks:
            continue
        idx = None
        for i, b in enumerate(zblocks):
            if "可不提交" in b:
                idx = i
                break
        if idx is None:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            blocks = art.blocks(lg)
            if idx >= len(blocks):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "豁免提交段缺失：母版第 %d 块含「可不提交」，译文只有 %d 块"
                     % (idx + 1, len(blocks)))
                continue
            low = blocks[idx].lower()
            hit = next((p for p in _FORBID
                        if any(p in s.lower() and _has_submit(s)
                               for s in _sentences(blocks[idx]))), None)
            if hit:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "豁免被译成禁止提交：母版第 %d 块为「可不提交」，"
                     "译文同块出现禁止性短语 %r，义务方向反转" % (idx + 1, hit))


