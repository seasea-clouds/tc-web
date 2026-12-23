# -*- coding: utf-8 -*-
"""R43 自检臂：注入反向形必报红，还原/正形/并列形/缺表必须绿。"""
import importlib.util
import sys
from pathlib import Path

here = Path(__file__).resolve()
KIT = None
for p in here.parents:
    if p.name == "submission-kit":
        KIT = p
        break
    if (p / "submission-kit").is_dir():
        KIT = p / "submission-kit"
        break
if KIT is None:
    raise SystemExit("找不到 submission-kit")
sys.path.insert(0, str(KIT))

_NAME = "text-reg-export-import-direction.py"
PLUGIN = KIT / "plugins" / _NAME
if not PLUGIN.exists():
    PLUGIN = Path(__file__).resolve().parents[1] / "plugin" / _NAME
_spec = importlib.util.spec_from_file_location("r43", PLUGIN)
PLUGIN_MOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PLUGIN_MOD)

evaluate = PLUGIN_MOD.evaluate

MASTER = ["前段", "出口玩具首次报检须提供检测报告和质量安全符合性声明。", "末段"]
IMP = ["import", "importação", "импорт", "importati", "ingevoerd"]
EXP = ["export", "exportação", "экспорт", "esportati", "uitgevoerd"]


def test():
    for w in IMP:
        t = ["前段", "Na primeira declaração de " + w + ".", "末段"]
        f = evaluate(MASTER, t, IMP, EXP)
        assert len(f) == 1 and f[0][0] == 1, ("inject", w, f)
    for w in EXP:
        t = ["前段", "Na primeira declaração de " + w + ".", "末段"]
        assert evaluate(MASTER, t, IMP, EXP) == [], ("restore", w)
    t = ["前段", "import e export de brinquedos.", "末段"]
    assert evaluate(MASTER, t, IMP, EXP) == [], "both"
    assert evaluate(MASTER, ["前段", "import"], IMP, EXP) == [], "len mismatch"
    assert evaluate(["甲", "乙"], ["甲", "import"], IMP, EXP) == [], "no anchor"
    assert evaluate(MASTER, ["前段", "import", "末段"], [], EXP) == [], "no table"
    print("R43 selftest OK")


def main():
    test()


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
