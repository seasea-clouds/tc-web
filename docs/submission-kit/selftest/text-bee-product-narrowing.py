# -*- coding: utf-8 -*-
"""自检臂：P192 蜂产品窄化判据。
形态 B（自带 main()）：stub 视图直调插件 run()。
断言面：
①正向：母版含蜂产品、译语窄化形缺正形 → 报（tr/hi/az/ja 四语）；
②负向：正形在场 → 0；
③射程：母版无蜂产品 → 0；
④射程：非覆盖语向 → 0；
⑤负向：窄化形在非锚块（第二块）→ 0。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugin" / "text-bee-product-narrowing.py",
         _HERE.parent / "plugins" / "text-bee-product-narrowing.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P192 自检臂定位不到插件（draft plugin/ 与 installed plugins/ 均无）")
_spec = importlib.util.spec_from_file_location("P192_draft", str(_PLUG))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

RULE = "P192"


def main():
    class Art:
        def __init__(self, master_body, bodies, slug="bee"):
            self.master_lang = "zh"
            self.master_body = master_body
            self._bodies = dict(bodies)
            self._bodies.setdefault("zh", [master_body])  # 母版块供 _blocks(art,"zh") 用
            self.slug = slug

        def blocks(self, lg):
            return self._bodies.get(lg, [])

    class View:
        def __init__(self, arts):
            self.articles = arts

    def collect(arts):
        out = []
        P.run(View(arts), lambda rule, sev, where, msg: out.append((rule, sev, where, msg)))
        return out

    n = 0

    def ck(cond, label):
        nonlocal n
        n += 1
        assert cond, "FAIL: " + label
        print("OK  " + label)

    ck(len(collect([Art("蜂产品进口", {"tr": ["bal ürünleri ve ginseng"]})])) == 1, "tr 窄化报红")
    f = collect([Art("蜂产品", {"hi": ["मांस, शहद उत्पाद, आंत"]})])
    ck(len(f) == 1 and "शहद उत्पाद" in f[0][3], "hi 窄化报红")
    ck(len(collect([Art("蜂产品", {"az": ["Et, bal məhsulları, bağırsaq"]})])) == 1, "az 窄化报红")
    ck(len(collect([Art("蜂产品", {"ja": ["蜂蜜製品の輸入"]})])) == 1, "ja 窄化报红")
    ck(len(collect([Art("蜂产品", {"tr": ["arı ürünleri ve bal ürünleri"]})])) == 0, "正形在场不报")
    ck(len(collect([Art("蜂蜜制品", {"tr": ["bal ürünleri"]})])) == 0, "母版无蜂产品不报")
    ck(len(collect([Art("蜂产品", {"de": ["Honigprodukte"]})])) == 0, "非覆盖语向不报")
    ck(len(collect([Art("蜂产品", {"tr": ["arı ürünleri", "bal ürünleri"]})])) == 0, "窄化形在非锚块不报")

    print("P192 自检 %d 条断言全过" % n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
