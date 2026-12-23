# -*- coding: utf-8 -*-
"""自检：P180 —— 注入臂（ru 标题写英文 China，须报红）"""
import importlib.util
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "ru", "insight")
    t = p.read_text(encoding="utf-8")
    t2 = re.sub(r'(?m)^title: ".*"$', 'title: "China — тест"', t, count=1)
    if t2 != t:
        p.write_bytes(t2.encode("utf-8"))


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P180", mutate, "ru 标题写英文 China（须报红）", "insight"),
    ]))


