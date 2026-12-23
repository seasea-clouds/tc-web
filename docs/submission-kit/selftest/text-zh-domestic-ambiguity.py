# -*- coding: utf-8 -*-
"""自检臂：P193 母版「国内」歧义判据。
形态 B（自带 main()）：stub 视图直调插件 run()。
断言面：
①正向：母版「给国内客户供货」→ 报；
②负向：「中国国内」已限定 → 0；
③射程：母版无「国内」→ 0；
④射程：master_lang 非 zh → 0；
⑤正向：同段多处未限定「国内」→ 报且计数为 2。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugin" / "text-zh-domestic-ambiguity.py",
         _HERE.parent / "plugins" / "text-zh-domestic-ambiguity.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P193 自检臂定位不到插件（draft plugin/ 与 installed plugins/ 均无）")
_spec = importlib.util.spec_from_file_location("P193_draft", str(_PLUG))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

RULE = "P193"


def main():
    class Art:
        def __init__(self, master_body, slug="domestic", master_lang="zh"):
            self.master_lang = master_lang
            self.master_body = master_body
            self.slug = slug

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

    f = collect([Art("西班牙一家装瓶厂给国内客户供货，注册范围只写了初榨。")])
    ck(len(f) == 1 and f[0][0] == RULE, "未限定「国内客户」报红")
    ck("国内客户" in f[0][3], "报点带原文上下文")
    ck(len(collect([Art("西班牙一家装瓶厂给中国国内客户供货。")])) == 0, "「中国国内」放行")
    ck(len(collect([Art("西班牙一家装瓶厂给中国境内客户供货。")])) == 0, "无「国内」不判")
    ck(len(collect([Art("给国内客户供货。", master_lang="en")])) == 0, "非 zh 母版不判")
    f2 = collect([Art("国内客户两批，国内客户再来一批。")])
    ck(len(f2) == 1 and "2 处" in f2[0][3], "同段两处合并报 1 条且计数为 2")
    print("P193 单元臂 PASS（%d 条断言）" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
