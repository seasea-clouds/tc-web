# -*- coding: utf-8 -*-
"""自检臂：P158 title 逗号数必须与母版一致、且不得含分隔符。

断言面：
①正向：母版 1 逗号，译语 2 逗号 → 1 条；
②正向：译语含 `:` 或 `|` → 1 条；
③负向：逗号数相同且无分隔符 → 0 条；
④负向：母版本身 2 逗号、译语 2 逗号 → 0 条（按母版取值，不写死 1）；
⑤射程：无母版（单语）→ 0 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "frontmatter-title-comma-parity.py",
         _HERE.parent / "plugin" / "frontmatter-title-comma-parity.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P158 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P158_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH1 = "皮张 I 到 IV 级输华，哪级要准入哪级只要注册"


class _Art(object):
    parity_on = True
    slug = "stub"

    def __init__(self, titles):
        self.langs = list(titles)
        self._t = titles
        self.master_lang = "zh" if "zh" in titles else None

    def fm(self, lg):
        return {"title": self._t.get(lg, "")}


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(titles):
    out = []
    M.run(_View(_Art(titles)), lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P158"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    chk("正向 译语两个逗号",
        len(_hits({"zh": ZH1, "nl": "Huidimport I tot IV, welk niveau toegang, welk alleen registratie"})), 1)
    # 冒号/竖线臂：样例本身也没有逗号，因此「逗号数不符 + 分隔符」各一条 = 2
    chk("正向 译语含冒号",
        len(_hits({"zh": ZH1, "tr": "Deri ithalatı I–IV, hangi düzey: giriş ister"})), 1)
    chk("正向 译语含竖线",
        len(_hits({"zh": ZH1, "en": "Hide imports I to IV, which | need access"})), 1)
    chk("负向 逗号数相同",
        len(_hits({"zh": ZH1, "en": "Hide Imports I to IV, Which Levels Need Access"})), 0)
    chk("负向 本语不用逗号并列（sv/ja 习惯）",
        len(_hits({"zh": ZH1, "sv": "Vilka hudar till Kina kräver tillträde och vilka bara registrering"})), 0)
    chk("负向 阿拉伯逗号算一次并置",
        len(_hits({"zh": ZH1, "fa": "واردات چرم به چین، فهرست مجاز و ثبت در کدام سطح"})), 0)
    chk("负向 母版两个逗号且译语一致",
        len(_hits({"zh": "皮张分级，Ⅰ到Ⅳ级，哪级要准入",
                   "de": "Hautimporte, Stufen I bis IV, welche Zugang brauchen"})), 0)
    # F-06 回流：母版 title 零逗号（无「主标题，副标题」并置结构）时不校验逗号数——
    # 中文无分隔并列三品名，拉丁语系必须加逗号，属本语排印。全库 410 篇零逗号
    # 母版中 27 篇译语加逗号，逐篇回读无一处真缺陷。
    chk("负向 母版零逗号+译语列举加逗号（F-06）",
        len(_hits({"zh": "西班牙蜂花粉蜂胶输华先查准入名单三项条目",
                   "de": "Honig, Pollen, Propolis aus Spanien nach China, Liste je Warengruppe prüfen"})), 0)
    chk("正向 母版零逗号+译语含分隔符仍报",
        len(_hits({"zh": "西班牙蜂花粉蜂胶输华先查准入名单三项条目",
                   "en": "Spanish bee products: honey | pollen | propolis"})), 1)
    chk("射程 单语无母版",
        len(_hits({"nl": "Huidimport I tot IV, welk niveau toegang, welk alleen registratie"})), 0)

    if fails:
        print("FAIL P158 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P158 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
