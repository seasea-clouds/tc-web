# -*- coding: utf-8 -*-
"""自检：R30 —— 受理 / 许可不得混同"""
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
PLUGIN = KIT / "plugins" / "language-reg-acceptance-not-approval.py"
if not PLUGIN.exists():
    PLUGIN = Path(__file__).resolve().parents[1] / "plugin" / "language-reg-acceptance-not-approval.py"
_spec = importlib.util.spec_from_file_location("r30", PLUGIN)
R30 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R30)

ACC = ["annahm", "angenommen"]
APP = ["zulass", "genehmig"]


def _run(mblocks, tblocks):
    return R30.evaluate(mblocks, tblocks, ACC, APP)


def _direct():
    ok = True

    good = _run(["应当受理化妆品生产许可申请。"],
                ["Der Antrag auf Herstellungsgenehmigung wird angenommen."])
    print("  %-4s 合规受理：%s" % ("OK" if not good else "FAIL", good))
    ok &= not good

    bad = _run(["自受理申请之日起30个工作日内作出决定。"],
               ["Innerhalb von 30 Arbeitszahlen ab Zulassung des Antrags wird entschieden."])
    want = len(bad) == 1
    print("  %-4s 受理误作许可：%s" % ("OK" if want else "FAIL", bad))
    ok &= want

    neg = _run(["申请事项依法不需要取得许可的，应当作出不予受理的决定。"],
               ["Ist keine Zulassung erforderlich, wird die Nichtannahme beschieden."])
    print("  %-4s 不予受理放行：%s" % ("OK" if not neg else "FAIL", neg))
    ok &= not neg

    both = _run(["申请资料齐全的，应当受理化妆品生产许可申请。"],
                ["Sind die Unterlagen vollständig, wird der Antrag auf "
                 "Herstellungsgenehmigung angenommen."])
    print("  %-4s 受理+许可同块放行：%s" % ("OK" if not both else "FAIL", both))
    ok &= not both

    mixed = _run(["省局受理或者不予受理化妆品生产许可申请。"],
                 ["Die Provinzbehörde entscheidet über Annahme oder Nichtannahme "
                  "des Antrags auf Herstellungsgenehmigung."])
    print("  %-4s 受理/不予受理并列：%s" % ("OK" if not mixed else "FAIL", mixed))
    ok &= not mixed

    misalign = _run(["应当受理申请。", "另一条。"], ["Nur ein Block."])
    print("  %-4s 块数不一致跳过：%s" % ("OK" if not misalign else "FAIL", misalign))
    ok &= not misalign

    return ok


def main():
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if _direct() else "FAIL"))
    return 0 if _direct() else 1


if __name__ == "__main__":
    sys.exit(main())
