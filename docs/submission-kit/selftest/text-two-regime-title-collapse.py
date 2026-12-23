# -*- coding: utf-8 -*-
"""自检臂：P191 制度双锚 H2 标题压成同词裸重复。

形态 B（自带 main()）：stub 视图直调插件 run()。
断言面：
①正向 bg b04 原错「Регистрация и регистрация」→ 1 条；
②正向 A-07 af「registrasie en registrasie as een stap」→ 1 条；
③负向 bg 修复后「Регистрация и митническа регистрация」→ 0 条；
④负向 es 带海关定语「Registro y registro aduanero」→ 0 条；
⑤负向 ru 异词根「Регистрация и таможенная регистрация」→ 0 条；
⑥射程 母版无双锚 → 0 条；
⑦射程 单语无母版 → 0 条；
⑧射程 块数不齐（错位）→ 0 条。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugin" / "text-two-regime-title-collapse.py",
         _HERE.parent / "plugins" / "text-two-regime-title-collapse.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P191 自检臂定位不到插件（draft plugin/ 与 installed plugins/ 均无）")
_spec = importlib.util.spec_from_file_location("P191_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

ZH_DUAL = "## 注册和备案，各管一段\n\n注册与备案是两套制度。"
ZH_PLAIN = "## 进口商关心的事\n\n讲讲别的。"


class _Art(object):
    parity_on = True
    slug = "stub"

    def __init__(self, langs, bodies):
        self.langs = langs
        self.parsed = langs
        self._b = bodies
        self.master_lang = "zh" if "zh" in bodies else None

    def body(self, lg):
        return self._b.get(lg, "")

    def blocks(self, lg):
        return [b.strip() for b in (self._b.get(lg, "")).split("\n\n") if b.strip()]


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(langs, bodies):
    out = []
    M.run(_View(_Art(langs, bodies)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P191"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %d 条，实得 %d 条" % (desc, want, got))

    bg_bad = "## Регистрация и регистрация, всяка на своя етап\n\nТяло."
    bg_ok = "## Регистрация и митническа регистрация, всяка на своя етап\n\nТяло."
    af_bad = "## Moenie registrasie en registrasie as een stap vermeng nie\n\nBody."
    es_ok = "## Registro y registro aduanero, cada uno con su ambito\n\nCuerpo."
    ru_ok = "## Регистрация и таможенная регистрация, каждая со своей задачей\n\nТело."

    chk("正向 bg 裸重复", len(_hits(["zh", "bg"], {"zh": ZH_DUAL, "bg": bg_bad})), 1)
    chk("正向 af 裸重复", len(_hits(["zh", "af"], {"zh": ZH_DUAL, "af": af_bad})), 1)
    chk("负向 bg 修复后带海关定语", len(_hits(["zh", "bg"], {"zh": ZH_DUAL, "bg": bg_ok})), 0)
    chk("负向 es 带海关定语", len(_hits(["zh", "es"], {"zh": ZH_DUAL, "es": es_ok})), 0)
    chk("负向 ru 异词根", len(_hits(["zh", "ru"], {"zh": ZH_DUAL, "ru": ru_ok})), 0)
    chk("射程 母版无双锚", len(_hits(["zh", "bg"], {"zh": ZH_PLAIN, "bg": bg_bad})), 0)
    chk("射程 单语无母版", len(_hits(["bg"], {"bg": bg_bad})), 0)
    chk("射程 块数不齐", len(_hits(["zh", "bg"], {"zh": ZH_DUAL + "\n\n额外块", "bg": bg_bad})), 0)

    if fails:
        print("FAIL P191 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P191 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
