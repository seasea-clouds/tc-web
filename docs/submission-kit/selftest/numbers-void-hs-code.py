# -*- coding: utf-8 -*-
"""自检臂：P194 已作废税号判据。"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugin" / "numbers-void-hs-code.py",
         _HERE.parent / "plugins" / "numbers-void-hs-code.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P194 自检臂定位不到插件")
_spec = importlib.util.spec_from_file_location("P194_draft", str(_PLUG))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)


def main():
    class Art:
        def __init__(self, bodies, slug="void", master_body=""):
            self.parsed = dict(bodies)
            self.slug = slug
            self.master_body = master_body

        def body(self, lg):
            return self.parsed.get(lg, "")

    class View:
        def __init__(self, arts):
            self.articles = arts

    def collect(arts):
        out = []
        P.run(View(arts), lambda r, s, w, m: out.append((r, s, w, m)))
        return out

    n = 0

    def ck(cond, label):
        nonlocal n
        n += 1
        assert cond, "FAIL: " + label
        print("OK  " + label)

    f = collect([Art({"zh": "初榨油橄榄油按 1509100000 报。", "en": "File under 1509100000."})])
    ck(len(f) == 2, "母版与译语各报一次")
    ck("1509200000" in f[0][3], "报点带接续号")
    ck(len(collect([Art({"zh": "按 1509200000 报。"})])) == 0, "现行号不报")
    ck(len(collect([Art({"zh": "按 1509900000 报。"})])) == 0, "表外号不报")
    ck(len(collect([Art({"zh": "1509100000 与 1509100000 两处。"})])) == 1, "同号多处只报一条")
    ck(len(collect([Art({"zh": "1509100000 已作废。"},
                        master_body="1509100000 已作废。")])) == 0,
       "母版已标作废的号不再提示")
    print("P194 单元臂 PASS（%d 条断言）" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
