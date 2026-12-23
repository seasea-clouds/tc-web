# -*- coding: utf-8 -*-
"""自检：R46 —— 药品监管机构名被医疗器械局/本国同名机构顶替

红例（H.main 注入官方尺副本）：de/th/no 引号外的机构名顶替仍报 error。
收窄直测：落在 «» / “” / 「」 书名号引号内部的标题引用串，_inside_quoted
判为内部、不判机构名顶替；引号外同名串仍判外部。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_p = KIT / "plugins" / "language-agency-substitution.py"
_spec = importlib.util.spec_from_file_location("r46", str(_p))
R46 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R46)


def _append(work, lg, sentence):
    p = H.lang_file(work, lg, "regulation")
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def mutate_de(work):
    _append(work, "de", "Die Nationale Verwaltung für Medizinprodukte "
                        "veröffentlicht die Liste der geschützten Sorten.")


def mutate_th(work):
    _append(work, "th", "รายชื่อพันธุ์ยาที่ได้รับความคุ้มครองเผยแพร่โดย"
                        "สำนักงานคณะกรรมการอาหารและยาแห่งชาติ")


def mutate_no(work):
    _append(work, "no", "Nasjonalt legemiddelverk publiserer listen over "
                        "beskyttede sorter.")


def mutate_id(work):
    """A-07 阶段 5 回流（2026-12-03）：id 把中国海关总署写成印尼海关总署
    官方名（DJBC，真实机构），判据须按词表报「中国监管机构被顶替」。"""
    _append(work, "id", "Direktorat Jenderal Bea dan Cukai "
                        "mengumumkan daftar produsen pangan terdaftar.")


def _direct():
    ok = True

    # « » 书名号内部 → 排除（REG356 vi/tr 误伤场景）
    t1 = "«Drug and medical device reform» was issued."
    n1 = "drug and medical device"
    i1 = t1.casefold().find(n1)
    inside1 = R46._inside_quoted(t1.casefold(), i1, i1 + len(n1))
    print("  %-4s «» 标题内部排除：inside=%s" % ("OK" if inside1 else "FAIL", inside1))
    ok &= inside1

    # “ ” 双引号内部 → 排除
    t2 = "The opinion “Drug and device reform” was cited."
    n2 = "drug and device reform"
    i2 = t2.casefold().find(n2)
    inside2 = R46._inside_quoted(t2.casefold(), i2, i2 + len(n2))
    print("  %-4s “” 标题内部排除：inside=%s" % ("OK" if inside2 else "FAIL", inside2))
    ok &= inside2

    # 引号外的机构名 → 不排除（仍报红）
    t3 = "The Drug and Medical Device Bureau issued the notice."
    n3 = "drug and medical device"
    i3 = t3.casefold().find(n3)
    inside3 = R46._inside_quoted(t3.casefold(), i3, i3 + len(n3))
    print("  %-4s 引号外机构名不排除：inside=%s" % ("OK" if not inside3 else "FAIL", inside3))
    ok &= not inside3

    # 「 」 角括号内部 → 排除
    t4 = "「Drug and device reform」 wurde zitiert."
    n4 = "drug and device reform"
    i4 = t4.casefold().find(n4)
    inside4 = R46._inside_quoted(t4.casefold(), i4, i4 + len(n4))
    print("  %-4s 「」 标题内部排除：inside=%s" % ("OK" if inside4 else "FAIL", inside4))
    ok &= inside4

    # v1.1 回归：德语 „…“ 排版必须成对（旧实现在此栈永不清空）
    t5 = "Die Regelung „Struktur und Zusammensetzung“ gilt."
    n5 = "struktur und zusammensetzung"
    i5 = t5.casefold().find(n5)
    inside5 = R46._inside_quoted(t5.casefold(), i5, i5 + len(n5))
    print("  %-4s de „…“ 内部排除：inside=%s" % ("OK" if inside5 else "FAIL", inside5))
    ok &= inside5

    # v1.1 回归：德语引号闭合之后，正文里的机构名不得再被判为「引号内」
    # （REG306 de 第 141/144/145/148 块正是这种假阴性：前面出现过 „Guo“、
    #  „Zhun“，旧实现把 “ 全当开引号，栈越积越深）
    t6 = ("Das Zeichen „Guo“ gilt für inländische Produkte. "
          "Die Nationale Arzneimittel- und Medizinprodukteverwaltung legt das "
          "Format fest.")
    n6 = "nationale arzneimittel- und medizinprodukteverwaltung"
    i6 = t6.casefold().find(n6)
    inside6 = R46._inside_quoted(t6.casefold(), i6, i6 + len(n6))
    print("  %-4s de 德语引号闭合后不误判：inside=%s"
          % ("OK" if not inside6 else "FAIL", inside6))
    ok &= not inside6

    # “…” 英文排版仍成对，且闭合后的机构名不误判
    t7 = ("The opinion “reform” was cited. The Drug and Medical Device "
          "Bureau issued the notice.")
    n7 = "drug and medical device bureau"
    i7 = t7.casefold().find(n7)
    inside7 = R46._inside_quoted(t7.casefold(), i7, i7 + len(n7))
    print("  %-4s “… 闭合后不误判：inside=%s" % ("OK" if not inside7 else "FAIL", inside7))
    ok &= not inside7

    return ok


def main():
    direct_ok = _direct()
    harness_code = H.main([
        ("R46", mutate_de, "de 医疗器械局顶替 NMPA", "regulation"),
        ("R46", mutate_th, "th 泰国 อย. 顶替 NMPA", "regulation"),
        ("R46", mutate_no, "no 挪威本国药监局顶替 NMPA", "regulation"),
        ("R46", mutate_id, "id 印尼海关总署（DJBC）顶替中国海关总署",
         "regulation"),
    ])
    return 0 if direct_ok and harness_code == 0 else 1


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
