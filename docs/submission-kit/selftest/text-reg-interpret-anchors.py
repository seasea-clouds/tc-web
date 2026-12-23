# -*- coding: utf-8 -*-
"""自检：R48 —— 法规解读段母版要件锚点存活

纯函数直测（同 R29 臂形态）：
  * 合规样本：母版两锚点、译文两词形俱在 → 不判；
  * 反例一：删掉「第三类」对应词形 → 缺 1，info；
  * 反例二：再删体外诊断试剂词形 → 缺 2，warning；
  * 守卫：母版未写的锚点，译文无词形也不计数；未配置语向跳过。

判级下调（第 4 批 B4-4 回流）：缺 1 info、缺 ≥2 warning（原 缺1 warning /
缺≥2 error）。全库定性：单缺多为词形候选未覆盖的正当异译，双缺混杂词形缺口
与未翻译残留稿，均不上 error/warning 重级。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

_p = KIT / "plugins" / "text-reg-interpret-anchors.py"
_spec = importlib.util.spec_from_file_location("r48", str(_p))
R48 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R48)

ROWS = [
    {"lang": "de", "role": "class-iii", "target": "第三类",
     "value": "klasse iii"},
    {"lang": "de", "role": "ivd", "target": "体外诊断试剂",
     "value": "in-vitro-reagenzien"},
]

MASTER_FULL = "本公告针对第三类医疗器械，含体外诊断试剂。"
MASTER_NO_C3 = "本公告针对医疗器械，含体外诊断试剂。"


def _direct():
    ok = True

    # 1) 合规：两锚点词形俱在 → 无缺失、不判级
    good = R48.evaluate(MASTER_FULL,
                        "Klasse III Geräte, einschließlich In-vitro-Reagenzien.",
                        ROWS, "de")
    print("  %-4s 合规两锚点俱在：missing=%s" % ("OK" if good == [] else "FAIL", good))
    ok &= good == [] and R48.severity_of(good) is None

    # 2) 反例一：删「第三类」词形 → 缺 1，info
    one = R48.evaluate(MASTER_FULL, "nur In-vitro-Reagenzien vorgesehen.",
                       ROWS, "de")
    want_one = ["class-iii"]
    print("  %-4s 缺第三类限定：missing=%s sev=%s"
          % ("OK" if one == want_one and R48.severity_of(one) == "info"
             else "FAIL", one, R48.severity_of(one)))
    ok &= one == want_one and R48.severity_of(one) == "info"

    # 3) 反例二：再删体外诊断试剂词形 → 缺 2，warning
    two = R48.evaluate(MASTER_FULL, "allgemeine Medizinprodukte betroffen.",
                       ROWS, "de")
    want_two = {"class-iii", "ivd"}
    print("  %-4s 缺两分支要件：missing=%s sev=%s"
          % ("OK" if set(two) == want_two and R48.severity_of(two) == "warning"
             else "FAIL", two, R48.severity_of(two)))
    ok &= set(two) == want_two and R48.severity_of(two) == "warning"

    # 4) 守卫：母版未写「第三类」，class-iii 不参与计数；ivd 母版有、译文缺仍计入
    guard = R48.evaluate(MASTER_NO_C3, "allgemeine Medizinprodukte.",
                          ROWS, "de")
    print("  %-4s 母版未要求的锚点不判：missing=%s"
          % ("OK" if "class-iii" not in guard and guard == ["ivd"] else "FAIL", guard))
    ok &= "class-iii" not in guard and guard == ["ivd"]

    # 5) 未配候选词形的语向不判（宁宽勿误杀）
    none_lang = R48.evaluate(MASTER_FULL, "irgendwas.", ROWS, "ja")
    print("  %-4s 未配置语向跳过：missing=%s"
          % ("OK" if none_lang == [] else "FAIL", none_lang))
    ok &= none_lang == []

    # 6) 判级钉死：旧级别（1→warning / ≥2→error）回归即红
    legacy_gate = not (R48.severity_of(["a"]) == "warning"
                       or R48.severity_of(["a", "b"]) == "error")
    print("  %-4s 旧判级已移除（1→info、≥2→warning）" % ("OK" if legacy_gate else "FAIL"))
    ok &= legacy_gate

    return ok


def main():
    ok = _direct()
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if ok else "FAIL"))
    return 0 if ok else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
