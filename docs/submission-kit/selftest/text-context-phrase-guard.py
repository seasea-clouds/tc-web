# -*- coding: utf-8 -*-
"""自检：P98 —— 上下文触发短语禁用形（产品清单 / 国名限定层）

REG232 回流：reg-context-wrong 用途已按 30 语登记产品清单错形，国名限定层
另有 ur 正则。两条注入臂分别验证「母版同序块有触发词时，译语错形被拦」
和「国名丢人民限定层被拦」；缺任一臂，词表被清空都会静默通过。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def product(work):
    # 母版块出现「电动砂轮机」→ af 同序块的 slypwiele（磨轮）必须报红
    p = H.lang_file(work, "zh", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n本公告适用于电动砂轮机。\n")
    q = H.lang_file(work, "ca", "regulation")
    H.write_body(q, H.body_of(q).rstrip("\n")
                 + "\n\nAquest anunci s'aplica a rectificadores elèctrics.\n")


def country(work):
    p = H.lang_file(work, "zh", "regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n中华人民共和国海关总署。\n")
    q = H.lang_file(work, "ur", "regulation")
    H.write_body(q, H.body_of(q).rstrip("\n")
                 + "\n\nجمہوریہ چین کی جنرل ایڈمنسٹریشن آف کسٹمز۔\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P98", product, "ca 产品清单 rectificadores elèctrics", "regulation"),
        ("P98", country, "ur 国名丢「人民」", "regulation"),
    ]))
