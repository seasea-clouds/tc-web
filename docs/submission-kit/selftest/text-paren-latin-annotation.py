# -*- coding: utf-8 -*-
"""自检：P106 —— 非拉丁语向正文英文括注"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mut_bn(work):
    p = H.lang_file(work, "bn")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nনিবন্ধন (registration) এবং দাখিল (filing) আলাদা।\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P106", mut_bn, "bn 英文括注 (registration)/(filing)"),
    ]))
