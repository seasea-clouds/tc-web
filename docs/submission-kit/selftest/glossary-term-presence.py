# -*- coding: utf-8 -*-
"""自检：S08 —— 块级术语契约（锚定块缺 require 词形）

夹具自带一条隔离契约（shared: False），不读共享库：共享库的契约按篇/
语向绑定，官方尺上没有对应锚点，臂在共享库上既构造不出来、也不该为了自检去
改线上契约。

REG315 回流：线上契约 `body:reg296-filing-not-deposit` 的 pt.forbid 补入了
屈折族 `arquivador/arquivado`，R29 judge-forms 也补了注册/备案施事词干。
下方纯函数断言直接读库核验这些行的存在与命中能力——隔离契约测不到线上数据，
但数据缺口正是本次缺陷的根源，必须在自检层锁住。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

GL = {
    "version": "selftest",
    "terms": [{
        "id": "selftest-block",
        "zh": "决定食品能否顺利清关",
        "shared": False,
        "require": {"fr": ["passe la douane"]},
    }],
}


def _assert_reg315_data():
    """REG315 落库数据的存在性与报红能力（S08 pt 屈折族 + R29 词干）。"""
    import sqlite3
    root = Path(__file__).resolve().parents[1]
    con = sqlite3.connect(str(root / "data" / "glossary.db"))
    try:
        pt_forbid = {r[0] for r in con.execute(
            "SELECT value FROM forms WHERE term_id=? AND assertion='forbid' "
            "AND lang='pt'", ("body:reg296-filing-not-deposit",))}
        for form in ("arquivador", "arquivado"):
            if form not in pt_forbid:
                raise SystemExit("S08 reg296-filing-not-deposit 缺 pt.forbid %r" % form)

        def stems(rule, role):
            return [r[0] for r in con.execute(
                "SELECT value FROM lexicons WHERE id='judge-forms' AND key=?",
                ("R29|%s|%s" % (role, rule),))]

        checks = [
            ("pt", "registration", "registo",
             "O registo foi aprovado pela autoridade."),
            ("pt", "filing", "notific",
             "A notificação foi enviada ao organismo."),
            ("en", "registration", "registrant",
             "The registrant shall submit the application."),
            ("en", "filing", "filer",
             "The filer shall notify the authority."),
        ]
        for lang, role, stem, text in checks:
            vals = stems(lang, role)
            if stem not in vals:
                raise SystemExit("R29 judge-forms 缺 %s|%s|%s 词干 %r"
                                 % (role, lang, stem))
            if stem.casefold() not in text.casefold():
                raise SystemExit("R29 复现用例不含词干：%r / %r" % (stem, text))
        print("S08/R29 REG315 数据断言 %d/%d PASS" % (2 + len(checks), 2 + len(checks)))
    finally:
        con.close()


def mutate(work):
    # 把母版对应块的关键词形换成泛称：语法、长度、结构全对，只有术语层能拦
    p = H.lang_file(work, "fr")
    body = H.body_of(p)
    new = body.replace("passe la douane chinoise", "franchit le contrôle douanier")
    if new == body:
        raise RuntimeError("注入点不存在：fr 正文没有 passe la douane chinoise")
    H.write_body(p, new)


if __name__ == "__main__":
    _assert_reg315_data()
    raise SystemExit(H.main([("S08", mutate, "fr 锚块换掉 douane 词形", "insight", "red", GL)]))
