# -*- coding: utf-8 -*-
"""自检：R20 —— 译文标题多一个冒号必须报红；顿号并列不判逗号（v1.66）"""
import importlib.util
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_p = KIT / "plugins" / "text-reg-title-punct.py"
_spec = importlib.util.spec_from_file_location("r20", str(_p))
R20 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R20)


def mutate(work):
    p = H.lang_file(work, "es", "regulation")
    t = p.read_text(encoding="utf-8")
    t2 = re.sub(r'(?m)^(title: ".*?)"$', r'\1: nota"', t, count=1)
    assert t2 != t, "标题未改动"
    p.write_bytes(t2.encode("utf-8"))


def _direct():
    ok = True
    base_enum = "关于防止乍得小反刍兽疫、牛传染性胸膜肺炎传入我国的公告"
    # 正：母版含顿号，译文用连词并列（零逗号）→ 不判 comma 类
    t1 = ("Announcement on preventing the entry of rinderpest and contagious "
          "bovine pleuropneumonia from Chad")
    errs1 = [e for e in R20._title_errors(t1, base_enum) if "comma" in e]
    print("  %-4s 顿号并列译文零逗号不判：%s"
          % ("OK" if not errs1 else "FAIL", errs1))
    ok &= not errs1

    # 正：母版含顿号，德译用 und 并列同理不判
    t2 = ("Bekanntmachung über die Verhinderung der Einschleppung von "
          "Rinderpest und Lungenpest")
    errs2 = [e for e in R20._title_errors(t2, base_enum) if "comma" in e]
    print("  %-4s 顿号并列德译连词不判：%s"
          % ("OK" if not errs2 else "FAIL", errs2))
    ok &= not errs2

    # 反：母版无顿号无逗号，译文多加一个逗号 → 仍判（多切一刀）
    base_plain = "解除巴西南里奥格郎德州新城疫疫情禁令"
    t3 = "Lifting the ban, on Newcastle disease in Rio Grande do Sul, Brazil"
    errs3 = [e for e in R20._title_errors(t3, base_plain) if "comma" in e]
    print("  %-4s 母版无顿号仍拦多逗号：%s"
          % ("OK" if errs3 else "FAIL", errs3))
    ok &= bool(errs3)

    # 反：母版有「，」逗号、译文少一个 → 仍判
    base_cm = "关于A，B的公告"
    t4 = "Announcement on A and B"
    errs4 = [e for e in R20._title_errors(t4, base_cm) if "comma" in e]
    print("  %-4s 母版逗号照旧比对：%s"
          % ("OK" if errs4 else "FAIL", errs4))
    ok &= bool(errs4)

    return ok


def main():
    direct_ok = _direct()
    harness_code = H.main([
        ("R20", mutate, "es 标题多一个冒号", "regulation"),
    ])
    return 0 if direct_ok and harness_code == 0 else 1


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
