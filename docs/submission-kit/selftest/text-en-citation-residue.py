# -*- coding: utf-8 -*-
"""自检：P117 —— 非英语向残留英文法令引用词（Order/Decree + No. + 数字）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P117"


def _append(work, lang, sentence):
    p = H.lang_file(work, lang, "regulation")
    H.write_body(p, H.body_of(p).rstrip() + "\n\n" + sentence + "\n")


def mutate_de(work):
    """正向：de 出现 (SAMR Order No. 27) 即报。"""
    _append(work, "de", "Gemäß der Verordnung (SAMR Order No. 27) ist die Anzeige fristgerecht einzureichen.")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P117 未报出 de 的 Order No. 27 残留")


def mutate_de_ok(work):
    """负向：本地化写法 Verordnung Nr. 27 不报；再注入英文形必须报。"""
    _append(work, "de", "Gemäß der Verordnung Nr. 27 ist die Anzeige fristgerecht einzureichen.")
    if H._rules_hit(work, RULE):
        raise AssertionError("P117 对本地化 Verordnung Nr. 27 误报")
    _append(work, "de", "Nach Decree No. 10 gilt die Übergangsregelung.")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P117 未报出 de 的 Decree No. 10 残留")


def mutate_nl_ok(work):
    """负向：荷兰语 Verordening nr. 27 是本地化词 + 本地号形，不报；再注入英文形必须报。"""
    _append(work, "nl", "Op grond van Verordening nr. 27 moet de houder de wijziging deponeren.")
    if H._rules_hit(work, RULE):
        raise AssertionError("P117 对 nl 的 Verordening nr. 27 误报")
    _append(work, "nl", "Daarnaast geldt Order No. 27 van de SAMR.")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P117 未报出 nl 的 Order No. 27 残留")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P117", mutate_de, "de 出现 SAMR Order No. 27", "regulation"),
        ("P117", mutate_de_ok, "de 本地化正形·Decree 仍报", "regulation"),
        ("P117", mutate_nl_ok, "nl Verordening nr. 27 合法不报", "regulation"),
    ]))
