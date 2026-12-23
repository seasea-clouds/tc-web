# -*- coding: utf-8 -*-
"""自检臂：F17 v2（事实锚 warning / 次要数字 info）

断言面：
①事实锚升 warning：母版摘要「等17项食品安全国家标准…自2021年11月22日实施…
  替代2013版」，译语摘要只留 2021/22 而缺 17 与 2013 → warning 命中 ≤2 条、
  且 17 与 2013 都在 warning 详情的数字列表里；
②负向：译语摘要含 17 与 2013 → 0 条；
③次要数字仍是 info：母版摘要带条号「第43号」、译语摘要缺 43 → info 1 条、
  warning 0 条；
④射程：译语正文也没有 17 → 不报（整段漏译不归本条）；
⑤射程：无 zh 语向 → 0 条；
⑥日期成分（11月/22日）不进锚：母版摘要含「11月22日」而译语摘要只写月份名，
  → 不因 11 缺数字而报 warning；
⑦纯函数 fact_anchors：`等17项…12个月…2021年` → {17, 12, 2021}。
"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_CAND = [_HERE.parent / "plugins" / "frontmatter-excerpt-fact-parity.py",
         _HERE.parent / "plugin" / "frontmatter-excerpt-fact-parity.py"]
_PLUG = next((p for p in _CAND if p.exists()), None)
if _PLUG is None:
    raise SystemExit("F17 自检臂定位不到插件（installed plugins/ 与 draft plugin/ 均无）")
_spec = importlib.util.spec_from_file_location("F17_v2_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art(object):
    slug = "stub"

    def __init__(self, excerpts, bodies):
        self.langs = list(excerpts)
        self._e = excerpts
        self._b = bodies

    def fm(self, lg):
        return {"excerpt": self._e.get(lg, "")}

    def body(self, lg):
        return self._b.get(lg, "")


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(excerpts, bodies, sev=None):
    out = []
    M.run(_View(_Art(excerpts, bodies)),
          lambda r, s, slug, d: out.append((r, s, slug, d)))
    rows = [f for f in out if f[0] == "F17"]
    if sev:
        rows = [f for f in rows if f[1] == sev]
    return rows


def main():
    fails, total = 0, 0

    def chk(desc, got, want):
        nonlocal fails, total
        total += 1
        if got != want:
            fails += 1
            print("  FAIL %s：期望 %s，实得 %s" % (desc, want, got))

    zh_ex = ("国家卫健委2021年9月7日发布GB 29921-2021等17项食品安全国家标准，"
             "自2021年11月22日实施，替代2013版。")
    zh_body = zh_ex
    en_body = ("China issued GB 29921-2021 among 17 standards on 7 September 2021, "
               "effective 22 November 2021, replacing the 2013 edition.")

    # ① 事实锚升 warning
    hard = _hits({"zh": zh_ex, "en": "China issued it on 7 September 2021, effective 22 November 2021."},
                 {"zh": zh_body, "en": en_body}, "warning")
    chk("①事实锚 warning 条数", len(hard), 1)
    chk("①warning 详情含 17", "17" in hard[0][3], True)
    chk("①warning 详情含 2013", "2013" in hard[0][3], True)

    # ② 负向
    chk("②摘要齐全无 finding",
        len(_hits({"zh": zh_ex, "en": en_body}, {"zh": zh_body, "en": en_body})), 0)

    # ③ 次要数字仍 info（条号 43、日期成分 6 都不是事实锚）
    zh2 = "海关总署公告2026年第43号自2026年6月1日起实施。"
    info = _hits({"zh": zh2, "en": "It takes effect on 1 June 2026."},
                 {"zh": zh2, "en": "Announcement 43 takes effect on 1 June 2026 (2026-6-1)."},
                 "info")
    warn = _hits({"zh": zh2, "en": "It takes effect on 1 June 2026."},
                 {"zh": zh2, "en": "Announcement 43 takes effect on 1 June 2026 (2026-6-1)."},
                 "warning")
    chk("③条号/日期成分缺 → info 1 条", len(info), 1)
    chk("③条号/日期成分缺 → warning 0 条", len(warn), 0)

    # ④ 射程：正文也没有 17
    chk("④正文无 17 不报",
        len(_hits({"zh": zh_ex, "en": "It applies from 22 November 2021."},
                  {"zh": zh_body, "en": "It applies from 22 November 2021."})), 0)

    # ⑤ 无 zh
    chk("⑤无 zh 语向不报",
        len(_hits({"en": en_body}, {"en": en_body})), 0)

    # ⑥ 日期成分不进锚
    zh3 = "自2021年11月22日实施。"
    chk("⑥缺 11 不报 warning",
        len(_hits({"zh": zh3, "en": "Applies from 22 November 2021."},
                  {"zh": zh3, "en": "Applies from 22 November 2021, 2021-11-22."},
                  "warning")), 0)

    # ⑦ 纯函数
    chk("⑦fact_anchors", M.fact_anchors("等17项…12个月…2021年…替代2013版"),
        {"17", "12", "2021", "2013"})

    if fails:
        print("FAIL F17 v2 自检 %d/%d 条断言未过" % (fails, total))
        return 1
    print("PASS F17 v2 自检 %d 条断言" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())