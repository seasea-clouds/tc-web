# -*- coding: utf-8 -*-
"""自检：P160 —— title 里并列标准号之间缺本语连词"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def slash(work):
    H.patch_fm(H.lang_file(work, "de"), "title",
               "GB 29921/GB 10136 Grenzwerte für verzehrfertigen Rohfisch")


def dunhao(work):
    H.patch_fm(H.lang_file(work, "ja"), "title",
               "GB 29921、GB 10136 微生物限度")


def plus(work):
    H.patch_fm(H.lang_file(work, "nl"), "title",
               "GB 29921 + GB 10136 grenzen voor rauwe zeevruchten")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P160", slash, "de: GB 29921/GB 10136 斜杠并列"),
        ("P160", dunhao, "ja: GB 29921、GB 10136 顿号并列"),
        ("P160", plus, "nl: GB 29921 + GB 10136 加号并列"),
    ]))
