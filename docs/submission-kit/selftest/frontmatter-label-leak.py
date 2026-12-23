# -*- coding: utf-8 -*-
"""自检：F13 —— 题录标签泄漏"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # 复现 REG323：摘要值以 EXCERPT: 标签开头（重复标签未剥）
    H.patch_fm(H.lang_file(work, "fr"), "excerpt",
               "EXCERPT: " + "规范召回等级与时限的合规说明。")


if __name__ == "__main__":
    raise SystemExit(H.main([("F13", mutate, "fr 的 excerpt 以 EXCERPT: 标签开头")]))
