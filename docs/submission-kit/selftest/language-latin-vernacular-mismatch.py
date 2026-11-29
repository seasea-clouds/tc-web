# -*- coding: utf-8 -*-
"""自检：P103 —— 本语俗名与拉丁学名指向不一致（已知错形表命中）

两段：
  ① 注入臂（台架）：在官方尺 hi 正文追加一块「学名 Trogoderma granarium ＋
     错形 आयत」→ 断言报红、还原归零；
  ② 纯函数正反例：正例命中（含 zh 母版学名路径）、俗名正确 / 只有拉丁名 /
     英文声明块 / `<!-- original -->` 块四条反例不命中。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P103"
TAXA = frozenset({"trogoderma"})
PAIRS = [("आयत", "आयात")]


def _load():
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "lang_vern",
        Path(H.KIT) / "plugins" / "language-latin-vernacular-mismatch.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _check_scan_block():
    """纯函数正反例：返回 True 表示全部符合预期。"""
    mod = _load()
    scan = mod.scan_block
    bad = "इस प्रेषण में Trogoderma granarium पाया गया; आयत हेतु शर्तें लागू हैं।"
    good = bad.replace("आयत", "आयात")
    latin_only = "इस प्रेषण में Trogoderma granarium पाया गया।"
    declared = ("The consignment is in compliance with the requirements described "
                "in the Protocol. इसके अलावा Trogoderma granarium आयत हेतु शर्तें।")
    original = "<!-- original --> Trogoderma granarium आयत"
    # zh 母版学名路径：属名不在 latin-taxon 词表，但「属名 种加词」在母版里逐字存在
    master_path = "Avena sativa के साथ आयत हेतु शर्तें लागू हैं।"
    cases = [
        (scan(bad, "hi", PAIRS, TAXA, ""), 1, "正例命中"),
        (scan(good, "hi", PAIRS, TAXA, ""), 0, "俗名正确不命中"),
        (scan(latin_only, "hi", PAIRS, TAXA, ""), 0, "仅拉丁名不命中"),
        (scan(declared, "hi", PAIRS, TAXA, "",
              re.compile(r"The consignment is in compliance")), 0,
         "英文声明块豁免"),
        (scan(original, "hi", PAIRS, TAXA, ""), 0, "original 块豁免"),
        (scan(master_path, "hi", PAIRS, frozenset(), "Avena sativa 燕麦"), 1,
         "母版学名路径命中"),
        (scan(bad, "hi", [], TAXA, ""), 0, "该语向未登记错形不命中"),
    ]
    for hits, want, desc in cases:
        if len(hits) != want:
            print("FAIL P103 反例断言失败：%s（期望 %d 实际 %d）"
                  % (desc, want, len(hits)))
            return False
    return True


def mutate(work):
    """注入 REG225 hi 的真实缺陷形状：同一块里学名在位、俗名写成错形।"""
    p = H.lang_file(work, "hi", "regulation")
    body = H.body_of(p).rstrip("\n")
    H.write_body(p, body
                 + "\n\n(4) इस प्रेषण में Trogoderma granarium पाया गया है;"
                   " आयत हेतु अतिरिक्त शर्तें लागू होती हैं।\n")


if __name__ == "__main__":
    if not _check_scan_block():
        raise SystemExit(1)
    raise SystemExit(H.main([
        (RULE, mutate, "hi 学名在位、俗名错形", "regulation"),
    ]))
