# -*- coding: utf-8 -*-
"""自检：R50 —— 证书样本「备案」块不得混入注册/归档词根

纯函数直测：正例（备案-only 块混入注册词根 error / 归档词根 warning）必须报红；
反例（双制度并列块、母版含「登记」的并列块、解读段、仅注册块、干净备案块、
块数不一致）必须不红。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location(
    "r50", KIT / "plugins" / "language-filing-block-root.py")
R50 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R50)

# 块0 解读段（双制度并列）；块1 备案-only；块2 仅注册；块3 备案+实名登记并列
MBLOCKS = [
    "解读段：进出口商备案与生产企业注册是两项制度。",
    "在贸易开始前，出口国官方应向中方提供植物检疫证书样本，以便确认和备案。",
    "境外生产企业应当向海关总署注册。",
    "平台提供者应当对入网食品销售者进行实名登记，并核验其仅销售预包装食品备案。",
]
REG_EN = (("registr", {"mode": "regex"}),)
ARCH = (("archiv|arkiv", {"mode": "regex"}),)


def _run(lg, tblocks, reg_rows=REG_EN, arch_rows=ARCH, off=1):
    return R50.evaluate(lg, tblocks, MBLOCKS, reg_rows, arch_rows, off)


def _direct():
    ok = True

    # 正例 1：备案块混入注册词根 → error
    pos_reg = _run("en",
                   ["registration and filing.",
                    "registration of the certificate sample.",
                    "registered producer.",
                    "registered sellers and filing."])
    want = [f for f in pos_reg if f[0] == "error" and f[1] == 1]
    print("  %-4s 正例 备案块混入注册词根 error：%s"
          % ("OK" if len(want) == 1 else "FAIL", pos_reg))
    ok &= len(want) == 1

    # 正例 2：备案块出现归档词根 → warning
    pos_arch = _run("de",
                    ["Anmeldung und Registrierung.",
                     "Zur Archivierung des Musters übermittelt.",
                     "Registrierung des Herstellers.",
                     "Registrierung der Verkäufer und Anmeldung."],
                    reg_rows=())
    want = [f for f in pos_arch if f[0] == "warning" and f[1] == 1]
    print("  %-4s 正例 备案块归档词根 warning：%s"
          % ("OK" if len(want) == 1 else "FAIL", pos_arch))
    ok &= len(want) == 1

    # 反例 1：双制度并列块（母版含「注册」）→ 不判
    neg_dual = _run("en",
                    ["registration and filing together.",
                     "certificate sample for confirmation and filing.",
                     "registered producer.",
                     "registered sellers and filing."])
    print("  %-4s 反例 并列双制度块不报：%s"
          % ("OK" if not neg_dual else "FAIL", neg_dual))
    ok &= not neg_dual

    # 反例 2：解读段（official_from 之前）→ 不判
    neg_interp = _run("en",
                      ["registration of importers and exporters.",
                       "certificate sample filing.",
                       "registered producer.",
                       "registered sellers and filing."], off=1)
    interp = [f for f in neg_interp if f[1] == 0]
    print("  %-4s 反例 解读段不报：%s" % ("OK" if not interp else "FAIL", neg_interp))
    ok &= not interp

    # 反例 3：仅注册块（母版无「备案」）→ 不判
    neg_regonly = [f for f in neg_dual if f[1] == 2]
    print("  %-4s 反例 仅注册块不报：%s" % ("OK" if not neg_regonly else "FAIL", neg_regonly))
    ok &= not neg_regonly

    # 反例 4：备案块译文干净 → 不报
    neg_clean = _run("en",
                     ["registration and filing.",
                      "sample provided for confirmation and filing.",
                      "registered producer.",
                      "registered sellers and filing."])
    print("  %-4s 反例 干净备案块不报：%s" % ("OK" if not neg_clean else "FAIL", neg_clean))
    ok &= not neg_clean

    # 反例 5：块数不一致 → 跳过对齐
    neg_mis = _run("en", ["only one block"])
    print("  %-4s 反例 块数不一致跳过：%s" % ("OK" if not neg_mis else "FAIL", neg_mis))
    ok &= not neg_mis

    # 反例 6（REG322 回流）：母版同块并列「实名登记」+「备案」，注册词根属登记义
    neg_register = _run("ja",
                        ["登録と届出の説明。",
                         "証明書の写しを確認と届出のため提出する。",
                         "登録された生産者。",
                         "販売者を実名で登録し、届出を確認する。"],
                        reg_rows=(("登録", {"mode": "substring"}),))
    hit3 = [f for f in neg_register if f[1] == 3]
    print("  %-4s 反例 母版含「登记」的并列块不报：%s"
          % ("OK" if not hit3 else "FAIL", neg_register))
    ok &= not hit3

    return ok


def main():
    good = _direct()
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if good else "FAIL"))
    return 0 if good else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
