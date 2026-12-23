# -*- coding: utf-8 -*-
"""自检：P166 —— 开篇解读超预算 / 单块增写"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H

MARK = "<!-- original -->"
FILL = ("Bo sung giai thich thu tuc va boi canh van hanh cho co quan dia phuong. " * 15)
JFILL = "手続の背景と運用の詳細を補足する説明。" * 20


def _pad(lang, filler):
    def go(work):
        p = H.lang_file(work, lang, kind="regulation")
        body = H.body_of(p)
        paras = [x for x in body.split("\n\n") if x.strip()]
        hit = 0
        for i, para in enumerate(paras):
            s = para.strip()
            if s.startswith(MARK) or s.startswith("---"):
                continue
            paras[i] = s + " " + filler
            hit += 1
            if hit >= 3:
                break
        if hit == 0:
            raise RuntimeError("no block injected: %s" % p)
        H.write_body(p, "\n\n".join(paras) + "\n")
    return go


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P166", _pad("de", FILL), "de: interpretation padded beyond budget", "regulation"),
        ("P166", _pad("ja", JFILL), "ja: interpretation padded beyond budget", "regulation"),
        ("P166", _pad("ar", FILL), "ar: interpretation padded beyond budget", "regulation"),
    ]))