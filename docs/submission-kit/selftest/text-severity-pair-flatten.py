# -*- coding: utf-8 -*-
"""自检臂：P156 母版「轻则…重则…」分档不得被压平成频率副词重复。

形态 B（自带 main() + PASS/FAIL）：stub 视图直调插件 run()。

断言面：
①正向：af「soms … soms」、ta「சில நேரங்களில் … சில நேரங்களில்」、
   tr「bazen … bazen」各报 1 条（D-08 实测形态）；
②负向：同一块写成两档（af in die ligte geval … in die ergste geval /
   ta இலகுவான நிலையில் … கடுமையான நிலையில் / tr hafif durumda … ağır durumda）→ 0 条；
③射程：母版该块没有「轻则/重则」时，频率副词重复仍 0 条（不判概率陈述）；
④射程：频率副词只出现 1 次 → 0 条；无母版（单语）→ 0 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "text-severity-pair-flatten.py",
         _HERE.parent / "plugin" / "text-severity-pair-flatten.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P156 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P156_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH_TIER = ("轻则补材料，重则整批退运。\n\n"
           "第二段照常。")
ZH_PLAIN = "补材料要一两天。\n\n第二段照常。"

AF_FLAT = "Die kwessies word nie opgemerk nie, soms is bykomende materiaal nodig " \
          "en soms word die hele besending teruggestuur."
AF_TIER = "Die kwessies word nie opgemerk nie; in die ligte geval word bykomende " \
          "materiaal gevra, in die ergste geval word die hele besending teruggestuur."
TA_FLAT = "சில நேரங்களில் கூடுதல் ஆவணங்கள் தேவைப்படும், சில நேரங்களில் முழு " \
          "சரக்கும் திருப்பி அனுப்பப்படும்."
TA_TIER = "இலகுவான நிலையில் கூடுதல் ஆவணங்கள் தேவைப்படும், கடுமையான நிலையில் " \
          "முழு சரக்கும் திருப்பி அனுப்பப்படும்."
TR_FLAT = "Bazen ek belge gerekir, bazen tüm sevkiyat geri gönderilir."
TR_TIER = "Hafif durumda ek belge istenir, ağır durumda tüm sevkiyat geri gönderilir."


class _Art(object):
    parity_on = True
    slug = "stub"

    def __init__(self, bodies):
        self.langs = list(bodies)
        self._b = bodies
        self.master_lang = "zh" if "zh" in bodies else None
        self.master_body = bodies.get("zh", "")

    def body(self, lg):
        return self._b.get(lg, "")

    def blocks(self, lg):
        return [b.strip() for b in (self._b.get(lg, "")).split("\n\n") if b.strip()]


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(bodies):
    out = []
    M.run(_View(_Art(bodies)), lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P156"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    # ①正向：压平形态各 1 条
    for lg, flat in (("af", AF_FLAT), ("ta", TA_FLAT), ("tr", TR_FLAT)):
        chk("正向 %s 频率副词重复" % lg,
            len(_hits({"zh": ZH_TIER, lg: flat})), 1)

    # ②负向：两档重写 → 0
    for lg, tier in (("af", AF_TIER), ("ta", TA_TIER), ("tr", TR_TIER)):
        chk("负向 %s 两档重写" % lg,
            len(_hits({"zh": ZH_TIER, lg: tier})), 0)

    # ③射程：母版无轻则/重则 → 0
    for lg, flat in (("af", AF_FLAT), ("ta", TA_FLAT)):
        chk("射程 母版无分档 %s" % lg,
            len(_hits({"zh": ZH_PLAIN, lg: flat})), 0)

    # ④射程：只出现一次的频率副词 → 0；无母版 → 0
    chk("射程 副词仅一次",
        len(_hits({"zh": ZH_TIER,
                   "af": "Die kwessies word nie opgemerk nie; soms word die hele "
                         "besending teruggestuur."})), 0)
    chk("射程 单语无母版", len(_hits({"af": AF_FLAT})), 0)

    if fails:
        print("FAIL P156 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P156 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
