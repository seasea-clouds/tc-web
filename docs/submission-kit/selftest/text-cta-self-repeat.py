# -*- coding: utf-8 -*-
"""自检：P123 —— CTA 链接文字字面重复（注入报红 / 还原归零）。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(KIT, "selftest"))

import _harness as H  # noqa: E402


def _dup(lang, old):
    def mutate(work):
        p = H.lang_file(work, lang)
        body = H.body_of(p)
        assert old in body, "%s 官方尺找不到 CTA 链接：%s" % (lang, old)
        new = old + old[1:old.index("]")]  # [label](url)label
        H.write_body(p, body.replace(old, new, 1))
    return mutate


CASES = [
    ("P123", _dup("ja", "[お問い合わせ](/ja/packages/)"),
     "ja CTA 链接文字与前文逐字重复"),
    ("P123", _dup("en", "[Contact us](/en/packages/)"),
     "en CTA 链接文字与前文逐字重复"),
]

if __name__ == "__main__":
    raise SystemExit(H.main(CASES))
