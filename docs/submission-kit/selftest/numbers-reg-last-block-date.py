# -*- coding: utf-8 -*-
"""自检：P118 —— 法规落款日期块写成 ASCII 分隔纯数字日期"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

MARK = "<!-- original -->"


def mutate_sr(work):
    # REG341 实证：sr 落款写成纯数字日期 2026-11-20（标签+月份名是放行变通）
    p = H.lang_file(work, "sr", kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, head.strip() + "\n\n" + MARK + tail.rstrip("\n")
                 + "\n\n2026-11-20\n")


def mutate_en(work):
    # en 日/月/年点分隔形 20.11.2026
    p = H.lang_file(work, "en", kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, head.strip() + "\n\n" + MARK + tail.rstrip("\n")
                 + "\n\n20.11.2026\n")


def _append_last(work, lang, para):
    # 在官方全文末尾追加落款块（成为新的最后一块）
    p = H.lang_file(work, lang, kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, head.strip() + "\n\n" + MARK + tail.rstrip("\n")
                 + "\n\n" + para + "\n")


def mutate_de_month_wrong(work):
    # FEEDBACK 2026-12 回流 v2.1：落款月名须与 published_at 月份一致。
    # 夹具 published_at=2026-01-15；de 落款写成 2 月（Februar）→ error。
    _append_last(work, "de", "Datum: 15. Februar 2026")


def mutate_de_month_ok(work):
    # 负向：de 落款月名与 published_at 一致（1 月 Januar）→ 不报。
    _append_last(work, "de", "Datum: 15. Januar 2026")


def mutate_de_effective_clause(work):
    # 负向：施行日期条款（多词，非落款形状）不进月名检查射程。
    _append_last(work, "de", "Diese Bekanntmachung tritt am 15. Februar 2026 in Kraft.")


def _assert_p118_month():
    """月名一致性正例消息断言 + 负向两例（月名一致 / 施行条款）。"""
    dest, work = H._copy_fixture("regulation")
    try:
        mutate_de_month_wrong(work)
        hits = H._rules_hit(work, "P118")
        if not hits:
            raise SystemExit("P118 月名不一致臂未报红")
        d = hits[0].detail
        for kw in ("Februar", "published_at", "2026-01-15"):
            if kw not in d:
                raise SystemExit("P118 消息缺关键词 %r: %s" % (kw, d))
    finally:
        H._archive(dest)
    dest, work = H._copy_fixture("regulation")
    try:
        mutate_de_month_ok(work)
        if H._rules_hit(work, "P118"):
            raise SystemExit("P118 负向误报：月名与 published_at 一致仍报红")
    finally:
        H._archive(dest)
    dest, work = H._copy_fixture("regulation")
    try:
        mutate_de_effective_clause(work)
        if H._rules_hit(work, "P118"):
            raise SystemExit("P118 负向误报：施行日期条款被当落款")
    finally:
        H._archive(dest)
    print("P118 月名一致性断言 正向 1 + 负向 2 PASS")


if __name__ == "__main__":
    _assert_p118_month()
    raise SystemExit(H.main([
        ("P118", mutate_sr, "sr 落款纯数字日期 2026-11-20", "regulation"),
        ("P118", mutate_en, "en 落款点分隔纯数字日期 20.11.2026", "regulation"),
        ("P118", mutate_de_month_wrong, "de 落款月名 2 月 ≠ published_at 1 月",
         "regulation"),
    ]))
