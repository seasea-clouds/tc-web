# -*- coding: utf-8 -*-
"""自检：P186 —— 「续展」触发块内的续展语义错配形

G-06 回流：`renewal-block-wrong` 用途已按 9 语登记（af/ar/el/he/hy/ja/sw/tr/ur）。
两条注入臂验证「母版同序块含『续展』时，译语同序块的里程碑/流程词被拦」：
ja 的 節目（里程碑）与 el 的 ορόσημο；缺任一臂，词表被清空都会静默通过。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def ja_milestone(work):
    p = H.lang_file(work, "zh", "insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n续展节点仍是原来那一个。\n")
    q = H.lang_file(work, "ja", "insight")
    H.write_body(q, H.body_of(q).rstrip("\n")
                 + "\n\n更新の節目は元のままです。\n")


def el_milestone(work):
    p = H.lang_file(work, "zh", "insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n续展手续与原注册一并办。\n")
    q = H.lang_file(work, "el", "insight")
    H.write_body(q, H.body_of(q).rstrip("\n")
                 + "\n\nΤο ορόσημο ανανέωσης παραμένει το ίδιο.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P186", ja_milestone, "ja 续展节点译成節目", "insight"),
        ("P186", el_milestone, "el 续展节点译成ορόσημο", "insight"),
    ]))