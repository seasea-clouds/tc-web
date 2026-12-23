# -*- coding: utf-8 -*-
"""自检：P140 —— 母版拉丁学名须逐字保留（不得意译/不得改大小写）"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _plugin():
    here = Path(__file__).resolve().parent
    for cand in (here.parent / "plugin" / "language-latin-taxon-verbatim.py",
                 here.parent / "plugins" / "language-latin-taxon-verbatim.py"):
        if cand.exists():
            spec = importlib.util.spec_from_file_location("p140", str(cand))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise AssertionError("找不到 P140 插件文件")


def _unit():
    m = _plugin()
    assert m._covered("Anastrepha obliqua",
                      "Anastrepha fraterculus, A. obliqua"), "属名缩写应放行"
    assert not m._covered("Anastrepha obliqua", "A. obliqua only"), \
        "正文无属名全形时缩写不算覆盖"
    assert m._covered("Pantoea agglomerans", "Pantoea agglomerans"), "全名应放行"
    assert not m._covered("Pantoea agglomerans", "P. agglomerans"), \
        "仅缩写且无属名全形应报缺"
    spans = m._spans("Risk Ownership, Item by Item, with Clear Boundaries. "
                     "Asset and Data Rights; Exit and Handover. "
                     "Anastrepha obliqua 列入。")
    assert spans == {"Anastrepha obliqua"}, spans


def mutate(work):
    # 负向控制（v2）：母版内嵌英文标题里的 `Item by` 不是学名，不得报红
    p = H.lang_file(work, "zh")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n这一页是 Risk Ownership, Item by Item, with Clear Boundaries。\n")
    hits = H._rules_hit(work, "P140")
    if hits:
        raise AssertionError("P140 把英文标题误当学名：%s" % hits[0].detail[:120])
    # 母版新增一株菌的拉丁学名，各译语都没有 → 应报「学名缺失」
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n附表列入 Pantoea agglomerans 一株，用于发酵。\n")


if __name__ == "__main__":
    _unit()
    raise SystemExit(H.main([("P140", mutate, "母版学名译语缺失")]))
