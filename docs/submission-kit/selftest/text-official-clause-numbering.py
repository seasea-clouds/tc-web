# -*- coding: utf-8 -*-
"""自检：P162 —— 官方条号被写成块首阿拉伯序号"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

MARK = "<!-- original -->"


def _ordinalize(lang, num="1."):
    """把该语正文里第一段非锚点段落改成块首 `1. ...`。"""
    def go(work):
        p = H.lang_file(work, lang)
        body = H.body_of(p)
        paras = [x for x in body.split("\n\n") if x.strip()]
        for i, para in enumerate(paras):
            s = para.strip()
            if s.startswith(MARK) or s.startswith("---"):
                continue
            paras[i] = "%s %s" % (num, s)
            break
        else:
            raise RuntimeError("找不到可注入的段落：%s" % p)
        H.write_body(p, "\n\n".join(paras) + "\n")
    return go


def _paren(work):
    """反例臂：块首用半角 `(1)` 序号（母版同形），不该报红。"""
    p = H.lang_file(work, "fr")
    body = H.body_of(p)
    paras = [x for x in body.split("\n\n") if x.strip()]
    for i, para in enumerate(paras):
        s = para.strip()
        if s.startswith(MARK) or s.startswith("---"):
            continue
        paras[i] = "(1) %s" % s
        break
    H.write_body(p, "\n\n".join(paras) + "\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P162", _ordinalize("de"), "de: 段首写成 1."),
        ("P162", _ordinalize("ja", "2)"), "ja: 段首写成 2)"),
        ("P162", _ordinalize("ar", "3、"), "ar: 段首写成 3、"),
    ]))
