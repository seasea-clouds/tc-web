# -*- coding: utf-8 -*-
"""P173：非拉丁语向标题/摘要逐字相同 ≥3 —— 模板样稿残留指纹（E-02① 最高危）

2026-12-12 实测事故：`start` 把样稿《China Entry Checklist for Food
Exporters》铺满 48 语，slug 已替换、文件齐全，`check` 全绿——任何编写者
都可能把样稿当母版翻译 47 语。slug 残留在 start 的骨架自检里已有覆盖
（B4-5），缺的是「正文/题录仍是模板文案」这一层。

判别锚：正常流程 47 语从 zh 母版互译，非拉丁脚本语向（zh/ja/ko/ar/he/
hi/ru/el/ka/hy/th/ur/bn/ne/si…）的标题与摘要不可能**逐字相同**；模板
复制则全语一致。取 ≥3 个非拉丁语向逐字相同为 error——阈值 3 给
zh/ja 这类共享汉字的短标题（如「輸入許可」）留出共存空间，单字面巧合
（2 语）不报。拉丁语向之间的英文残留不在本条射程：P30 只查非拉丁文字语向（NON_LATIN_SCRIPT_LANGS），拉丁语向残留由 P43 禁用契约等兜底（REG435 回流 2026-12-17 修正旧表述）。

对 title 与 excerpt 分别成簇判定；命中即 error 并点名相同文案前 60 字。
"""
from core.consts import LOCALES

RULE = "P173"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["meta", "parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["frontmatter", "metadata"]}

RATIONALE = {
    RULE: "E-02① 回流：样稿被 start 铺满 48 语后 check 全绿，只有人读 zh "
          "才发现。slug 层残留已有骨架自检，本判据补「文案层」指纹：非拉丁"
          "语向标题/摘要逐字相同 ≥3 即模板残留。阈值 3 避开 zh/ja 共享汉字"
          "短标题的合法巧合；P30 只查非拉丁语向；拉丁语向残留由 P43 禁用契约兜底（REG435 回流 2026-12-17 修正旧表述）。",
}

THRESHOLD = 3


def _non_latin(s):
    """标题/摘要主体是否非拉丁脚本。拉丁字母占比 < 一半判非拉丁——
    zh/ja/ko/ar/he/ru/el/ka/hy/th/ur/bn/ne/si 全中，en/es/fr/vi 排除；
    zh 标题里夹 GB 2760 这类拉丁片段不影响判定。"""
    letters = [c for c in s if c.isalpha()]
    if len(letters) < 2:
        return False
    latin = sum(1 for c in letters if c.isascii() and c.isalpha())
    return latin * 2 < len(letters)


def _clusters(art, key):
    """非拉丁语向中逐字相同的文案簇：{text: [lang, ...]}，只留 ≥2 语簇。"""
    buckets = {}
    for lg in art.parsed:
        val = str((art.fm(lg) or {}).get(key) or "").strip()
        if not val or not _non_latin(val):
            continue
        buckets.setdefault(val.casefold(), []).append(lg)
    return {v: lgs for v, lgs in buckets.items() if len(lgs) >= 2}


def run(view, emit):
    for art in view.articles:
        if art.meta_state not in ("ok", "empty"):
            continue
        for key in ("title", "excerpt"):
            for text, lgs in sorted(_clusters(art, key).items(),
                                    key=lambda x: -len(x[1])):
                if len(lgs) < THRESHOLD:
                    continue
                emit(RULE, SEVERITY, art.slug,
                     "%s 在 %d 个非拉丁语向逐字相同（%s…）：%s——疑似模板"
                     "样稿残留，正文/题录仍是模板文案未翻译"
                     % (key, len(lgs), text[:60],
                        " ".join(sorted(lgs))))
