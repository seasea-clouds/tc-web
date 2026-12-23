# -*- coding: utf-8 -*-
"""自检：P120 —— 母版「（试行）」不得译成草案/草稿类词"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P120"


def _append(work, lang, sentence):
    p = H.lang_file(work, lang, "regulation")
    H.write_body(p, H.body_of(p).rstrip() + "\n\n" + sentence + "\n")


def _ensure_zh_trial(work):
    """母版必须含「（试行）」判据才启用；缺则补一句。"""
    p = H.lang_file(work, "zh", "regulation")
    body = H.body_of(p)
    if "（试行）" not in body:
        H.write_body(p, body.rstrip() + "\n\n本办法依据《药品分类管理办法（试行）》执行。\n")


def mutate_de(work):
    """正向：de 把（试行）译成 (Entwurf) 即报。"""
    _ensure_zh_trial(work)
    _append(work, "de", "Grundlage ist die Klassifizierungsverordnung (Entwurf) der früheren Behörde.")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P120 未报出 de 的 (Entwurf)")


def mutate_de_ok(work):
    """负向：de 正译 (vorläufig) 不报；再注入 (Entwurf) 必须报。"""
    _ensure_zh_trial(work)
    _append(work, "de", "Grundlage ist die Klassifizierungsverordnung (vorläufig) der früheren Behörde.")
    if H._rules_hit(work, RULE):
        raise AssertionError("P120 对德语正译 (vorläufig) 误报")
    _append(work, "de", "Die Anzeige erfolgt nach der Verordnung (Entwurf).")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P120 未报出注入的 (Entwurf)")


def mutate_zh_without_trial(work):
    """负向：母版无「（试行）」时判据不启用；补回母版「（试行）」后必须报。"""
    p = H.lang_file(work, "zh", "regulation")
    body = H.body_of(p)
    H.write_body(p, body.replace("（试行）", "").replace("(试行)", "").rstrip()
                 + "\n\nGrundlage ist die Klassifizierungsverordnung.\n")
    _append(work, "de", "Grundlage ist die Klassifizierungsverordnung (Entwurf).")
    if H._rules_hit(work, RULE):
        raise AssertionError("P120 在母版无（试行）时仍报，射程过宽")
    zp = H.lang_file(work, "zh", "regulation")
    H.write_body(zp, H.body_of(zp).rstrip() + "\n\n本办法按《药品分类管理办法（试行）》执行。\n")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P120 母版补回（试行）后未报出 (Entwurf)")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P120", mutate_de, "de 把（试行）译成 (Entwurf)", "regulation"),
        ("P120", mutate_de_ok, "de 正译 (vorläufig)·(Entwurf) 仍报", "regulation"),
        ("P120", mutate_zh_without_trial, "母版无（试行）时不启用", "regulation"),
    ]))
