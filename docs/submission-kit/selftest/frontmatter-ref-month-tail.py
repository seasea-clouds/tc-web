# -*- coding: utf-8 -*-
"""自检：F15 —— references title 生效日期后的孤立「月 X」冗余尾注"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    p = H.lang_file(work, "fr")
    s = p.read_text(encoding="utf-8")
    lines = s.split("\n")
    hit = False
    for i, line in enumerate(lines):
        if "- title:" in line and "https://" not in line:
            # 第一条 reference title 行，在闭合引号前注入缺陷
            j = line.rstrip().rfind('"')
            if j > 0 and line.rstrip().endswith('"'):
                lines[i] = line.rstrip()[:j] + " (effective June 1, 2026, month 6)" + '"'
                hit = True
                break
    if not hit:
        raise RuntimeError("自检注入失败：找不到 fr references title 行")
    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("F15", mutate, "fr references 第1条注入「, month 6」冗余月份尾注")]))
