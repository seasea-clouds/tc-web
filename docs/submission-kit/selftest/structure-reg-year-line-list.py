# -*- coding: utf-8 -*-
"""自检：R35 —— 法规正文单行「YYYY. …」年份起首块"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate_head_year(work):
    # REG298 实证：hu 公告头 `2021. évi **126** számú` 单行成块，被解析成 LIST
    p = H.lang_file(work, "hu", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n2021. évi **126** számú\n")


def mutate_mid_year(work):
    p = H.lang_file(work, "de", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n2021. Jahrgang **126**\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R35", mutate_head_year, "hu 公告头 2021. évi **126** számú", "regulation"),
        ("R35", mutate_mid_year, "de 正文 2021. Jahrgang **126**", "regulation"),
    ]))
