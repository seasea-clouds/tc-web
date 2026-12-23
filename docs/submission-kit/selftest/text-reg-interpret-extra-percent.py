# -*- coding: utf-8 -*-
"""自检：R44 —— 解读段不得多出母版没有的百分比"""
import importlib.util
import sys
from pathlib import Path

here = Path(__file__).resolve()
# 草稿优先：tmp/rule-draft/r44-cn-numeral/plugin/
_DRAFT = here.parents[1] / "plugin" / "text-reg-interpret-extra-percent.py"
KIT = None
for p in here.parents:
    if p.name == "submission-kit":
        KIT = p
        break
    if (p / "submission-kit").is_dir():
        KIT = p / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (
    KIT / "plugins" / "text-reg-interpret-extra-percent.py" if KIT else _DRAFT)
if KIT is not None:
    sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location("r44", PLUGIN)
R44 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R44)


def _direct():
    ok = True
    mb = ["许可证实行一证一关、一批一证，有效期一年。",
          "骗领或伪造将被收缴并禁止一至三年内从事相关进口经营。"]

    bad = R44.evaluate(mb, ["A license covers one customs office; bulk goods "
                            "may exceed by up to 5%.", "Fraud is punished."])
    want = len(bad) == 1
    print("  %-4s 解读段多出 5%%（注入必报红）：%s" % ("OK" if want else "FAIL", bad))
    ok &= want

    good = R44.evaluate(mb, ["A license covers one customs office and one shipment.",
                             "Fraud is punished."])
    print("  %-4s 正形：%s" % ("OK" if not good else "FAIL", good))
    ok &= not good

    master_pct = ["溢装数量不得超过许可证所列数量的5%。", "骗领将被收缴。"]
    allowed = R44.evaluate(master_pct, ["bulk goods may exceed by up to 5%.", "Fraud is punished."])
    print("  %-4s 母版自带百分比放行：%s" % ("OK" if not allowed else "FAIL", allowed))
    ok &= not allowed

    misalign = R44.evaluate(mb, ["Only one block."])
    print("  %-4s 块数不一致跳过：%s" % ("OK" if not misalign else "FAIL", misalign))
    ok &= not misalign

    word_pct = R44.evaluate(mb, ["License may exceed by up to five percent.",
                                 "Fraud is punished."])
    want2 = len(word_pct) == 1
    print("  %-4s 文字百分比亦报：%s" % ("OK" if want2 else "FAIL", word_pct))
    ok &= want2

    # v2 汉字数词归一：母版「万分之五」= 译语 0.05%，不得误报
    master_cn = ["关税税率为万分之五，按成交价格计征。", "申报不实将被处罚。"]
    allowed_cn = R44.evaluate(master_cn, ["The tariff rate is 0.05% of the "
                                          "transaction value.", "False declaration is punished."])
    want3 = not allowed_cn
    print("  %-4s 母版万分之五→译语 0.05%% 放行：%s" % ("OK" if want3 else "FAIL", allowed_cn))
    ok &= want3

    # 百分之N 同类
    master_bai = ["退税比例为百分之二，另按百分之三十计征。", "违规将被处罚。"]
    allowed_bai = R44.evaluate(master_bai, ["The rebate is 2% and the levy is 30%.",
                                            "Violations are punished."])
    want4 = not allowed_bai
    print("  %-4s 母版百分之二/三十放行：%s" % ("OK" if want4 else "FAIL", allowed_bai))
    ok &= want4

    # 真增写射程不变：母版无任何百分比信号，译语 0.05% 仍报
    still = R44.evaluate(mb, ["The tariff rate is 0.05% of the value.",
                              "Fraud is punished."])
    want5 = len(still) == 1
    print("  %-4s 真增写 0.05%% 仍报：%s" % ("OK" if want5 else "FAIL", still))
    ok &= want5

    return ok


def main():
    ok = _direct()
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(main())
    import _harness as H                                 # noqa: E402
    H.script_main(main, sys.argv[1:])
