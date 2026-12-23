# -*- coding: utf-8 -*-
"""自检臂：P174 白俄前置词 у + ў-词首搭配（be，warning）。

断言面：
①正向：be 正文 «У ўзроўні…»（D-23 实测形状）→ 1 条；
②正向：be 正文同语多处（у ў ×2）→ 仍只 1 条，文案带处数；
③负向：be 已按正字法改 «ва ўзроўні» → 0 条；
④负向：词内 у（працую）后接 ў-词 → 0 条（左侧须为非字母）；
⑤射程：非 be 语向含同形 → 0 条；
⑥正向：be frontmatter（excerpt）命中 → 1 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "language-be-prep-u-orthography.py",
         _HERE.parent / "plugin" / "language-be-prep-u-orthography.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P174 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P174_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"

    def __init__(self, parsed):
        self.parsed = parsed


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(parsed):
    out = []
    M.run(_View(_Art(parsed)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P174"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want, contains=None):
        nonlocal fails, total
        total += 1
        n = len(got)
        bad = (n != want) or (contains and not any(
            contains in f[3] for f in got))
        if bad:
            fails += 1
            print("  FAIL %s：期望 %d 条%s，实得 %d 条 %s"
                  % (desc, want, ("含「%s」" % contains) if contains else "",
                     n, got))

    chk("① 正向 D-23 实测形状 «У ўзроўні»",
        _hits({"be": (None, "У ўзроўні II знаходзяцца сырыя скуры.")}), 1,
        contains="1 处")
    chk("② 同语多处只报一条且带处数",
        _hits({"be": (None, "у ўзроўні I 与 у ўласным выпадку 并见。")}), 1,
        contains="2 处")
    chk("③ 负向 已改 «ва ўзроўні»",
        _hits({"be": (None, "Да ўзроўню II адносяцца сырыя скуры іншых жывёл.")}), 0)
    chk("④ 负向 词内 у 后接 ў 词（左侧是字母）",
        _hits({"be": (None, "Мы працуем з улікам ўсіх патрабаванняў.")}), 0)
    chk("⑤ 射程 非 be 语向",
        _hits({"ru": (None, "У ўзроўні II знаходзяцца сырыя скуры.")}), 0)
    chk("⑥ 正向 frontmatter excerpt 命中",
        _hits({"be": ({"title": "Умовы", "excerpt": "Разглядаем У ўзроўні II."},
                      "")}), 1)

    if fails:
        print("FAIL P174 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P174 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
