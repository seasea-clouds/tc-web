# -*- coding: utf-8 -*-
"""自检：P136 —— 否定词 ne 与比较级拆分"""
import importlib.util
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

NAME = "text-split-negation-comparative.py"


def mutate(work):
    # cs 用 `ne kratší než`：应为 `nesmí být kratší než`
    p = H.lang_file(work, "cs", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nInterval mezi opatřeními musí být ne kratší než 2 roky.\n")


def _load():
    for cand in (_HERE.parents[1] / "plugins" / NAME,
                 _HERE.parents[2] / "plugins" / NAME,
                 _HERE.parents[1] / "rules" / NAME):
        if cand.exists():
            spec = importlib.util.spec_from_file_location("p136draft", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


def pattern_units():
    """词表：命中拆分形；不得命中缩合正形与无关否定。"""
    mod = _load()
    if mod is None:
        return
    assert mod._RX["cs"].search("musí být ne kratší než"), "cs 未命中"
    assert mod._RX["hr"].search("trajanje ne dulje je od 200 dana"), "hr 未命中"
    assert mod._RX["sr"].search("не дуже од 2 године"), "sr 西里尔未命中"
    for ok in ("nesmí být kratší než", "nije dulje od", "ne smije se koristiti",
               "не сме се користити"):
        for lg in ("cs", "hr", "sr"):
            assert not mod._RX[lg].search(ok), (lg, ok)


if __name__ == "__main__":
    pattern_units()
    sys.exit(H.main([("P136", mutate, "cs ne kratší než", "regulation")]))
