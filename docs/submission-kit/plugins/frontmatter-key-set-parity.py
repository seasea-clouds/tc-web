# -*- coding: utf-8 -*-
"""P177：frontmatter 键集与母版逐语比对（多键/缺键即报，warning 起步）

REG427 回流（2026-12-13）实证：8 语（ar/be/fa/he/hy/ka/ru/uk）多写了
`images: []`，而 zh 母版 11 键无 `images`；48 语其余 40 语都正确。
`F06` 只比 `category` 值，不比**键集**。键集不齐会让下游渲染按语向
分支（有的语向有 images 位、有的没有），属结构级缺陷。

判定：以母版（zh 优先）frontmatter 键集为基准，每个译语键集必须与
基准完全一致——多键、缺键各点名，一篇同语合并为一条。键集比对是
零误伤空间：正常翻译不增删 frontmatter 键。全库探针唯一存量不一致
是 REG401 的 47 语 `related_service`（真实缺陷，留篇目线修复），
故先定 warning，REG401 修复后升 error。
"""
import re

RULE = "P177"
RULES = [RULE]
PHASE = 70
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "REG427 回流（2026-12-13）：8 语多写 `images: []`（zh 母版无该键），"
          "F06 只比 category 值，键集无判据；键集不齐会让下游渲染按语向"
          "分支。多键/缺键都报，同语合并一条；键集比对零误伤空间——正常"
          "翻译不增删 frontmatter 键。全库探针（478 条 / 22136 语文件）："
          "唯一存量不一致是 REG401 全部 47 语多写 `related_service`（zh 缺"
          "该键，真实结构缺陷，留给篇目线修复）。按存量不追溯先定 warning，"
          "REG401 修复后升 error（升级路径记 RATIONALE）。",
}


def _keys(fm):
    if not isinstance(fm, dict):
        return set()
    return set(k for k in fm.keys())


def run(view, emit):
    for art in view.articles:
        ctx = getattr(art.pkg, "ctx", None)
        ml = (getattr(ctx, "master_lang", None)
              or ("zh" if "zh" in art.parsed
                  else "en" if "en" in art.parsed
                  else (sorted(art.parsed)[0] if art.parsed else "zh")))
        base = _keys(art.fm(ml) if hasattr(art, "fm") else
                     (art.parsed.get(ml) or (None,))[0])
        if not base:
            continue
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            fm = art.fm(lg) if hasattr(art, "fm") else \
                (art.parsed.get(lg) or (None,))[0]
            keys = _keys(fm)
            missing = sorted(base - keys)
            extra = sorted(keys - base)
            if not missing and not extra:
                continue
            parts = []
            if missing:
                parts.append("缺键: " + ", ".join(missing))
            if extra:
                parts.append("多键: " + ", ".join(extra))
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "frontmatter 键集与母版 %s 不一致（%s）——键集必须逐语"
                 "照抄母版，多键/缺键会让下游渲染按语向分支"
                 % (ml, "；".join(parts)))
