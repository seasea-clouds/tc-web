# -*- coding: utf-8 -*-
"""自检：P153 —— 金额算式括注（N × 10000）"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

_p = KIT / "plugins" / "numbers-currency-multiplier-annotation.py"
_spec = importlib.util.spec_from_file_location("p153", str(_p))
P153 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P153)

ZH = "走私货物的，并处100万元以下罚款。"


def _check(label, got, want):
    ok = got == want
    print("  %-4s %-28s got=%s want=%s"
          % ("OK" if ok else "FAIL", label, got, want))
    return ok


def main():
    ok = True

    ok &= _check("en ×10000 括注报红",
                 P153.evaluate(ZH, "a fine of 1000000 yuan (100 × 10000 yuan)."),
                 ["(100 × 10000 yuan)"])
    ok &= _check("de mal 10.000 括注报红",
                 P153.evaluate(ZH, "eine Geldstrafe von 1000000 Yuan (100 mal 10.000 Yuan)."),
                 ["(100 mal 10.000 Yuan)"])
    ok &= _check("fr x 10000 括注报红",
                 P153.evaluate(ZH, "une amende de 1000000 yuan (100 x 10000 yuan)."),
                 ["(100 x 10000 yuan)"])

    ok &= _check("完整金额无括注放行",
                 P153.evaluate(ZH, "a fine of 1000000 yuan."), [])
    ok &= _check("括注无 10000 不判",
                 P153.evaluate(ZH, "a fine of 1000000 yuan (100 × 1000 yuan)."), [])
    ok &= _check("括注无乘号不判",
                 P153.evaluate(ZH, "a fine of 1000000 yuan (10000 yuan)."), [])
    ok &= _check("算式不在括号内不判",
                 P153.evaluate(ZH, "a fine of 100 × 10000 yuan."), [])
    ok &= _check("母版无万锚不判",
                 P153.evaluate("并处1000元以下罚款。",
                               "a fine of 1000 yuan (100 × 10000 yuan)."), [])

    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if ok else "FAIL"))
    return 0 if ok else 1


import _harness as H                                     # noqa: E402

if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
