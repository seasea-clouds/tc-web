# -*- coding: utf-8 -*-
"""自检臂：P177 frontmatter 键集与母版逐语比对。

断言面：
①负控：键集一致 → 0 条；
②正控：译语缺键（少 references）→ 1 条，文案含「缺键」；
③正控：译语多键（多 images: []，REG427 实测形态）→ 1 条，文案含「多键」；
④负控：母版非 zh（en 基准）→ 以 en 为基准判定；
⑤聚合：同语多键+缺键合并为一条；两语各一条；
⑥负控：母版无键（异常）→ 0 条（不误开）。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "frontmatter-key-set-parity.py",
         _HERE.parent / "plugin" / "frontmatter-key-set-parity.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P177 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
sys.path.insert(0, str(_HERE.parent))     # 包根
_spec = importlib.util.spec_from_file_location("P177_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"

    def __init__(self, fms, master="zh"):
        self.parsed = dict((lg, (fm, "")) for lg, fm in fms.items())
        self._master = master

        class _Ctx(object):
            master_lang = master

        class _Pkg(object):
            ctx = _Ctx()

        self.pkg = _Pkg()

    def fm(self, lg):
        return self.parsed[lg][0]


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(fms, master="zh"):
    out = []
    M.run(_View(_Art(fms, master)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P177"]


BASE = {"title": "t", "slug": "s", "excerpt": "e", "category": "c",
        "date": "d", "references": []}


def _fms(**overrides):
    fms = {"zh": dict(BASE)}
    for lg, delta in overrides.items():
        fm = dict(BASE)
        for k, v in delta.items():
            if v is None:
                fm.pop(k, None)
            else:
                fm[k] = v
        fms[lg] = fm
    return fms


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
        else:
            print("  ok   %s" % desc)

    chk("① 负控 键集一致", _hits(_fms(fr={}, ja={})), 0)
    chk("② 正控 缺键 references",
        _hits(_fms(fr={"references": None})), 1, contains="缺键")
    chk("③ 正控 多键 images（REG427 形态）",
        _hits(_fms(fr={"images": []})), 1, contains="多键: images")
    # ④ 母版 en 基准：zh 多写 images 相对 en 基准也应报（基准随母版走）
    _f4 = {"en": dict(BASE),
           "zh": dict(BASE, images=[]),
           "fr": dict(BASE)}
    chk("④ 母版 en 基准",
        _hits(_f4, master="en"), 1, contains="多键: images")
    chk("⑤ 两语各一条、合并缺多键",
        _hits(_fms(fr={"references": None, "images": []},
                   ja={"images": []})), 2)
    chk("⑥ 负控 母版无键",
        _hits({"zh": {}, "fr": dict(BASE)}), 0)

    if fails:
        print("FAIL P177 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P177 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
