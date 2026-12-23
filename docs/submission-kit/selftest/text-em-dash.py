# -*- coding: utf-8 -*-
"""自检：ST01 —— 正文出现 em dash（破折号）
v1.2：注入臂验证报红与还原归零；单元臂直调 check_style 断言国标号一字线豁免
（GB/GB-T/分段号）与报点「正文第 N 行」语义。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "fr")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLe contrôle — obligatoire depuis 2022 — prend deux jours.\n")


def unit_main():
    """直调 check_style：国标号豁免＋真破折号照报＋报点文案。"""
    from plugins import _style

    findings = []

    def add(rule, sev, loc, detail):
        findings.append((rule, sev, detail))

    # 1) 三种国标号形态一字线全部豁免
    findings.clear()
    _style.check_style("t/gb", "GB 10136—2015 是官方标准。\n"
                               "GB/T 2760—2024 同样登记。\n"
                               "分段号 GB 5009.22—2017 也豁免。\n", add)
    st01 = [f for f in findings if f[0] == "ST01"]
    assert not st01, "国标号一字线误报: %r" % st01

    # 2) 真破折号照报，报点含「正文第 N 行」
    findings.clear()
    _style.check_style("t/dash", "第一段干净。\n\n真破折号——出现在这里。\n", add)
    st01 = [f for f in findings if f[0] == "ST01"]
    assert len(st01) == 1, "真破折号应报 1 处: %r" % st01
    assert "正文第 3 行" in st01[0][2], "报点应含「正文第 3 行」: %r" % st01[0][2]

    # 3) 同行含国标号＋真破折号仍报
    findings.clear()
    _style.check_style("t/mix", "依据 GB 10136—2015 执行——破折号真身。\n", add)
    st01 = [f for f in findings if f[0] == "ST01"]
    assert len(st01) == 1, "国标号同行真破折号应报: %r" % st01

    print("单元臂 3 组断言 OK（国标号豁免／报点语义／混合行照报）")


if __name__ == "__main__":
    rc = H.main([("ST01", mutate, "fr 正文插入 em dash")])
    if rc == 0:
        unit_main()
    raise SystemExit(rc)
