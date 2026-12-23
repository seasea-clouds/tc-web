# -*- coding: utf-8 -*-
"""自检：P134 —— 金额块译文必须带本语人民币币种词

纯函数直测：正例（金额块裸写 → warning）必须报；反例（带币种词、外币、
非金额块、人数计量词「10万人」、original 块、块数不一致、无词表语向）必须不报。
"""
import importlib.util
import sys
from pathlib import Path

_ROOT = next(p for p in Path(__file__).resolve().parents
             if (p / "submission-kit" / "plugins").exists())
KIT = _ROOT / "submission-kit"
_NAME = "numbers-amount-currency-required.py"
DRAFT = _ROOT / "tmp" / "rule-draft" / "plugin" / _NAME
if DRAFT.exists():
    _ASSET = DRAFT
else:
    if not (KIT / "plugins" / _NAME).exists():
        raise SystemExit("找不到判据插件：%s" % (KIT / "plugins" / _NAME))
    _ASSET = KIT / "plugins" / _NAME
sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location("p134", _ASSET)
P134 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P134)

MBLOCKS = [
    "处10万元以上100万元以下罚款。",
    "处10万元以上100万元以下罚款。",
    "自公布之日起三十个工作日后施行。",
    "<!-- original -->",
]


def _direct():
    ok = True
    forms = ["yuan"]

    # 正例：金额块裸写 → warning
    pos = P134.evaluate("en", MBLOCKS, [
        "A fine of 10 000 to 100 000.",
        "A fine of 10,000 to 100,000 yuan.",
        "Takes effect 30 working days later.",
        "<!-- original -->",
    ], forms)
    want = [f for f in pos if f[0] == "warning" and f[1] == 0]
    print("  %-4s 正例 金额块裸写 warning：%s"
          % ("OK" if len(want) == 1 else "FAIL", pos))
    ok &= len(want) == 1

    # 反例 1：同块带币种词 → 不报
    neg_ok = P134.evaluate("en", MBLOCKS, [
        "A fine of 10 000 to 100 000 yuan.",
        "A fine of 10,000 yuan to 100,000 yuan.",
        "Takes effect 30 working days later.",
        "<!-- original -->",
    ], forms)
    print("  %-4s 反例 带币种词不报：%s" % ("OK" if not neg_ok else "FAIL", neg_ok))
    ok &= not neg_ok

    # 反例 2：屈折后缀（yuan → juana/юаней 类词干 + 短后缀）→ 不报
    neg_infl = P134.evaluate("sl", MBLOCKS, [
        "Globa od 10 000 do 100 000 juanov.",
        "Globa od 10 000 do 100 000 juanov.",
        "Začne veljati po 30 delovnih dneh.",
        "<!-- original -->",
    ], ["juan"])
    print("  %-4s 反例 屈折后缀不报：%s" % ("OK" if not neg_infl else "FAIL", neg_infl))
    ok &= not neg_infl

    # 反例 3：非金额块（无元/万）→ 不判
    neg_nomoney = P134.evaluate("en", MBLOCKS, [
        "A fine of 10 000 yuan.",
        "A fine of 10 000 yuan.",
        "Thirty working days.",
        "<!-- original -->",
    ], forms)
    print("  %-4s 反例 非金额块不报：%s" % ("OK" if not neg_nomoney else "FAIL", neg_nomoney))
    ok &= not neg_nomoney

    # 反例 4：块数不一致 → 跳过
    mis = P134.evaluate("en", MBLOCKS, ["only one"], forms)
    print("  %-4s 反例 块数不一致跳过：%s" % ("OK" if not mis else "FAIL", mis))
    ok &= not mis

    # 反例 5：无词表语向（forms 为空）→ 跳过，不空表硬判
    empty = P134.evaluate("xx", MBLOCKS, [
        "A fine of 10 000.",
        "A fine of 10 000.",
        "Thirty days.",
        "<!-- original -->",
    ], [])
    print("  %-4s 反例 无词表语向跳过：%s" % ("OK" if not empty else "FAIL", empty))
    ok &= not empty

    # 反例 6：外币邻近数字 → 归 P32，本条不报
    neg_fx = P134.evaluate("en", MBLOCKS, [
        "A fine of 10 000 euros.",
        "A fine of 10 000 euros.",
        "Thirty days.",
        "<!-- original -->",
    ], forms, {"en": ["euro"]})
    print("  %-4s 反例 外币归 P32 不重复报：%s" % ("OK" if not neg_fx else "FAIL", neg_fx))
    ok &= not neg_fx

    # 反例 7：人数计量词「10万人」→ 不是金额块，不锚定（REG357-cac 回流）
    ppl_mblocks = [
        "处理不满10万人个人信息的个人信息处理者，应当履行下列义务。",
        "自当年1月1日起累计向境外提供不满10万人个人信息。",
        "小型个人信息处理者应当每两年至少开展一次合规审计。",
        "<!-- original -->",
    ]
    neg_ppl = P134.evaluate("en", ppl_mblocks, [
        "A processor handling the personal information of fewer than 100,000 individuals shall meet the following duties.",
        "Cumulative cross-border provision of personal information of fewer than 100,000 individuals since 1 January of the year.",
        "A small processor shall conduct a compliance audit at least once every two years.",
        "<!-- original -->",
    ], forms)
    print("  %-4s 反例 人数计量词不锚定：%s" % ("OK" if not neg_ppl else "FAIL", neg_ppl))
    ok &= not neg_ppl

    # 正例 2：同母版里的真金额块仍要报（万元 后接「以下」不受影响）
    fine_mblocks = [
        "处10万元以上100万元以下罚款。",
        "处违法所得5万元以下的罚款。",
    ]
    pos2 = P134.evaluate("en", fine_mblocks, [
        "A fine of 10 000 to 100 000.",
        "A fine of up to 50 000.",
    ], forms)
    want2 = [f for f in pos2 if f[0] == "warning"]
    print("  %-4s 正例 真金额块仍报：%s" % ("OK" if len(want2) == 2 else "FAIL", pos2))
    ok &= len(want2) == 2

    return ok


def main():
    good = _direct()
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if good else "FAIL"))
    return 0 if good else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
