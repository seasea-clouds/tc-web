# -*- coding: utf-8 -*-
"""自检：R29 —— 注册/备案两制度词形守卫

R29 为 warning 提示型判据，基线样例与存量历史稿普遍未逐篇分译，故本臂以纯函数
直测为主：压词/缺词报 A，双动作块缺一词报 B，备案位置错位报 C；合规样本放行，
块数不一致跳过 B/C，未入表语向不误报。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
_DRAFT_PLUGIN = _HERE.parents[1] / "plugin" / "language-reg-two-regime.py"
_KIT_PLUGIN = _HERE.parents[1] / "plugins" / "language-reg-two-regime.py"
_PLUGIN = _DRAFT_PLUGIN if _DRAFT_PLUGIN.exists() else _KIT_PLUGIN
KIT = next((p for p in _HERE.parents if (p / "core" / "checker.py").exists()),
           _HERE.parents[1])
sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location("r29", _PLUGIN)
R29 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R29)


def _run(regs, fils, tblocks, mblocks):
    return R29.evaluate("xx", tblocks, mblocks, regs, fils)


def _direct():
    ok = True

    # 母版：块0 仅备案，块1 双动作，块2 仅备案
    mblocks = [
        "收货人备案完成。",
        "特殊化妆品注册或者普通化妆品备案。",
        "生产企业备案取消。",
    ]

    # 1) 合规双轨：双动作块两词并存，备案块无注册词 → 无 B/C
    good = _run(["registrier"], ["hinterleg"],
                ["Empfänger Hinterlegung.",
                 "Registrierung oder Hinterlegung.",
                 "Hersteller Hinterlegung."], mblocks)
    good = [f for f in good if f[0] in ("B", "C")]
    print("  %-4s 合规双轨无 B/C：%s" % ("OK" if not good else "FAIL", good))
    ok &= not good

    # 2) 规则 B：双动作块只命中注册，缺备案
    b_miss_fil = _run(["registration"], ["filing"],
                      ["consignee filing.",
                       "registration number only.",
                       "manufacturer filing."], mblocks)
    b = [f for f in b_miss_fil if f[0] == "B"]
    want = any("备案(filing)" in f[2] for f in b)
    print("  %-4s B 缺备案：%s" % ("OK" if want else "FAIL", b))
    ok &= want

    # 3) 规则 B：双动作块只命中备案，缺注册
    b_miss_reg = _run(["registro"], ["anotación"],
                      ["consignatario anotación.",
                       "anotación ordinaria.",
                       "productora anotación."], mblocks)
    b = [f for f in b_miss_reg if f[0] == "B"]
    want = any("注册(registration)" in f[2] for f in b)
    print("  %-4s B 缺注册：%s" % ("OK" if want else "FAIL", b))
    ok &= want

    # 4) 规则 C：备案位置出现注册词
    c_hit = _run(["usajili"], ["notifikasi"],
                 ["usajili wa watapokeaji.",
                  "usajili au notifikasi.",
                  "usajili wa watengenezaji."], mblocks)
    c = [f for f in c_hit if f[0] == "C"]
    want = len(c) == 2
    print("  %-4s C 备案位置错位 x2：%s" % ("OK" if want else "FAIL", c))
    ok &= want

    # 5) 规则 A：备案词形缺失
    a_miss = _run(["registration"], [], ["x"], mblocks)
    want = any(f[0] == "A" and "备案(filing)" in f[2] for f in a_miss)
    print("  %-4s A 备案缺失：%s" % ("OK" if want else "FAIL", a_miss))
    ok &= want

    # 6) 规则 A：两制度词干相同（压词）
    a_overlap = _run(["registr"], ["registr"], ["x"], mblocks)
    want = any(f[0] == "A" and "同一词干" in f[2] for f in a_overlap)
    print("  %-4s A 压词：%s" % ("OK" if want else "FAIL", a_overlap))
    ok &= want

    # 7) 块数不一致：跳过 B/C，不误报
    misalign = _run(["registration"], ["filing"],
                    ["only one block"], mblocks)
    bc = [f for f in misalign if f[0] in ("B", "C")]
    print("  %-4s 块数不一致跳过 B/C：%s" % ("OK" if not bc else "FAIL", bc))
    ok &= not bc

    # 7b) 「注册人、备案人」主体并列不是双动作块：只出现备案词也不报 B/C
    role = _run(["usajili"], ["notifikasi"],
                ["Wakala wa notifikasi tu."],
                ["化妆品注册人、备案人应当建立质量安全责任制。"])
    bc = [f for f in role if f[0] in ("B", "C")]
    print("  %-4s 主体并列不误报 B/C：%s" % ("OK" if not bc else "FAIL", bc))
    ok &= not bc

    # 7c) frontmatter 不是双动作块
    fm = _run(["registration"], ["filing"],
              ["x"], ["---\ntitle: 注册备案\nslug: a\n---"])
    bc = [f for f in fm if f[0] in ("B", "C")]
    print("  %-4s frontmatter 不误报 B/C：%s" % ("OK" if not bc else "FAIL", bc))
    ok &= not bc

    # 7c2) REG442：「注册备案」连写复合名词不是双动作块：译语用单个概括词也不报 B
    compound = _run(["registrasie"], ["indiening"],
                    ["Nuwe aansoeke moet evalueer.",
                     "Produkte geregistreer voor 2021."],
                    ["2022年起新申请注册备案的产品须同步评价。",
                     "避免卡住注册备案进度。"])
    bc = [f for f in compound if f[0] in ("B", "C")]
    print("  %-4s 连写复合名词不误报 B/C：%s" % ("OK" if not bc else "FAIL", bc))
    ok &= not bc

    # 7c3) 负向：显式「注册或者备案」隔词结构仍判 dual，缺一词必须报 B
    explicit = _run(["注册"], ["备案"],
                    ["仅注册。", "只有注册。", "备案完成。"],
                    ["收货人备案.",
                     "申请特殊化妆品注册或者进行普通化妆品备案的，应当评价.",
                     "生产企业备案."])
    b = [f for f in explicit if f[0] == "B"]
    want = any(f[1] == 1 for f in b)  # 第 2 块（隔词双动作）报 B
    print("  %-4s 隔词显式双动作仍报 B：%s" % ("OK" if want else "FAIL", b))
    ok &= want

    # 7d) 守卫：仅「化妆品」字样（海关通关须知的进境化妆品监管）不触发
    guard_cosmetic_only = R29.applies([
        "进境食品(含保健食品)、化妆品、动植物及其产品等。",
        "长春海关为赛事执委会办理临时备案登记有关手续。",
    ])
    print("  %-4s 泛化妆品稿守卫跳过：%s"
          % ("OK" if not guard_cosmetic_only else "FAIL", guard_cosmetic_only))
    ok &= not guard_cosmetic_only

    # 7e) 守卫：两制度标志并存才触发
    guard_dual = R29.applies([
        "特殊化妆品注册或者普通化妆品备案。",
    ])
    print("  %-4s 两制度并存守卫进入：%s"
          % ("OK" if guard_dual else "FAIL", guard_dual))
    ok &= guard_dual

    # 8) 变格/去符号命中：希腊语 καταχώριση/κοινοποίησης 词干可命中
    gr = _run(["καταχωρ"], ["κοινοποι"],
              ["παραλήπτης κοινοποίηση.",
               "αριθμός καταχώρισης ή κοινοποίησης.",
               "επιχείρηση κοινοποίηση."], mblocks)
    bc = [f for f in gr if f[0] in ("B", "C")]
    print("  %-4s 希腊语去符号命中：%s" % ("OK" if not bc else "FAIL", gr))
    ok &= not bc

    return ok


def main():
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if _direct() else "FAIL"))
    return 0 if _direct() else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
