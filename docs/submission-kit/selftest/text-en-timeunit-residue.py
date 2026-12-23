# -*- coding: utf-8 -*-
"""自检：P146 —— 非英语向正文不得残留「数字＋英文时间单位词」。"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _direct():
    plug = Path(__file__).resolve().parent.parent / "plugins" / "text-en-timeunit-residue.py"
    spec = importlib.util.spec_from_file_location("p146_direct", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ok = True
    cases = [
        ("В течение 2 months заявитель отвечает.", 1),
        ("Срок ответа — 1 month со дня направления.", 1),
        ("В течение двух месяцев заявитель отвечает.", 0),
        ("Dans un délai de 2 mois.", 0),
        ("2-3 months", 1),
        ("Termin ist 1 Monat.", 0),
        ("January 2026", 0),
        ("в 45 дней", 0),
    ]
    for text, want in cases:
        got = len(m.hits(text))
        if got != want:
            print("  FAIL 计数异常：%r → %d（应 %d）" % (text, got, want))
            ok = False
    print("  %-4s P146 英文单位词计数直测" % ("OK" if ok else "FAIL"))
    return ok


def mutate(work):
    for lg in ("ru", "de", "fr", "es", "it"):
        try:
            p = H.lang_file(work, lg, "regulation")
        except StopIteration:
            continue
        H.write_body(p, H.body_of(p).rstrip("\n") + "\nЗаявитель отвечает в течение 2 months.\n")
        return
    raise RuntimeError("夹具里找不到可用语向")


if __name__ == "__main__":
    d = _direct()
    r = H.main([("P146", mutate, "非英语向残留英文时间单位词（2 months）",
                 "regulation")])
    raise SystemExit(0 if (d and r == 0) else 1)
