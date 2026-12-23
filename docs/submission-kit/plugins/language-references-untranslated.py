# -*- coding: utf-8 -*-
"""L08：references 第 N 条标题与英文相同（须翻译）；references 标题 CJK 残留。

按序号比对 references[].title 与 en 同名条目；同一语向只报首条。
v2（G-13 回流 2026-12-16）：en 自己照抄中文时旧版把下游语向全判红、
指错对象；本版加两条——① en 标题含 CJK 直接报「en 未翻译」；
② 非 zh/ja 语向 references 标题含汉字即报（references 层原无 CJK 检查，
L09/P56 只扫正文）。全库反证：526 篇 en 稿零存量 CJK，误伤面为零。
"""
import re

_CJK = re.compile(r"[\u4e00-\u9fff]")

RULE = "L08"
RULES = [RULE]
PHASE = 70
CATEGORY = "language"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter', 'body']}

RATIONALE = {
    RULE: "v1.34 实测：references 的标题停留在英文，正文完全译好——因为写手"
                    "把 references 当成「引用信息不用翻」的元数据。站方文章页会把"
                    "它渲染成参考资料列表，非英文语向出现整段英文书目。按序号比对，"
                    "每语只报第一条，避免 3-4 条全同时刷 4 条。"
                    "v2（G-13 回流）：en 自己照抄中文时旧版报「es/fr 与英文相同」"
                    "指错对象（连 zh 一起报）——en 标题含汉字直接报「en 未翻译」；"
                    "非 zh/ja 语向 references 标题含汉字即报（references 层原无 "
                    "CJK 检查，L09/P56 只扫正文）。全库 526 篇 en 稿零存量误伤。",
}


def run(view, emit):
    for art in view.articles:
        en_titles = [str(r.get("title") or "").strip()
                     for r in (art.en[0].get("references") or [])]
        if not en_titles:
            continue
        # v2①：en 自己照抄中文 —— 报 en，不再让下游语向背锅
        en_hit = next((i for i, t in enumerate(en_titles) if _CJK.search(t)), None)
        if en_hit is not None:
            emit(RULE, SEVERITY, "en/%s" % art.slug,
                 "en references 第 %d 条标题含中文（en 未翻译；下游按 en 比对会指错对象）：%s"
                 % (en_hit + 1, en_titles[en_hit][:40]))
        for lg in art.langs:
            if lg == "en":
                continue
            refs = art.fm(lg).get("references") or []
            for idx, ref in enumerate(refs):
                title = str(ref.get("title") or "").strip()
                # v2②：非 zh/ja 语向 references 标题含汉字即报（正文 L09/P56 不覆盖此层）
                if lg not in ("zh", "ja") and _CJK.search(title):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "references 第 %d 条标题含中文（须译为本语）：%s"
                         % (idx + 1, title[:40]))
                    break
                if idx < len(en_titles) and en_titles[idx] \
                        and title == en_titles[idx]:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "references 第 %d 条标题与英文相同（须翻译）" % (idx + 1))
                    break


