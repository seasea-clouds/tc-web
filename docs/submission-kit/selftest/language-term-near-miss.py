# -*- coding: utf-8 -*-
"""自检臂：P107 同篇近形异写；否定词缀 / 格尾合法配对不进候选（REG371 收口）。"""
import importlib.util
import sys
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _find_kit() -> Path:
    p = _HERE
    for _ in range(6):
        if (p / "submission-kit").is_dir():
            return p / "submission-kit"
        p = p.parent
    raise RuntimeError("未定位 submission-kit")


_KIT = _find_kit()
if str(_KIT) not in sys.path:
    sys.path.insert(0, str(_KIT))
sys.path.insert(0, str(_KIT / "selftest"))
import _harness as H                                     # noqa: E402

_PLUG = _HERE.parent / "plugin" / "language-term-near-miss.py"
if not _PLUG.exists():
    _PLUG = _HERE.parent / "plugins" / "language-term-near-miss.py"
_spec = importlib.util.spec_from_file_location("p107_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def _direct() -> bool:
    ok = True

    def pairs(counter):
        return {(a, b) for a, b, _, _ in M.near_pairs(counter)}

    # 1. 仅差否定词缀：合法对立，不进候选
    if pairs(Counter({"edildiyi": 5, "edilmədiyi": 1})):
        print("  FAIL 否定词缀对被报成近形候选")
        ok = False
    if pairs(Counter({"edilmesi": 2, "edilmemesi": 1})):
        print("  FAIL tr 否定词缀对被报成近形候选")
        ok = False

    # 2. 仅差属格/格尾：合法屈折，不进候选
    if pairs(Counter({"esetében": 4, "esetekben": 1})):
        print("  FAIL hu 格尾对被报成近形候选")
        ok = False
    if pairs(Counter({"beyannamenin": 9, "beyannamesinin": 3})):
        print("  FAIL tr 领属-属格对被报成近形候选")
        ok = False

    # 3. 词干不同的真错候选仍须保留
    if not pairs(Counter({"peruutettava": 4, "perusteltava": 1})):
        print("  FAIL 词干不同对被误排除")
        ok = False
    if not pairs(Counter({"tiedonanto": 3, "tiedanto": 3})):
        print("  FAIL 既有错拼对被误排除")
        ok = False

    # D-14 回流：IMG 块 URL slug 里的 certificate 是路径、非正文用词，
    # 剥离 `](…)` 目标后不再计数；链接文字 `[alt]` 与本语正文词保留。
    _strip = M._strip_link_targets(
        "![本语 alt 描述](/images/insights/x/hide-origin-certificate-issuing-authority.webp)")
    if "certificate" in M._TOKEN_RE.findall(_strip):
        print("  FAIL IMG URL slug certificate 未被剥离")
        ok = False
    _strip2 = M._strip_link_targets("见 [本语链接文字](/x/packages/) 与 certifikate 正文")
    _t2 = M._TOKEN_RE.findall(_strip2)
    if "certifikate" not in _t2:
        print("  FAIL 本语正文词 certifikate 被误剥")
        ok = False
    print("  %-4s P107 否定/格尾排除直测" % ("OK" if ok else "FAIL"))
    return ok


def mutate(work):
    p = H.lang_file(work, "fi", "regulation")
    body = H.body_of(p).rstrip("\n")
    # 正形重复、错形 3 处：模拟「改稿只改一处」
    H.write_body(p, body + "\n\nTiedonanto annetaan. Tiedonanto koskee. "
                           "Tiedonanto tulee. Tiedanto koskee. "
                           "Tiedanto tulee. Tiedanto annetaan.\n")


if __name__ == "__main__":
    d = _direct()
    r = H.main([
        ("P107", mutate, "fi tiedonanto/tiedanto 近形异写", "regulation"),
    ])
    raise SystemExit(0 if (d and r == 0) else 1)
