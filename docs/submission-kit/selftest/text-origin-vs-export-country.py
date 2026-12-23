# -*- coding: utf-8 -*-
"""自检臂：P157 母版写「输出国」，译文不得写成「原产国」。

形态 B（自带 main()）：stub 视图直调插件 run()。事实来源是「母版块 + 同序号
译语块」两件工件，stub 可精确构造。

断言面：
①正向：D-23 实测 5 个语向的原产国误译（hu/ms/he/sw/ka）各报 1 条；
②负向：译语写出口国词族 → 0 条；
③负向（母版块讲原产地证书）：母版该块含「原产地」→ 该块跳过，0 条；
④射程：母版不含「输出国」→ 0 条；单语（无母版）→ 0 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "text-origin-vs-export-country.py",
         _HERE.parent / "plugin" / "text-origin-vs-export-country.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P157 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P157_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH_GATE = ("皮张按风险分四级。\n\n"
           "Ⅰ级：输出国与品种落在准入名单内，境外企业完成注册登记。")
ZH_CERT = ("皮张按风险分四级。\n\n"
           "随货单证还包括原产地证书、贸易合同与发票。")
ZH_PLAIN = ("皮张按风险分四级。\n\n"
            "级别的判定要看加工方式与动物种类。")


class _Art(object):
    parity_on = True
    slug = "stub"

    def __init__(self, langs, bodies):
        self.langs = langs
        self._b = bodies
        self.master_lang = "zh" if "zh" in bodies else None
        self.master_body = bodies.get("zh", "")

    def body(self, lg):
        return self._b.get(lg, "")

    def blocks(self, lg):
        paras = [b.strip() for b in (self._b.get(lg, "")).split("\n\n") if b.strip()]
        head = paras[0].split("\n")[0] if paras else ""
        return [head] + paras[1:] if head else paras


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(langs, bodies):
    out = []
    M.run(_View(_Art(langs, bodies)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P157"]


LEAD = "Hides are graded by risk." + "\n\n"

POS = {
    "hu": "I. szint: a származási ország és a faj szerepel a behozatali listán.",
    "ms": "Tahap I: negara asal dan jenis produk berada dalam senarai akses.",
    "he": "רמה I: מדינת המוצא והסוג נמצאים ברשימת ההיתר.",
    "sw": "Tahap I: nchi asili na aina ya bidhaa ziko kwenye orodha ya ufikiaji.",
    "ka": "I დონე: წარმოშობის ქვეყანა და სახეობა შედის დაშვების სიაში.",
}

NEG = {
    "hu": "I. szint: az exportáló ország és a faj szerepel a behozatali listán.",
    "ms": "Tahap I: negara pengeksport dan jenis produk berada dalam senarai akses.",
    "he": "רמה I: מדינת הייצוא והסוג נמצאים ברשימת ההיתר.",
    "sw": "Tahap I: nchi inayouza nje na aina ya bidhaa ziko kwenye orodha.",
    "ka": "I დონე: ექსპორტიორი ქვეყანა და სახეობა შედის დაშვების სიაში.",
}


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    # ①正向：5 个实测语向各 1 条
    for lg, body in POS.items():
        chk("正向 %s 原产国替位" % lg,
            len(_hits(["zh", lg], {"zh": ZH_GATE, lg: LEAD + body})), 1)

    # ②负向：译语写出口国词族
    for lg, body in NEG.items():
        chk("负向 %s 出口国词族" % lg,
            len(_hits(["zh", lg], {"zh": ZH_GATE, lg: LEAD + body})), 0)

    # ③负向：母版该块讲原产地证书 → 跳过
    for lg, body in POS.items():
        chk("负向 母版块含原产地证书 %s" % lg,
            len(_hits(["zh", lg], {"zh": ZH_CERT, lg: LEAD + body})), 0)

    # ④射程：母版无「输出国」→ 不判；单语无母版 → 不判
    chk("射程 母版无输出国",
        len(_hits(["zh", "hu"], {"zh": ZH_PLAIN, "hu": LEAD + POS["hu"]})), 0)
    chk("射程 单语无母版",
        len(_hits(["hu"], {"hu": LEAD + POS["hu"]})), 0)

    # ⑤负向：本语单证名与「原产国」词族前缀重叠时不得误报（D-20 ko 实测）
    ZH_CERT_PLAIN = ("皮张按风险分四级。\n\n"
                     "第十九条要求产地证书、贸易合同、发票、提单，均由输出国家"
                     "或者地区主管部门出具。")
    chk("负向 ko 单证名 원산지증명서 不误报",
        len(_hits(["zh", "ko"],
                  {"zh": ZH_CERT_PLAIN,
                   "ko": LEAD + "제19조는 원산지증명서, 매매계약서, 상업송장, "
                                "선하증권을 요구하며, 수출국 주관기관이 발급합니다."})), 0)
    chk("负向 ja 单证名 原産地証明書 不误报",
        len(_hits(["zh", "ja"],
                  {"zh": ZH_CERT_PLAIN,
                   "ja": LEAD + "第19条は原産地証明書、売買契約書、商業送り状、"
                                "船荷証券を求め、輸出国の主管機関が発行します。"})), 0)
    chk("正向 ko 裸 원산지 仍报",
        len(_hits(["zh", "ko"],
                  {"zh": ZH_CERT_PLAIN,
                   "ko": LEAD + "제19조는 원산지가 수출국 요건을 충족해야 한다고 "
                                "규정합니다."})), 1)

    if fails:
        print("FAIL P157 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P157 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
