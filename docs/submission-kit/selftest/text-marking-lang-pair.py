# -*- coding: utf-8 -*-
"""自检：P139 —— 官方全文语言标注块「中文」词形不得被本语自称替换

正向：zh 官方块含「中文或英文」，he 写本语自称 בעברית → error（REG355/189 同型）。
负向 3 例：中文词形在场 / 双词全缺（良性压缩）/ 触发串在解读段（marker 前）。
另有消息内容断言。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

MARK = "<!-- original -->"
ZH_TRIG = "本产品应以中文或英文标注声明信息。"
HE_BAD = "יש לסמן בעברית או באנגלית את ההצהרה."
HE_GOOD = "יש לסמן בסינית או באנגלית את ההצהרה."
HE_COMPRESS = "יש לסמן את ההצהרה על האריזה."


def _append_reg(work, lang, para):
    p = H.lang_file(work, lang, kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n" + para)


def _insert_before_marker(work, lang, para):
    # 在解读段（marker 前）插入，验证触发串不在官方块时不报
    p = H.lang_file(work, lang, kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, head.strip() + "\n\n" + para + "\n\n" + MARK + tail)


def mutate_he(work):
    # REG355/REG189 同型：he 把「中文」写成译者本语名 → error
    _append_reg(work, "zh", ZH_TRIG)
    _append_reg(work, "he", HE_BAD)


def _assert_negatives():
    # 负向 1：本语「中文」词形在场 → 不报
    dest, work = H._copy_fixture("regulation")
    try:
        _append_reg(work, "zh", ZH_TRIG)
        _append_reg(work, "he", HE_GOOD)
        if H._rules_hit(work, "P139"):
            raise SystemExit("P139 负向 1 误报（中文词形在场）")
    finally:
        H._archive(dest)
    # 负向 2：双词全缺＝良性压缩（mango b43 类先例）→ 不报
    dest, work = H._copy_fixture("regulation")
    try:
        _append_reg(work, "zh", ZH_TRIG)
        _append_reg(work, "he", HE_COMPRESS)
        if H._rules_hit(work, "P139"):
            raise SystemExit("P139 负向 2 误报（良性压缩）")
    finally:
        H._archive(dest)
    # 负向 3：触发串在解读段（marker 前）→ 不报
    dest, work = H._copy_fixture("regulation")
    try:
        _insert_before_marker(work, "zh", ZH_TRIG)
        _insert_before_marker(work, "he", HE_BAD)
        if H._rules_hit(work, "P139"):
            raise SystemExit("P139 负向 3 误报（触发串在解读段）")
    finally:
        H._archive(dest)
    print("P139 负向断言 3/3 PASS")


def _assert_message():
    dest, work = H._copy_fixture("regulation")
    try:
        mutate_he(work)
        hits = H._rules_hit(work, "P139")
        if not hits:
            raise SystemExit("P139 消息臂未报红")
        d = hits[0].detail
        for kw in ("עברית", "中文"):
            if kw not in d:
                raise SystemExit("P139 消息缺关键词 %r: %s" % (kw, d))
    finally:
        H._archive(dest)
    print("P139 消息内容断言 PASS")


if __name__ == "__main__":
    _assert_negatives()
    _assert_message()
    raise SystemExit(H.main([
        ("P139", mutate_he, "he 语言标注写本语自称 בעברית", "regulation"),
    ]))
