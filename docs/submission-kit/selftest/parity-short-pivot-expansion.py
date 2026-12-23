# -*- coding: utf-8 -*-
"""自检：P143 —— 两个维度。

① 注入臂（H.main red）：把母版某块压成单句短锚，再给 fr 同块补一句——
   真增层必须仍报（防「条号剥离」削弱检测面）。
② 单元臂（直调判据函数）：条号前导剥离——REG371 hu/hy/pl 三语短条号句
   （`A 34. cikk.` / `Հոդված 34։` / `Art. 34.`）剥离后句终符 = 1，不再误报；
   条号 + 两个正文句的真增层剥离后 = 2 仍报；非条号块不受剥离影响。
"""
import importlib.util
import sys
from pathlib import Path

_here = Path(__file__).resolve()
# 祖先扫描定位仓库根（草稿树与 kit 正式位置两种层级都成立；照 acronym 臂写法）
_REPO = None
for _p in _here.parents:
    if (_p / "submission-kit" / "plugins").exists():
        _REPO = _p
        break
if _REPO is None:
    raise SystemExit("找不到仓库根（submission-kit 的父目录）")
sys.path.insert(0, str(_REPO / "submission-kit" / "selftest"))
import _harness as H                                     # noqa: E402

_PIVOT = "订舱前先确认四件事。"

_KIT = _REPO / "submission-kit"
_DRAFT = _here.parent.parent / "plugin" / "parity-short-pivot-expansion.py"
PLUGIN = _DRAFT if _DRAFT.exists() else _KIT / "plugins" / "parity-short-pivot-expansion.py"


def _load():
    sp = importlib.util.spec_from_file_location("p143_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def mutate(work):
    zh = H.lang_file(work, "zh", kind="insight")
    fr = H.lang_file(work, "fr", kind="insight")
    zblocks = [b.strip() for b in H.body_of(zh).strip().split("\n\n") if b.strip()]
    idx = next((i for i, b in enumerate(zblocks)
                if b.count("。") == 1 and "<!-- original -->" not in b
                and not b.lstrip().startswith(("#", "![", "-", "*", ">", "|"))),
               None)
    if idx is None:
        raise RuntimeError("官方尺缺可改写的单句母版块")
    zblocks[idx] = _PIVOT
    H.write_body(zh, "\n\n" + "\n\n".join(zblocks) + "\n")
    fblocks = [b.strip() for b in H.body_of(fr).strip().split("\n\n") if b.strip()]
    fblocks[idx] = fblocks[idx] + " Phrase ajoutée à titre de démonstration."
    H.write_body(fr, "\n\n" + "\n\n".join(fblocks) + "\n")


def unit_main():
    m = _load()

    def cnt(text):
        return m._terms(m._strip_leading_label(text))

    checks = [
        # REG371 三语短条号句实证：剥离后 = 1，旧口径计 2 误报
        (1, "A 34. cikk. A jelen rendelet értelmezéséről a Vámigazgatóság gondoskodik.",
         "REG371 hu 条号 A 34. cikk. 剥离后单句"),
        (1, "Հոդված 34։ Սույն կանոնները մեկնաբանում է Գլխավոր մաքսային վարչությունը։",
         "REG371 hy 条号 Հոդված 34։ 剥离后单句"),
        (1, "Art. 34. Niniejsze rozporządzenie podlega wyjaśnieniu przez Główną Administrację Celną.",
         "REG371 pl 条号 Art. 34. 剥离后单句"),
        (1, "Maddə 9. Bu maddə Gömrük Orqanı tərəfindən şərh olunur.",
         "tr/az 型 Maddə 9. 剥离后单句"),
        (1, "Neni 5. Ky rregull hyn në fuqi më 1 janar.",
         "sq 型 Neni 5. 剥离后单句"),
        (1, "Člen 9. Toto nařízení vykládá celní správa.",
         "cs 型 Člen 9. 剥离后单句"),
        (1, "Статья 9. Настоящее Положение разъясняет Главное таможенное управление.",
         "ru 型 Статья 9. 剥离后单句"),
        # zh「第N条」不走计数断言：「。」(U+3002) 不在 _terms 射程（母版句终符走
        # count，译语计数只收 ASCII 与各语句读），计数恒 0。zh 分支改用
        # en 混排形断言剥离（第N条 + ASCII 句读正文）。
        (1, "第34条 　This rule is interpreted by the General Administration of Customs.",
         "zh 型 第N条（ASCII 正文句读）剥离后单句"),
        # 剥离不打折真增层：条号 + 两个正文句仍计 2
        (2, "Art. 34. A norma értelmezéséről a Vámigazgatóság gondoskodik. Ez kiegészítő magyarázat.",
         "条号 + 两个正文句 → 真增层照报"),
        (2, "Հոդված 34։ Առաջին նախադասությունը։ Երկրորդ նախադասությունը։",
         "hy 条号 + 两句 → 真增层照报"),
        # 剥离不作用：非条号块计数不变
        (1, "Das ist ein kurzer Satz.", "非条号块不剥离，计数不变"),
        (3, "First sentence. Second one. Third one.", "无条号多句不剥离"),
    ]
    fails = 0
    for exp, body, desc in checks:
        got = cnt(body)
        ok = got == exp
        if not ok:
            fails += 1
        print("  %-4s exp=%d got=%d %s" % ("OK" if ok else "FAIL", exp, got, desc))
    print("parity-short-pivot-expansion.py 单元臂：%d 用例，FAIL %d" % (len(checks), fails))
    # zh 纯文本剥离行为断言（「。」不进计数，独立验证）
    zt = m._strip_leading_label("第三十四条　本规定由海关总署负责解释。")
    zok = zt == "本规定由海关总署负责解释。"
    if not zok:
        fails += 1
    print("  %-4s zh 第N条 剥离=%r" % ("OK" if zok else "FAIL", zt))
    return 1 if fails else 0


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P143", mutate, "fr 短锚句块补句", "insight")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
