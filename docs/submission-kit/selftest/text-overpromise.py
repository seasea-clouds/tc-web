# -*- coding: utf-8 -*-
"""自检：R06 —— 正文不得出现过度承诺（寄样安排 / 保证 / 时限）

REG311 回流后新增两件事：
  * 官方原文区（marker 之后）的法定时限不再当承诺判 → 用行为断言锁住豁免边界；
  * 解读区与 insight 全篇仍在射程 → 两条注入臂必须报红，防止豁免写宽。

REG321 回流：裸 `guarantee` 误伤法律术语「保函」。promise|* 的正则已收窄为
负向后顾 `(?<!of )(?<!bank )`，下方纯函数断言锁住两侧边界——承诺语境仍报红、
保函语境 0 命中；词表改动会被这组断言当场抓住。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402

MARKER = "<!-- original -->"


def _load_plugin():
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "text-overpromise.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "text-overpromise.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "text-overpromise.py")
    sp = importlib.util.spec_from_file_location("r06_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _insert_intro(work, lang, para):
    """把段落插到法规解读区末尾（marker 之前）。"""
    p = H.lang_file(work, lang, kind="regulation")
    body = H.body_of(p)
    i = body.find(MARKER)
    if i < 0:
        raise RuntimeError("官方尺法规正文没有 marker：%s" % p)
    H.write_body(p, body[:i] + para + "\n\n" + body[i:])


def mutate_intro_promise(work):
    # 解读区（我方自写文案）出现「我方保证」——必须照旧报红。
    _insert_intro(work, "zh", "我方保证审查一次通过，未通过全额退款。")


def mutate_insight_24h(work):
    # insight 没有官方区，`within 24 hours` 的时限承诺整篇都在射程。
    p = H.lang_file(work, "en", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nWe will arrange sample shipping within 24 hours.\n")


def _assert_guarantee_boundary():
    """promise|* 的 guarantee 正则：保函语境豁免、承诺语境仍报（REG321）。"""
    m = _load_plugin()
    from core import db
    from core.model import Context

    pv = db.current_policy(kit_dir=str(Path(__file__).resolve().parents[1]))
    ctx = Context(kit_dir=str(Path(__file__).resolve().parents[1]),
                  policy=pv, lexicons=pv.lexicons)
    v = type("V", (), {"ctx": ctx})()
    table = m.phrase_block(v, "promise")
    flat = []
    for _lg, rows in (table or {}).items():
        for form, meta in rows:
            if "guarantee" in form:
                flat.append((form, meta))
    if not flat:
        raise SystemExit("R06 promise 词表缺 guarantee 规则（保函边界无从校验）")
    pats = [(form, {"mode": "regex"}) for form, _meta in flat]

    should_hit = [
        "we guarantee approval", "guaranteed results",
        "100% guaranteed", "the guarantee of quality", "guarantees compliance",
    ]
    should_miss = [
        "letter of guarantee from the department", "bank guarantee issued",
        "against a letter of guarantee",
    ]
    fails = 0
    for text in should_hit:
        if m.first_hit(pats, text, -1) is None:
            print("  FAIL R06 承诺语境漏报：%r" % text)
            fails += 1
    for text in should_miss:
        if m.first_hit(pats, text, -1) is not None:
            print("  FAIL R06 保函语境误报：%r" % text)
            fails += 1
    if fails:
        raise SystemExit("R06 guarantee 边界断言 FAIL %d" % fails)
    print("R06 guarantee 边界断言 %d/%d PASS"
          % (len(should_hit) + len(should_miss),
             len(should_hit) + len(should_miss)))


def _assert_official_zone():
    """官方区豁免边界：只豁免 marker 之后，解读区与 insight 不豁免。"""
    m = _load_plugin()

    class Art(object):
        def __init__(self, kind):
            self.kind = kind

    pats = [(r"(?is)\bwithin\s*24\s*hours\b", {"mode": "regex"})]
    intro = "We will reply within 24 hours.\n\n"
    law = ("\n\n第八条 境内生产经营者应当在 24 小时内启动召回。"
           "The operator shall initiate a recall within 24 hours.\n")
    body_intro = intro + MARKER + law
    body_official = "前言。\n" + MARKER + law
    cut = m.official_cut(Art("regulation"), body_official)
    if cut != body_official.find(MARKER):
        raise SystemExit("R06 official_cut 未定位 marker：%r" % cut)
    if m.official_cut(Art("insight"), body_official) != -1:
        raise SystemExit("R06 insight 不应有官方区")
    # REG346（第 5 批）：法规解读段的 within 24 hours 是法定时限复述，豁免；
    # insight 全篇同一形态照判（营销时限承诺）。
    if m.first_hit(pats, body_intro,
                   m.official_cut(Art("regulation"), body_intro),
                   m._statutory_spans(body_intro.split(MARKER)[0])) is not None:
        raise SystemExit("R06 法规解读段法定时限仍被当承诺报")
    if m.first_hit(pats, body_intro, -1) is None:
        raise SystemExit("R06 insight 全篇时限承诺漏报（防线被削弱）")
    if m.first_hit(pats, body_official, cut) is not None:
        raise SystemExit("R06 官方区法定时限仍被当承诺报")
    if m.first_hit(pats, body_official, -1) is None:
        raise SystemExit("R06 无 marker 时未全篇判（防线被削弱）")
    # 解读区非时限承诺（保证/寄样）不豁免：豁免正则只匹配数字+时间单位
    intro2 = "我方保证审查一次通过。We guarantee approval.\n\n"
    pats_g = [(r"(?i)\bguarantee\b", {"mode": "regex"})]
    if m.first_hit(pats_g, intro2 + MARKER + law,
                   m.official_cut(Art("regulation"), intro2 + MARKER + law),
                   m._statutory_spans(intro2)) is None:
        raise SystemExit("R06 解读区保证类承诺被误豁免")
    print("R06 官方区/法定时限豁免断言 7/7 PASS")


if __name__ == "__main__":
    _assert_guarantee_boundary()
    _assert_official_zone()
    raise SystemExit(H.main([
        ("R06", mutate_intro_promise, "解读区「我方保证」仍报承诺", "regulation"),
        ("R06", mutate_insight_24h, "insight within 24 hours 时限承诺报红", "insight"),
    ]))
