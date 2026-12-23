# -*- coding: utf-8 -*-
"""自检臂：P190 亚美尼亚语数字月份形 N-ին ամսվա。

形态 B（自带 main()）：stub 视图直调插件 run()。
断言面：
①正向：母版含完整日期、hy 同块写 `1-ին ամսվա` → 1 条；
②负向：hy 写本语月名 `հունվարի` → 0 条；
③射程：母版该块无完整日期（只写「第 1 个月」）→ 0 条；
④射程：无母版（单语）→ 0 条；
⑤负向：非目标块（母版日期块无命中）→ 0 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugin" / "language-hy-numeric-month.py",
         _HERE.parent / "plugins" / "language-hy-numeric-month.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P190 自检臂定位不到插件（draft plugin/ 与 installed plugins/ 均无）")
_spec = importlib.util.spec_from_file_location("P190_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH_DATE = ("商标审查按先申请原则。现行《商标法》第三十一条规定申请在先的"
           "初步审定并公告；2026年修订、2027年1月1日施行的新版放在第三十五条。")
ZH_NO_DATE = ("路径不止一条。向匈牙利知识产权局申请国家商标，或通过欧盟"
              "知识产权局申请欧盟商标，按当期官方标准核实。")
HY_BAD = ("Նոր տարբերակը, որը ուժի մեջ կմտնի 2027 թվականի 1-ին ամսվա 1-ից, "
          "այս կանոնը տեղափոխում է 35-րդ հոդված։")
HY_OK = ("Նոր տարբերակը, որը ուժի մեջ կմտնի 2027 թվականի հունվարի 1-ից, "
         "այս կանոնը տեղափոխում է 35-րդ հոդված։")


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
    return [f for f in out if f[0] == "P190"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    chk("正向 hy 数字月份", len(_hits(["zh", "hy"], {"zh": ZH_DATE, "hy": HY_BAD})), 1)
    chk("负向 hy 本语月名", len(_hits(["zh", "hy"], {"zh": ZH_DATE, "hy": HY_OK})), 0)
    chk("射程 母版无完整日期", len(_hits(["zh", "hy"], {"zh": ZH_NO_DATE, "hy": HY_BAD})), 0)
    chk("射程 单语无母版", len(_hits(["hy"], {"hy": HY_BAD})), 0)
    chk("负向 空译块", len(_hits(["zh", "hy"], {"zh": ZH_DATE, "hy": ""})), 0)

    if fails:
        print("FAIL P190 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P190 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
