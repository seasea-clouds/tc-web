# -*- coding: utf-8 -*-
"""自检：R31 —— 禁止主句 + 特殊情况的例外条款不得丢掉禁止层

注入臂（regulation）：zh 第六条「禁止…特殊情况，需要进口或者出口的，应经批准」，
de 只译例外审批（关系从句里虽有 verboten ist，但不是主句形态）→ 必报红；
还原后归零。另直测：合规主句形（ist untersagt）不报、块数不齐跳过、
非本缺陷句式（无「特殊情况」）跳过。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _p in _HERE.parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402

_DRAFT = _HERE.parent.parent / "plugin" / "language-reg-prohibition-main-clause.py"
_ROOT = None
for _p in _HERE.parents:
    if (_p / "submission-kit" / "plugins" / "language-reg-prohibition-main-clause.py").exists():
        _ROOT = _p
        break
_PLUG = _DRAFT if _DRAFT.exists() else (
    _ROOT / "submission-kit" / "plugins" / "language-reg-prohibition-main-clause.py")
_sp = importlib.util.spec_from_file_location("r31_behavior", str(_PLUG))
M = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(M)

ZH = ("第六条 禁止进口或者出口公约禁止以商业贸易为目的进出口的濒危野生动植物"
      "及其产品，因科学研究、驯养繁殖等特殊情况，需要进口或者出口的，"
      "应当经国务院野生动植物主管部门批准。")
DE_BAD = ("Artikel 6 Die Ein- oder Ausfuhr gefährdeter Arten, deren Ein- oder "
          "Ausfuhr zu kommerziellen Zwecken durch das Übereinkommen verboten "
          "ist, bedarf bei Vorliegen besonderer Umstände wie wissenschaftlicher "
          "Forschung der Genehmigung durch die zuständige Behörde.")
DE_GOOD = DE_BAD.replace("verboten ist, bedarf bei Vorliegen",
                         "verboten ist, ist untersagt; bei Vorliegen")


def mutate(work):
    for lang, para in (("zh", ZH), ("de", DE_BAD)):
        p = H.lang_file(work, lang, kind="regulation")
        H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n" + para)


def _direct():
    ok = True
    forms = {"de": ["ist untersagt"]}

    bad = M.evaluate([ZH], [DE_BAD], forms, "de", "x")
    good = M.evaluate([ZH], [DE_GOOD], forms, "de", "x")
    misaligned = M.evaluate([ZH, "另一条。"], [DE_BAD], forms, "de", "x")
    other = M.evaluate(["第六条 进口濒危野生动植物应当经批准。"],
                       [DE_BAD], forms, "de", "x")
    unknown = M.evaluate([ZH], [DE_BAD], forms, "fr", "x")
    for label, got, want in (("漏禁止主句", len(bad), 1),
                             ("合规主句放行", len(good), 0),
                             ("块数不齐跳过", len(misaligned), 0),
                             ("非本句式跳过", len(other), 0),
                             ("未登记语向跳过", len(unknown), 0)):
        passed = got == want
        print("  %-4s %s：got=%d want=%d" % ("OK" if passed else "FAIL",
                                            label, got, want))
        ok &= passed
    return ok


if __name__ == "__main__":
    if not _direct():
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("R31", mutate, "de 只译例外审批、漏禁止主句", "regulation"),
    ]))
