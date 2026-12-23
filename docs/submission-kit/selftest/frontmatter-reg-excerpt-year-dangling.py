# -*- coding: utf-8 -*-
"""自检臂：P168 摘要日期悬空（母版含月日 → 译语年份须有日号）。

断言面：
①正控：译语只写「from 2027」（REG429 实测形态）→ 3 语各 1 条；
②负控：译语写「1 March 2027」→ 0 条；
③负控：年在前语序「2027年3月1日から」（ja/ko/hy/ka/hu）→ 0 条；
④正控：年在前但漏日号「2027年3月から」→ 1 条；
⑤负控：母版无月日（只写年份）→ 0 条（触发条件不激活）；
⑥正控：译语无年份也无日期（REG119 形态：日期整段丢失）→ 1 条；
⑦负控：ISO「2027-03-01」→ 0 条；
⑧正控：相邻四位年份不构成日号（2027-2029 → 1 条）。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "frontmatter-reg-excerpt-year-dangling.py",
         _HERE.parent / "plugin" / "frontmatter-reg-excerpt-year-dangling.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P168 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
sys.path.insert(0, str(_HERE.parent))     # 包根
_spec = importlib.util.spec_from_file_location("P168_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"
    is_reg = True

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


ZH_EX = ("国家认监委 2025 年第 27 号公告，自 2027 年 3 月 1 日起试点；"
         "充电宝與锂电池产品须带追溯二维码。")


def _hits(fms, master="zh"):
    out = []
    M.run(_View(_Art(fms, master)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P168"]


def _fms(**excerpts):
    fms = {"zh": {"title": "t", "excerpt": ZH_EX}}
    for lg, ex in excerpts.items():
        fms[lg] = {"title": "t", "excerpt": ex}
    return fms


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if len(got) != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条 %s"
                  % (desc, want, len(got), got))
        else:
            print("  ok   %s" % desc)

    chk("① 正控 from 2027（REG429 形态）",
        _hits(_fms(de="Vom 2027 an gelten neue Anforderungen.",
                   en="Pilot applies from 2027.",
                   th="มีผลตั้งแต่มีนาคม 2027")), 3)
    chk("② 负控 1 March 2027",
        _hits(_fms(en="Applies from 1 March 2027 to power banks.")), 0)
    chk("③ 负控 年在前 ja「2027年3月1日から」",
        _hits(_fms(ja="2027年3月1日から試験運用を開始する。")), 0)
    chk("④ 正控 年在前漏日号「2027年3月から」",
        _hits(_fms(ja="2027年3月から試験運用を開始する。")), 1)
    chk("⑤ 负控 母版无月日",
        _hits({"zh": {"title": "t", "excerpt": "2027 年起试点。"},
               "de": {"title": "t", "excerpt": "Ab 2027 gilt die Pilotphase."}}), 0)
    chk("⑥ 正控 译语无年份无日期（REG119 形态）",
        _hits(_fms(de="Die Pilotphase beginnt im Frühjahr.")), 1)
    chk("⑦ 负控 ISO 2027-03-01",
        _hits(_fms(en="Effective 2027-03-01 for power banks.")), 0)
    chk("⑧ 负控 相邻四位年份不误当日号",
        _hits(_fms(en="The scheme runs 2027-2029 under the pilot.")), 1)

    if fails:
        print("FAIL P168 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P168 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
