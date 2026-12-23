# -*- coding: utf-8 -*-
"""R48：法规解读段母版要件锚点存活（R21 压缩丢要件兜底）

REG356（NMPA 2026 年第 40 号 三类器械临床试验方案咨询）阶段回流：R21 只卡
解读段字符上限（CJK 300 / 其他 1000），36 语为压上限被迫压缩 15%–20%；人工
通读发现压缩回退——删掉「第三类」限定、删掉非创新通道两分支之一、把体外诊断
试剂丢掉。P77 只看压缩比下沿与数字锚，R21 只管上限，这类「要件锚点被整项压
没」两条都看不见。

本条按「概念锚点 → 各语词形候选集」比对母版与译文解读段：母版解读段出现的
锚点，译文须有对应词形。判级（第 4 批 B4-4 回流下调，全库定性实证）：
缺 1 个给 info、缺 ≥2 个给 warning。全库模拟 {0: 4441, 1: 1619, 2: 50}：
单缺量级大且多为词形候选未覆盖（正当异译/屈折形态差异，不可消除），error→
warning→info 逐级下调消除稳定噪声；双缺 50 条经抽读定性混杂「词形缺口＋
未翻译残留稿」（REG221 bg 译文两语义俱全但候选词形不匹配、REG237 四语残留
中文未落稿），不上 error，保留 warning 提示力，补形/落稿后自然消。未配置
词形候选的语向/锚点不判（宁宽勿误杀，不靠猜词形）。

锚点候选集走 judge-forms（`R48|<anchor>|<lang>`，target=母版中文锚点），新增
篇目家族只加行不改代码。锚点是否为母版所必需，由 target 中文词在母版解读段
是否出现判定——母版没写的锚点不向译文要。正文（`<!-- original -->` 之后）
不判。
"""
from plugins import _lexicon

RULE = "R48"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG356 实测：R21 压缩下 36 语出现删「第三类」限定、删非创新通道分支、"
          "丢体外诊断试剂等要件回退，既有 R21（字符上限）/P77（压缩比与数字锚）"
          "均不拦。本条以母版解读段锚点为基准做存活比对：母版出现的锚点译文须"
          "有词形。第 4 批 B4-4 回流下调判级：全库模拟 {0缺失: 4441, 1缺失: 1619, "
          "2缺失: 50}，单缺多为词形候选未覆盖（正当异译/屈折差异，不可消除），"
          "降 info 消除稳定噪声；双缺经抽读（REG221 be/bg、REG237 de/hu/nl/pl）"
          "定性混杂词形缺口与未翻译残留稿，不上 error，保 warning 提示力。"
          "词形候选按语向入 judge-forms（R48|<anchor>|<lang>，target=母版中文"
          "锚点），未配置不判，避免猜词形误杀；只判解读段，正文"
          "（<!-- original --> 之后）不判。",
}

_MARK = "<!-- original -->"


def _head(text):
    return text.split(_MARK, 1)[0] if _MARK in text else text


def evaluate(master_head, trans_head, rows, lang):
    """返回译文缺失的锚点 key（role）列表。

    rows: [{lang, role, target, value}]；只判「母版含 target 且该语向配了
    候选词形」的锚点。母版未要求、或未配候选的锚点跳过，不参与计数。
    """
    if not master_head or not trans_head:
        return []
    m_low = master_head.casefold()
    t_low = trans_head.casefold()
    by_role = {}
    for r in rows:
        if r.get("lang") != lang:
            continue
        role = r.get("role") or ""
        if not role:
            continue
        spec = by_role.setdefault(role, {"zh": r.get("target") or "", "stems": []})
        if r.get("value"):
            spec["stems"].append(r["value"])
    missing = []
    for role, spec in by_role.items():
        zh = spec["zh"].strip()
        if zh and zh.casefold() not in m_low:
            continue                      # 母版未要求该锚点
        stems = [s for s in spec["stems"] if s]
        if not stems:
            continue                      # 未配候选，不判
        if not any(s.casefold() in t_low for s in stems):
            missing.append(role)
    return missing


def severity_of(missing):
    """缺失锚点数 → 判级：≥2 warning，1 info，0 不判。"""
    if len(missing) >= 2:
        return "warning"
    if len(missing) == 1:
        return "info"
    return None


def run(view, emit):
    rows = _lexicon.judge_rows(view, RULE)
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        m_head = _head(art.body(ml) or "")
        if not m_head:
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            t_head = _head(art.body(lg) or "")
            if not t_head:
                continue
            missing = evaluate(m_head, t_head, rows, lg)
            sev = severity_of(missing)
            if sev == "warning":
                emit(RULE, "warning", "%s/%s" % (lg, art.slug),
                     "解读段缺失 %d 个母版要件锚点（%s）：R21 压缩可能把整层要件"
                     "压没，或该语词形候选未覆盖实际译文（正当异译），请回读中文"
                     "母版同序解读段"
                     % (len(missing), "、".join(missing)))
            elif sev == "info":
                emit(RULE, "info", "%s/%s" % (lg, art.slug),
                     "解读段缺 1 个母版要件锚点（%s）：多为词形候选未覆盖，可回读"
                     "母版同序块确认；确为压缩回退则补译或补 judge-forms 词形"
                     % missing[0])


