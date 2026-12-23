# -*- coding: utf-8 -*-
"""自检：P150 —— 中文概念被译语换成相邻概念（排油 → 燃烧脂肪）"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    for _c in (_up / "_harness.py", _up / "submission-kit" / "selftest" / "_harness.py"):
        if _c.exists():
            sys.path.insert(0, str(_c.parent))
            break
    else:
        continue
    break
import _harness as H                                     # noqa: E402

NAME = "text-semantic-pair-guard.py"


def mutate(work):
    # zh 母版补一块带锚词「排油」；en 同序补一块写成 fat-burning 的邻义
    zh = H.lang_file(work, "zh", kind="regulation")
    H.write_body(zh, H.body_of(zh).rstrip("\n")
                 + "\n\n第九九条\u3000宣称减肥、排毒、排油的食品应当重点抽检。\n")
    en = H.lang_file(work, "en", kind="regulation")
    H.write_body(en, H.body_of(en).rstrip("\n")
                 + "\n\nArticle 99\u3000Foods claiming weight loss, detox and "
                   "fat-burning effects shall be prioritised in sampling.\n")


if __name__ == "__main__":
    sys.exit(H.main([("P150", mutate, "en 排油→fat-burning", "regulation")]))
