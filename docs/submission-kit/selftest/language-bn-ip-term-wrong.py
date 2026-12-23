# -*- coding: utf-8 -*-
"""自检：P195 —— bn 把知识产权写成 বুদ্ধিজীবী সম্পদ（须报 warning）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    bn = H.lang_file(work, "bn")
    H.write_body(bn, H.body_of(bn) + "\n\nবুদ্ধিজীবী সম্পদ সুরক্ষা।\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P195", mutate, "bn 正文写入 বুদ্ধিজীবী সম্পদ（须报 warning）", "insight"),
    ]))