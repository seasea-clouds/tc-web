# -*- coding: utf-8 -*-
"""P175：题录目的地锚点（zh 题录含「输华/对华/出口中国」→ 译语题录须含本语中国词形）

母版题录（references[].title）带目的地锚（输华/对华/出口中国/销往中国/
中国境内/进口中国）时，目的地是题录的核心信息——译语题录漏掉本语
「中国」词形，读者无法从参考资料判断该法规与中国的关系（D-08 实测：
si 题录漏译目的地，人工直读才发现）。词形按语登记在策略库
`china-dest`（正则、大小写不敏感，词干覆盖屈折），条件完全由 zh 母版
题录驱动、跨篇通用；同语只报首条（L08 同型，防多条刷屏）。
"""
import re

from plugins import _lexicon

RULE = "P175"
RULES = [RULE]
PHASE = 70
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["frontmatter"]}

RATIONALE = {
    RULE: "D-08 回流（2026-12-13）：zh 题录「输华」是题录四要素之首（目的地），"
          "译语题录漏掉本语中国词形后参考资料失去目的地信息。词形入策略库"
          " china-dest（47 语，词干覆盖屈折），warning 级——题录压缩预算下"
          "允许省略次要要素，但目的地缺失须点名交人工裁定。"
          "编号说明：FEEDBACK 建议 P153 已被占用（金额算式括注），本判据顺延 P175。",
}

# zh 题录目的地锚触发词形（母版侧条件）
_ZH_ANCHOR = re.compile("输华|对华|出口中国|销往中国|中国境内|进入中国|进口中国"
                        "|中国(市场|大陆)")


def run(view, emit):
    for art in view.articles:
        ctx = getattr(art.pkg, "ctx", None)
        ml = (getattr(ctx, "master_lang", None)
              or ("zh" if "zh" in art.parsed
                  else "en" if "en" in art.parsed
                  else (sorted(art.parsed)[0] if art.parsed else "zh")))
        if ml != "zh":
            continue                        # 条件只由 zh 母版题录驱动
        zh_fm = art.fm("zh") if hasattr(art, "fm") else (art.parsed.get("zh") or (None,))[0]
        if not isinstance(zh_fm, dict):
            continue
        zh_refs = zh_fm.get("references") or []
        if not zh_refs:
            continue
        table = _lexicon.shaped(view)["china_dest"]
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            refs = art.fm(lg).get("references") or []
            for idx, zr in enumerate(zh_refs):
                zt = str((zr or {}).get("title") or "")
                if not zt or not _ZH_ANCHOR.search(zt):
                    continue
                tt = str(((refs[idx] or {}) if idx < len(refs)
                          else {}).get("title") or "")
                if _lexicon.country_hits_table(table, lg, tt):
                    continue
                short = zt if len(zt) <= 28 else zt[:28] + "…"
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "题录第 %d 条母版含目的地锚（「%s」），译语题录未见本语"
                     "「中国」词形——参考资料失去目的地信息，须补译或裁定省略"
                     % (idx + 1, short))
                break
