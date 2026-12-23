# -*- coding: utf-8 -*-
"""自检：P105 —— 非拉丁文字伪词形（拉丁转写→码位映射）与中文词形照抄"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mut_hy(work):
    p = H.lang_file(work, "hy")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nՍա ուղեծույծ և պարդտադիր փաստաթուղթ է։\n")


def mut_ka(work):
    p = H.lang_file(work, "ka")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nეს არის ინსტრუქწია დოკუმენტი.\n")


def mut_hi(work):
    p = H.lang_file(work, "hi")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nयह वज्ज सूची है।\n")


def mut_ja(work):
    p = H.lang_file(work, "ja")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n誤字、多余な文字があってはならない。\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P105", mut_hy, "hy 码位映射伪词 ուղեծույծ/պարդտադիր"),
        ("P105", mut_ka, "ka 码位映射伪词 ინსტრუქწია"),
        ("P105", mut_hi, "hi 巴利伪词 वज्ज"),
        ("P105", mut_ja, "ja 中文词形照抄 多余"),
    ]))
