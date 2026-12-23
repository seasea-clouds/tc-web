# -*- coding: utf-8 -*-
"""自检：L08 —— references 标题停留英文 / en 照抄中文 / 非 en 含 CJK"""
import sys, re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    """原案：fr references 复制 en 块 → 「与英文相同」。"""
    en, fr = H.lang_file(work, "en"), H.lang_file(work, "fr")
    H.copy_fm_block(fr, "references", en)


def mutate_en_cjk(work):
    """v2①：en references 首条标题改成中文 → 「en 未翻译」。"""
    en = H.lang_file(work, "en")
    s = Path(en).read_text(encoding="utf-8")
    s2, n = re.subn(r'(?m)^(\s*- title: ).*$', r'\1"进口食品境外生产企业注册规定"', s, count=1)
    if not n:
        raise RuntimeError("en references title 未找到")
    H.write_text(en, s2)


def mutate_fr_cjk(work):
    """v2②：fr references 首条标题改成中文 → 「非 en 含 CJK」。"""
    fr = H.lang_file(work, "fr")
    s = Path(fr).read_text(encoding="utf-8")
    s2, n = re.subn(r'(?m)^(\s*- title: ).*$', r'\1"进口食品境外生产企业注册规定"', s, count=1)
    if not n:
        raise RuntimeError("fr references title 未找到")
    H.write_text(fr, s2)


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("L08", mutate, "fr references 复制 en 块"),
        ("L08", mutate_en_cjk, "en references 首条改中文"),
        ("L08", mutate_fr_cjk, "fr references 首条改中文"),
    ]))
