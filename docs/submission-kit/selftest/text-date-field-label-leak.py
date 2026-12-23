# -*- coding: utf-8 -*-
"""自检臂：P189 `Den:` 字段名残留（P188 补位判据）

断言面：
①正向（摘要）：de `China veröffentlichte am Den: 7. September 2021 …` → 1 条；
②正向（正文，非末块）：body 含 `wurde am Den: 7. September 2021` → 1 条，detail 标「正文」；
②b 末块（落款块）`Den: 7. September 2021` → 放行（与 P188 同规则）；
③负向：合法德/丹/挪日期句 `am 7. September 2021`、`den 7. september 2021` → 0 条；
④负向（交由 P188）：完整字段名 `Dated: 2021-09-07`、`den Dateret: 7.` → 0 条；
⑤负向（存量体例）：`Datum: 2021-09-07`、`Data: 2021`、`Дата: 2021` → 0 条；
⑥负向：`Den:` 后无数字（冠词误用）→ 0 条；
⑦纯函数 scan 计数；⑧多语并报（de 摘要 + 正文各 1，共 1 条 finding）。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "text-date-field-label-leak.py",
         _HERE.parent / "plugin" / "text-date-field-label-leak.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("P189 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("P189_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"

    def __init__(self, fm, body):
        self.langs = list(fm)
        self._fm = fm
        self._b = body

    def fm(self, lg):
        return self._fm.get(lg, {})

    def body(self, lg):
        return self._b.get(lg, "")


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(fm, body):
    out = []
    M.run(_View(_Art(fm, body)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    return [f for f in out if f[0] == "P189"]


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %s，实得 %s" % (desc, want, got))

    # ① de 摘要 am Den:
    chk("①de 摘要 am Den:", len(_hits(
        {"de": {"excerpt": "China veröffentlichte am Den: 7. September 2021 GB 29921-2021."}},
        {})), 1)

    # ② de 正文（非末块；末块是落款块，放行）
    rows = _hits({"de": {"excerpt": "ok"}},
                 {"de": "GB 29921-2021 wurde am Den: 7. September 2021 veröffentlicht.\n\n"
                        "Weitere Hinweise folgen hier.\n\nStand: 7. September 2021"})
    chk("②de 正文 am Den:", len(rows), 1)
    chk("②detail 标正文", ("正文" in rows[0][3]) if rows else False, True)

    # ②b 末块落款「Den: 7. September 2021」放行（REG439 实测：de 落款曾被本条误报）
    chk("②b 末块 Den: 落款不报", len(_hits(
        {"de": {"excerpt": "ok"}},
        {"de": "Erster Block mit Text.\n\nZweiter Block mit Text.\n\nDen: 7. September 2021"})), 0)

    # ③ 合法日期句
    chk("③de am 7. 不报", len(_hits(
        {"de": {"excerpt": "China veröffentlichte am 7. September 2021 GB 29921-2021."}},
        {})), 0)
    chk("③da den 7. 不报", len(_hits(
        {"da": {"excerpt": "Kina offentliggjorde den 7. september 2021 GB 29921-2021."}},
        {})), 0)

    # ④ 完整字段名交 P188
    chk("④Dated: 交 P188", len(_hits(
        {"en": {"excerpt": "ok"}}, {"en": "Issued Dated: 2021-09-07 in Beijing."})), 0)
    chk("④den Dateret: 交 P188", len(_hits(
        {"da": {"excerpt": "Kina udgav den Dateret: 7. september 2021."}}, {})), 0)

    # ⑤ 存量体例不进射程
    chk("⑤Datum/Data/Дата 不报", len(_hits(
        {"de": {"excerpt": "Datum: 2021-09-07"},
         "en": {"excerpt": "Data: 2021"},
         "ru": {"excerpt": "Дата: 2021"}}, {})), 0)

    # ⑥ Den: 后无数字
    chk("⑥Den: 无数字不报", len(_hits(
        {"de": {"excerpt": "Die Norm Den: gilt nicht."}}, {})), 0)

    # ⑦ 纯函数
    chk("⑦scan 计数", len(M.scan("am Den: 7. September, den Den: 7., Den: 2021")), 3)

    # ⑧ 摘要 + 正文同时命中 → 单条 finding 带「共 2 处」
    rows2 = _hits({"de": {"excerpt": "am Den: 7. September 2021"}},
                  {"de": "wurde am Den: 7. September 2021 veröffentlicht\n\nStand: 7. September 2021"})
    chk("⑧两处并一条", len(rows2), 1)
    chk("⑧detail 记共 2 处", ("共 2 处" in rows2[0][3]) if rows2 else False, True)

    if fails:
        print("FAIL P189 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS P189 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())