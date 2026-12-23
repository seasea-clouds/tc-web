# -*- coding: utf-8 -*-
"""自检：P188 —— 落款标签只许出现在末块行首。

单元臂直调 run()，四向断言：
  ① 摘要里出现「Annettu: 7.」→ 报（REG439 实测事故形状）；
  ② 末块落款「Datum: 7. rujna 2021.」→ 不报（标签本就该在这）；
  ③ 中间块出现「Dateret: 7.」→ 报；
  ④ 正文正常句子「issued on 7 September 2021」→ 不报（无冒号+数字形状）。
"""
import importlib.util
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_KIT = os.path.dirname(_HERE)


def _load_plugin():
    path = os.path.join(_KIT, "plugins", "text-signoff-label-placement.py")
    spec = importlib.util.spec_from_file_location("_p188_probe", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BODY_OK = ("Standardin soveltaminen alkaa 22. marraskuuta 2021.\n\n"
           "The measure was issued on 7 September 2021.\n\n"
           "Annettu: 7. syyskuuta 2021")


class _Art:
    slug = "unit-p187"

    def __init__(self, langs, fm=None, body=None):
        self.langs = langs
        self._fm = fm or {}
        self._body = body or {}

    def fm(self, lg):
        return self._fm.get(lg, {})

    def body(self, lg):
        return self._body.get(lg, "")


class _View:
    def __init__(self, articles):
        self.articles = articles


def main():
    m = _load_plugin()
    cases = []

    def chk(name, art, want):
        out = []
        m.run(_View([art]), lambda r, s, loc, msg: out.append((r, s, loc, msg)))
        got = bool(out)
        cases.append((name, got == want, out[:1]))

    # ① 摘要被批量标签污染
    chk("摘要含「Annettu: 7.」应报",
        _Art(["fi"], fm={"fi": {"excerpt": "GB 29921-2021 julkaistiin Annettu: 7. syyskuuta 2021."}},
             body={"fi": BODY_OK}), True)
    # ② 末块落款合法
    chk("末块落款「Datum: 7. rujna 2021.」不报",
        _Art(["hr"], fm={"hr": {"excerpt": "Novi standard objavljen je 7. rujna 2021."}},
             body={"hr": "Prvi blok teksta.\n\nDrugi blok teksta.\n\nDatum: 7. rujna 2021."}), False)
    # ③ 中间块被污染
    chk("中间块含「Dateret: 7.」应报",
        _Art(["da"], fm={"da": {"excerpt": "Nye standarder fra 2021."}},
             body={"da": "Første blok.\n\nDateret: 7. september 2021.\n\nSidste blok."}), True)
    # ④ 普通句子不是标签
    chk("正文「issued on 7 September 2021」不报",
        _Art(["en"], fm={"en": {"excerpt": "New standards issued in 2021."}},
             body={"en": BODY_OK}), False)

    fails = 0
    for name, ok, sample in cases:
        print("  %-4s %s" % ("OK" if ok else "FAIL", name))
        if not ok:
            fails += 1
            print("       实得：%s" % (sample,))
    print("P188 落款标签位置：%d 个用例，FAIL %d" % (len(cases), fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())