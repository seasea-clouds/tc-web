# -*- coding: utf-8 -*-
"""自检：R30 —— 受理 / 许可不得混同（v2：否定受理扩展）"""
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
    print("  %-4s 受理误作许可（注入必报红）：%s" % ("OK" if want else "FAIL", bad))
    ok &= want

    neg = _run(["申请事项依法不需要取得许可的，应当作出不予受理的决定。"],
               ["Ist keine Zulassung erforderlich, wird die Nichtannahme beschieden."])
    print("  %-4s 不予受理放行：%s" % ("OK" if not neg else "FAIL", neg))
    ok &= not neg

    # v2 新增：REG327 第21/29条否定受理误报
    neg2 = _run(["发证机构不再受理延证手续，该进口许可证视为放弃。"],
                ["Die Erteilungsstelle nimmt keine Verlängerungsverfahren mehr an; "
                 "die Genehmigung gilt als aufgegeben."])
    print("  %-4s 不再受理放行：%s" % ("OK" if not neg2 else "FAIL", neg2))
    ok &= not neg2

    neg3 = _run(["商务部可以在三年内不受理违法行为人提出的进口许可证申请。"],
                ["Das Handelsministerium kann Anträge auf Einfuhrgenehmigung "
                 "drei Jahre lang nicht annehmen."])
    print("  %-4s 不受理放行：%s" % ("OK" if not neg3 else "FAIL", neg3))
    ok &= not neg3

    neg4 = _run(["未在有效期内提出申请的，未予受理。"],
                ["Wurde kein Antrag gestellt, wurde er nicht angenommen."])
    print("  %-4s 未予受理放行：%s" % ("OK" if not neg4 else "FAIL", neg4))
    ok &= not neg4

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


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
