# -*- coding: utf-8 -*-
"""自检：P163 —— 设问式标题被降级成计数问句"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    zh = H.lang_file(work, "zh", kind="insight")
    H.write_body(zh, H.body_of(zh).rstrip("\n")
                 + "\n\n## 名单覆盖哪些国家，出处哪一年\n\n正文占位。\n")
    fr = H.lang_file(work, "fr", kind="insight")
    H.write_body(fr, H.body_of(fr).rstrip("\n")
                 + "\n\n## Combien de pays la liste couvre-t-elle\n\nTexte de remplissage.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("P163", mutate, "fr 设问标题降级为计数", "insight")]))
