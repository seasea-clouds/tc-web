# -*- coding: utf-8 -*-
"""自检：F16 —— 译文 title 中的数字必须都来自母版标题（zh/en 并集）

v1.42 增补单元断言：千分位写法（26,000 / 26.000 / 26 000）须与母版 26000
等价，日期（16.10.2026）不得被并成一个大数。
"""
import importlib.util
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _units():
    """直测插件的取数函数：分组写法归一到整值，日期不被并。"""
    kit = Path(H.KIT)
    p = kit / "plugins" / "frontmatter-title-date-match.py"
    spec = importlib.util.spec_from_file_location("_f16_plugin", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod._nums("26,000 yuan") == {26000}, mod._nums("26,000 yuan")
    assert mod._nums("26.000 yuan") == {26000}
    assert mod._nums("26 000 yuan") == {26000}
    assert mod._nums("2 000 000") == {2000000}
    assert mod._nums("16.10.2026") != {16102026}
    assert mod._nums("9.1%") == {9, 1}
    # v1.43：zh 标题汉字数词换算
    assert mod._cn_nums("干果输华报关前四项前置条件") == {4}, mod._cn_nums("干果输华报关前四项前置条件")
    assert mod._cn_nums("十二步与五单") == {12, 5}
    assert mod._cn_nums("第三类与第九届") == {3, 9}
    assert mod._cn_nums("四到六个月的现金周期") == {4, 6}
    assert mod._cn_nums("一百零五") == {105}
    assert mod._cn_nums("2027年8月前") == set()


def mutate(work):
    _units()
    p = H.lang_file(work, "fr")
    t = H.fm_value(p, "title") or ""
    if re.search(r"(?<!\d)23(?!\d)", t):
        # 母版标题含生效日 23：把 23 改成 16 制造日期错写
        H.patch_fm(p, "title", re.sub(r"(?<!\d)23(?!\d)", "16", t, count=1))
    else:
        # 母版标题无 23：追加一个母版没有的日期数字
        H.patch_fm(p, "title", t + " del 16 octobre 2026")


if __name__ == "__main__":
    raise SystemExit(H.main([("F16", mutate, "fr title 注入母版没有的日期数字 16")]))
