# -*- coding: utf-8 -*-
"""自检：R47 —— 行政区划层级被换成本国层级词（母版同块计数对齐版）

每条臂做两件事：
  ① 负向控制：母版块只写「县级/州级」语境 + 译语用本国层级词 → 必须**不报**
     （REG311 实测 23 处「县级→județean」正译，无条件裸词形匹配会整片误伤）；
  ② 正向注入：追加母版块含触发词（省/直辖市/自治区）+ 同一本国层级词 → 必须报红。
  REG337 新增第三臂：同一块内「省级」已由正形覆盖、「县级」用错形 → 必须**不报**；
  第四臂为同块正形缺失的正向注入 → 必须报红。
负向断言在 mutate 内实跑一次 check，判据若退回无条件匹配或块级粗判即抛错使臂失败。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "R47"


def _append(work, lg, sentence, kind="regulation"):
    p = H.lang_file(work, lg, kind)
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def _pair(work, zh_sent, lg, lg_sent):
    """母版块与译语块同序追加，保证同序号对齐。"""
    _append(work, "zh", zh_sent)
    _append(work, lg, lg_sent)


def _assert_quiet(work, ctx):
    hits = H._rules_hit(work, RULE)
    if hits:
        raise AssertionError("R47 对正译误报（%s）：%s"
                             % (ctx, hits[0].detail[:120]))


def _assert_hit(work, ctx):
    hits = H._rules_hit(work, RULE)
    if not hits:
        raise AssertionError("R47 漏报（%s）" % ctx)


# ---- ro：județean 既是「省级」误译，也是「县级」正解 ----
def mutate_ro(work):
    _pair(work, "县级人民政府食品安全监督管理部门依法开展监督检查。",
          "ro", "Organele de nivel județean efectuează inspecții.")
    _assert_quiet(work, "ro 县级→județean 正译")
    _pair(work, "省、自治区、直辖市人民政府卫生行政部门制定食品安全地方标准。",
          "ro", "Verificarea județeană a dosarului se organizează "
                "de administrația centrală.")


# ---- hu：megyei 同上 ----
def mutate_hu(work):
    _pair(work, "县级人民政府组织本行政区域的食品安全工作。",
          "hu", "A megyei kormány végzi a helyi feladatokat.")
    _assert_quiet(work, "hu 县级→megyei 正译")
    # REG337 同块多层级负向控制：省级已由正形覆盖时，megyei 对应县级，不得报红。
    _pair(work,
          "省级卫生行政部门公布食品安全标准，县级以上人民政府卫生行政部门给予指导。",
          "hu",
          "A tartományi egészségügyi hatóság közzéteszi a szabványokat; "
          "a megyei kormány iránymutatást ad.")
    _assert_quiet(work, "hu 同块省级正形覆盖 + 县级错形")
    _pair(work, "省级药品监督管理部门负责审批。",
          "hu", "A megyei gyógyszerészeti igazgatóság ellenőrzi az anyagokat.")


# ---- REG337：同块「省级」无正形，错形必须报红 ----
def mutate_hu_mixed_bad(work):
    _pair(work,
          "省级卫生行政部门公布食品安全标准，县级以上人民政府卫生行政部门给予指导。",
          "hu",
          "A megyei egészségügyi hatóság közzéteszi a szabványokat; "
          "a megyei kormány iránymutatást ad.")
    _assert_hit(work, "hu 同块省级正形缺失")


# ---- be：абласн 对应本国州级 ----
def mutate_be(work):
    _pair(work, "县级市场监督管理部门应当公布查处结果。",
          "be", "Абласныя органы кантролю апублікуюць вынікі.")
    _assert_quiet(work, "be 县级→абласн 正译")
    _pair(work, "省级药品监督管理部门设立。",
          "be", "Абласное ўпраўленне лекаў ствараецца правіламі.")


# ---- he：עיר בירה（首都）顶替「直辖市」 ----
def mutate_he(work):
    _pair(work, "设区的市级以上人民政府应当统筹规划。",
          "he", "הבקשה מוגשת לעיר בירה.")
    _assert_quiet(work, "he 无「直辖市」语境")
    _pair(work, "直辖市人民政府依照本条例实施管理。",
          "he", "הבקשה מוגשת לעיר בירה ישירות.")


# ---- sw：eneo binafsi（私人区域）顶替「自治区」 ----
def mutate_sw(work):
    _pair(work, "县级人民政府应当加强能力建设。",
          "sw", "Mamlaka za eneo binafsi zinafanya kazi.")
    _assert_quiet(work, "sw 无「自治区」语境")
    _pair(work, "自治区人民政府依照本条例执行。",
          "sw", "Mamlaka ya eneo binafsi inatekeleza kanuni hizi.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        (RULE, mutate_ro, "ro 县(județ)顶替省·县级正译不误报", "regulation"),
        (RULE, mutate_hu, "hu 州(megye)顶替省·县级正译不误报", "regulation"),
        (RULE, mutate_hu_mixed_bad, "hu 同块省正形缺失报红", "regulation"),
        (RULE, mutate_be, "be 州(абласн)顶替省·正译不误报", "regulation"),
        (RULE, mutate_he, "he 首都顶替直辖市", "regulation"),
        (RULE, mutate_sw, "sw 私人区域顶替自治区", "regulation"),
    ]))
