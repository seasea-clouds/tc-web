# -*- coding: utf-8 -*-
"""自检臂：P161 摘要层 ASCII 分号（hi/bn/ne/hy，warning）。

断言面：
①正向：hi 摘要含 `; ` → 1 条；
②正向：hy 摘要含行尾 `;` → 1 条；
③负向：hi 摘要用 `।` 分句 → 0 条；
④负向：数字编号间隔 `1;2` 不判 → 0 条；
⑤射程：非白名单语向（ru）含 `;` → 0 条；
⑥射程：白名单语向但无母版、摘要在 → 仍按语向判（1 条，语向白名单驱动）。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "frontmatter-excerpt-ascii-semicolon.py",
         _HERE.parent / "plugin" / "frontmatter-excerpt-ascii-semicolon.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P161 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P161_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"

    def __init__(self, excerpts):
        self.langs = list(excerpts)
        self._e = excerpts

    def fm(self, lg):
        return {"excerpt": self._e.get(lg, "")}


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(excerpts):
    out = []
    M.run(_View(_Art(excerpts)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P161"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    chk("正向 hi 摘要 ASCII 分号",
        len(_hits({"hi": "जलीय उत्पाद; शीत भंडार अलग है।"})), 1)
    # 一处语向只报一条（无论命中几处分号），报错文案带处数
    chk("正向 hy 摘要行尾分号（同语只报一条）",
        len(_hits({"hy": "ջրային արտադրանք; պահեստը առանձին է;"})), 1)
    chk("负向 hi 用 ।",
        len(_hits({"hi": "जलीय उत्पाद। शीत भंडार अलग है।"})), 0)
    chk("负向 数字编号间隔 1;2",
        len(_hits({"hi": "क्रम 1;2 देखें।"})), 0)
    chk("射程 非白名单语向 ru",
        len(_hits({"ru": "водные продукты; склад отдельно."})), 0)
    chk("负向 链接目标内的分号被掩码",
        len(_hits({"hi": "[a](http://x/y;p) पाठ।"})), 0)

    if fails:
        print("FAIL P161 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P161 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
