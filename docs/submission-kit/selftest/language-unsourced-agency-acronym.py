# -*- coding: utf-8 -*-
"""自检：R64 —— 母版无该机构时，译文不得出现 IAEA 族缩写。

REG396 回流：cs/hy/be/sk/sl/sq 把「核进口保障监督」扩写成 IAEA safeguards。
本臂对判据函数做行为断言：母版无锚必红、母版有锚放行、正常保监督文案不红。
"""
import importlib.util
import sys
from pathlib import Path

_here = Path(__file__).resolve()
__ROOT = None
for _p in _here.parents:
    if (_p / "submission-kit" / "plugins").exists():
        __ROOT = _p
        break
if __ROOT is None:
    raise SystemExit("找不到 submission-kit 根目录")
KIT = __ROOT
_DRAFT = _here.parent.parent / "plugin" / "language-unsourced-agency-acronym.py"
PLUGIN = _DRAFT if _DRAFT.exists() else (
    KIT / "submission-kit" / "plugins" / "language-unsourced-agency-acronym.py")
sys.path.insert(0, str(KIT / "submission-kit"))


def _load():
    sp = importlib.util.spec_from_file_location("r64_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def main():
    m = _load()
    zh = "国务院核工业主管部门负责核进口保障监督事务的审查与办理"

    checks = [
        (1, zh, "činnost v oblasti záruk MAAE souvisejících s dovozem",
         "REG396 cs MAAE 无源补机构，必报"),
        (1, zh, "Հանձնաժողովը վարում է ՄԱԳԱՏԷ-ի երաշխիքների հարցերը",
         "REG396 hy ՄԱԳԱՏԷ 必报"),
        (1, zh, "кіраванне пытаннямі гарантый МАГАТЭ",
         "REG396 be МАГАТЭ 必报"),
        (1, zh, "upravljanje zadev nadzora MAAE",
         "REG396 sl MAAE 必报"),
        (1, zh, "safeguards under IAEA auspices",
         "英文 IAEA 无源补机构，必报"),
        (0, "国际原子能机构负责核进口保障监督",
         "safeguards under IAEA auspices",
         "母版同块确有该机构，放行"),
        (1, zh, "МАГАТЕ осигурява гаранции за ядрен внос",
         "REG391 bg 独立词 МАГАТЕ 仍必报（词界不放松真报错）"),
        (0, zh, "Спомагателни вещества и опаковъчни материали за лекарства",
         "REG391 bg спомагателни 内含 магате 子串，不得误报"),
        (0, zh, "garancitë për importin bërthamor",
         "REG396 sq 修后正确形，不报"),
        (0, zh, "záruk souvisejících s dovozem",
         "REG396 cs 修后正确形，不报"),
        (0, zh, "erëz dövlət orqanı nüvə idxalına dair təminat məsələlərini idarə edir",
         "REG396 az 正确形（无缩写），不报"),
        (0, zh, "保障监督", "zh 母版自身不参与判定"),
    ]
    fails = 0
    for exp, zhb, body, desc in checks:
        got = len(m.unsourced_hits(zhb, body))
        ok = got == exp
        if not ok:
            fails += 1
        print("  %-4s exp=%d got=%d %s" % ("OK" if ok else "FAIL", exp, got, desc))
    print("language-unsourced-agency-acronym.py：%d 用例，FAIL %d" % (len(checks), fails))
    return 1 if fails else 0


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
