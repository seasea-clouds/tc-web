# -*- coding: utf-8 -*-
"""自检：P181 —— 公告「等 N 项」与正文「其余 M 项」总数互证（warning）

注入 zh 题名「等 50 项」＋正文「其余 48 项」，必须报红；还原后归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H  # noqa: E402


def mutate(work):
    p = H.lang_file(work, "zh", kind="regulation")
    H.patch_fm(p, "title", "关于发布食品安全国家标准等 50 项标准和 9 项修改单的公告")
    body = H.body_of(p).rstrip("\n")
    bl = [b for b in body.split("\n\n") if b.strip()]
    bl.append("其余 48 项标准的编号和名称见公告原文。")
    H.write_body(p, "\n\n".join(bl) + "\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("P181", mutate, "zh 题 50 项/正文其余 48 项", "regulation")]))
