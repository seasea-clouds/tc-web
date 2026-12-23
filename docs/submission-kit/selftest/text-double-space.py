# -*- coding: utf-8 -*-
"""自检：P07 —— 连续空格来自复制粘贴或表格对齐，渲染时被折叠但会污染 diff 与检索。

B-08 回流回归臂：在正文里先注入一行图片标记、再在**标记之后**注入典型缺陷，
断言该规则报红且「第 N 行」按原文精确（旧实现把标记折叠成单字符占位，bare
偏移回查 body 行号会前漂）。另在标记之前注入一处对照缺陷，两处行号都必须
精确；还原后归零。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P07"
DESC = "连续空格来自复制粘贴或表格对齐，渲染时被折叠但会污染 diff 与检索。"
LANG = "fr"
# 对照缺陷（图片标记之前）与回归缺陷（图片标记之后）
DEFECT_A = 'Control line with double  space here.'
DEFECT_B = 'Cette ligne contient deux  espaces consecutifs.'


def main():
    dest, work = H._copy_fixture("insight")
    ok = True
    why = []
    try:
        snap = H._snapshot(work)
        p = H.lang_file(work, LANG)
        slug = p.stem
        body = H.body_of(p).rstrip("\n")
        add = ("\n\n" + DEFECT_A + "\n\n"
               "![Alt de test](/images/insights/%s/cover.webp)\n\n"
               "Paragraphe de remplissage un.\n\n"
               "Paragraphe de remplissage deux.\n\n"
               + DEFECT_B + "\n") % slug
        H.write_body(p, body + "\n" + add)
        from core.textutil import _line_of
        import core.frontmatter as _fm
        # 期望行号必须用插件同一口径：parse_frontmatter 的 body 保留
        # 收尾 --- 之后的空行（H.body_of 会吞掉它，导致恒差 1 行）。
        _raw = p.read_text(encoding="utf-8")
        nb = _fm.parse_frontmatter(_raw)[1]
        want_a = _line_of(nb, nb.index(DEFECT_A))
        want_b = _line_of(nb, nb.index(DEFECT_B))
        red = H._rules_hit(work, RULE)
        if not red:
            ok = False
            why.append("注入后未报红")
        else:
            got = set()
            for f in red:
                got |= set(int(x) for x in re.findall(r"第 (\d+) 行", f.detail))
            if want_a not in got or want_b not in got:
                ok = False
                why.append("行号漂移：期望 %d/%d，实报 %s"
                           % (want_a, want_b, sorted(got)))
        H._restore(work, snap)
        green = H._rules_hit(work, RULE)
        if green:
            ok = False
            why.append("还原后未归零（基线已红 %d 条）" % len(green))
    except Exception as exc:                               # noqa: BLE001
        ok = False
        why.append("运行异常 %s: %s" % (type(exc).__name__, exc))
    finally:
        H._archive(dest)
    print("  %-4s %s %s" % ("OK" if ok else "FAIL", RULE,
                            "" if ok else "；".join(why)))
    return 0 if ok else 1


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
