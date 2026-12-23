# -*- coding: utf-8 -*-
"""自检：I10 —— 正文引用的图片在包内不存在

两个臂：
  red  —— 把 zh 正文里一处图片引用改成包内不存在的文件名，I10 必须报红；
  green—— 还原后归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    art = H.article_root(work, "insight")
    zh = next((art / "content" / "zh").glob("*.mdx"))
    s = zh.read_text(encoding="utf-8")
    import re as _re
    # 找到第一处 /images/insights/<slug>/xxx.webp 引用，把文件名改成 ghost.webp
    m = _re.search(r"(\(/images/insights/[\w\-]+/)([\w.\-]+\.webp)(\))", s)
    if not m:
        raise RuntimeError("官方尺正文没有图片引用可注入")
    (zh).write_text(s[:m.start(2)] + "ghost-shot.webp" + s[m.end(2):],
                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("I10", mutate, "引用包内不存在的图片文件")]))
