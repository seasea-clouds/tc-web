# -*- coding: utf-8 -*-
"""自检臂：P175 题录目的地锚点（zh 题录含输华/对华 → 译语须含本语中国词形）。

断言面：
①正向：zh 题录「输华」+ fr 题录无 Chine → 1 条；
②负向：fr 题录含 Chine → 0 条；
③负向：zh 题录含「中国」但非目的地锚（法规名内嵌）→ 0 条；
④射程：母版非 zh → 0 条；
⑤正向：ja 题录漏 中国 词形 → 1 条；
⑥正向：译语题录缺同序号条目（tt 空）→ 1 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "frontmatter-ref-china-dest-anchor.py",
         _HERE.parent / "plugin" / "frontmatter-ref-china-dest-anchor.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P175 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
sys.path.insert(0, str(_HERE.parent))     # 包根：插件 from plugins import _lexicon
_spec = importlib.util.spec_from_file_location("P175_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

# 注入 china-dest 词表（fr/ja 两语最小表；真表在策略库）
_ROWS = [{"key": "fr", "value": "Chine"},
         {"key": "ja", "value": "中国"},
         {"key": "si", "value": "චීන"}]
M._lexicon.shaped = lambda view: {"china_dest": M._lexicon.compile_country(_ROWS)}


class _Art(object):
    slug = "stub"

    def __init__(self, fms):
        self.parsed = {lg: (fm, "") for lg, fm in fms.items()}

    def fm(self, lg):
        return self.parsed[lg][0]


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _fms(zh_refs, others, master="zh"):
    fms = {"zh": {"references": zh_refs}}
    for lg, refs in others.items():
        fms[lg] = {"references": refs}
    return fms


def _hits(fms, master="zh"):
    art = _Art(fms)

    class _Ctx(object):
        master_lang = master

    class _Pkg(object):
        ctx = _Ctx()

    art.pkg = _Pkg()
    out = []
    M.run(_View(art), lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P175"]


ZH = [{"title": "进口水产品输华检疫要求（海关总署公告 2026 年第 12 号）"}]


def main():
    fails, total = 0, 0

    def chk(desc, got, want, contains=None):
        nonlocal fails, total
        total += 1
        n = len(got)
        bad = (n != want) or (contains and not any(
            contains in f[3] for f in got))
        if bad:
            fails += 1
            print("  FAIL %s：期望 %d 条%s，实得 %d 条 %s"
                  % (desc, want, ("含「%s」" % contains) if contains else "",
                     n, got))

    chk("① 正向 fr 漏 Chine",
        _hits(_fms(ZH, {"fr": [{"title": "Exigences quarantaine pour les produits"}]})), 1,
        contains="第 1 条")
    chk("② 负向 fr 已含 Chine",
        _hits(_fms(ZH, {"fr": [{"title": "Exigences d'importation en Chine"}]})), 0)
    chk("③ 负向 zh 题录无目的地锚（法规名内嵌「中国」）",
        _hits(_fms([{"title": "中华人民共和国海关注册管理规定"}],
                   {"fr": [{"title": "Règlement d'enregistrement"}]})), 0)
    chk("④ 射程 母版非 zh",
        _hits(_fms(ZH, {"fr": [{"title": "pas de Chine"}]}, master="en")), 0)
    chk("⑤ 正向 ja 漏 中国",
        _hits(_fms(ZH, {"ja": [{"title": "輸入水産物の検疫要件"}]})), 1)
    chk("⑥ 正向 译语题录缺同序号条目",
        _hits(_fms(ZH, {"si": []})), 1)

    if fails:
        print("FAIL P175 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P175 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
