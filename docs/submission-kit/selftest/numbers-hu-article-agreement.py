# -*- coding: utf-8 -*-
"""自检：P135 —— hu 定冠词与条文序号读音一致"""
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

NAME = "numbers-hu-article-agreement.py"


def mutate(work):
    # hu 用「Az 3. cikk」：3 = három，辅音开头，冠词应为 A
    p = H.lang_file(work, "hu", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nAz 3. cikk szerint a kérelemhez mellékelni kell a dokumentumot.\n")


def _load():
    for cand in (_HERE.parents[1] / "plugins" / NAME,
                 _HERE.parents[2] / "plugins" / NAME,
                 _HERE.parents[1] / "rules" / NAME):
        if cand.exists():
            spec = importlib.util.spec_from_file_location("p135draft", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    return None


def table_units():
    """数词首音节判定：1/5/ezer 元音；2/3/4/6–9/tíz/tizen/huszon/harminc 辅音。"""
    mod = _load()
    if mod is None:
        return
    f = mod._vowel_initial
    assert f(1) is True and f(5) is True
    for n in (2, 3, 4, 6, 7, 8, 9, 10, 11, 19, 20, 21, 30, 34, 100, 200):
        assert f(n) is False, n
    assert f(1000) is True          # ezer
    assert f(2000) is False         # kétezer
    assert f(5000) is True          # ötezer


if __name__ == "__main__":
    table_units()
    sys.exit(H.main([("P135", mutate, "hu 冠词 Az 3. cikk", "regulation")]))
