# -*- coding: utf-8 -*-
"""工具级自检：小数万数字面（R17 维护者待办，2026-12-05 落地 v1.90）。

`_` 前缀：验的是 core.textutil 的事实提取层（`_WAN_RE` + `wan_face_groups` /
`id_numbers`），没有对应插件，按 A6 不占用正名臂；由 `submit.py selftest --kit` 计数。

背景（README R17 行，REG253 实证）：母版写「42.3 万例」时旧 `_WAN_RE` 的 N
是纯整数，不生成 {42.3, 423000, 423} 同义组 ⇒ 译语写本语千分位「423,000」
被判「缺 42.3、多 423000」。出稿侧只能把母版改写成「423000 例」绕行。
v1.90 扩 `_WAN_RE` 支持小数万后，该绕行不再必要。

五臂：
  1. 小数万 42.3 万 → 面组含 423000 / 423（千位读法）；
  2. id_numbers 折出 423000（P36 锚集合）；
  3. 整数万回归：3 万 → {3, 30000, 30} 一字不变；
  4. 千分位歧义保护：「1,500万」不得被读成 1.5 万（15000）；
  5. 全角点小数万「42．3万」同 1。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_KIT = os.path.dirname(_HERE)
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)

from core.textutil import id_numbers, wan_face_groups      # noqa: E402


def main():
    cases = []

    g = wan_face_groups("累计报告 42.3 万例")
    cases.append(("小数万 42.3 万 → 面组含 423000/423",
                  any({"423000", "423"} <= x for x in g)))
    cases.append(("小数万 42.3 万 → 面组含原文 42.3",
                  any("42.3" in x for x in g)))

    ids = id_numbers("累计报告 42.3 万例")
    cases.append(("id_numbers 折出 423000", "423000" in ids))

    g3 = wan_face_groups("共 3 万例")
    cases.append(("整数万回归：3 万 → {3,30000,30}",
                  any({"3", "30000", "30"} <= x for x in g3)))
    ids3 = id_numbers("共 3 万例")
    cases.append(("整数万回归：id_numbers 含 30000/30",
                  "30000" in ids3 and "30" in ids3))

    gcomma = wan_face_groups("共 1,500万件")
    cases.append(("千分位歧义保护：1,500万 不生成 15000",
                  not any("15000" in x for x in gcomma)))

    gfw = wan_face_groups("累计 42．3 万例")
    cases.append(("全角点小数万同 1",
                  any({"423000", "423"} <= x for x in gfw)))

    fails = 0
    for name, ok in cases:
        print("  %-4s %s" % ("OK" if ok else "FAIL", name))
        fails += 0 if ok else 1
    print("小数万数字面：%d 臂，FAIL %d" % (len(cases), fails))
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
