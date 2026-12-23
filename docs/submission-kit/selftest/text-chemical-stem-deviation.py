# -*- coding: utf-8 -*-
"""自检：P151 —— 化学名骨架字符级偏差（nl fenftaleïne ↔ fenolftaleïne）"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    for _c in (_up / "_harness.py", _up / "submission-kit" / "selftest" / "_harness.py"):
        if _c.exists():
            sys.path.insert(0, str(_c.parent))
            break
    else:
        continue
    break
import _harness as H                                     # noqa: E402

NAME = "text-chemical-stem-deviation.py"


def mutate(work):
    # nl 追加一段：fenftaleïne（漏 o）与误写的 oxidfenisatin
    nl = H.lang_file(work, "nl", kind="regulation")
    H.write_body(nl, H.body_of(nl).rstrip("\n")
                 + "\n\nArtikel 99\u3000Fenftaleïne en oxidfenisatin zijn "
                   "geanalyseerd met de voorgeschreven methode.\n")


if __name__ == "__main__":
    sys.exit(H.main([("P151", mutate, "nl fenftaleïne / oxidfenisatin", "regulation")]))
