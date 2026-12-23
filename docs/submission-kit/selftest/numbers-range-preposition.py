# -*- coding: utf-8 -*-
"""自检：P144 —— 数字区间左界介词；日期区间左界为四位年份时放行（v1.1 REG427）"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    _c = _up / "submission-kit" / "selftest" / "_harness.py"
    if _c.exists():
        sys.path.insert(0, str(_c.parent))
        break
import _harness as H                                     # noqa: E402

NAME = "numbers-range-preposition.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def _load(tag):
    sp = importlib.util.spec_from_file_location(tag, str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _emit_collector(bucket):
    def emit(rule, sev, loc, msg):
        bucket.append((loc, msg))
    return emit




def mutate(work):
    p = H.lang_file(work, "ru", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n\u0420\u0430\u0437\u043c\u0435\u0440 \u0432\u043e\u0437\u043c\u0435\u0449\u0435\u043d\u0438\u044f "
                   "\u043f\u0440\u0435\u0432\u044b\u0448\u0430\u0435\u0442 \u0432\u044b\u0433\u043e\u0434\u0443 "
                   "\u0432 1 \u0434\u043e 5 \u0440\u0430\u0437.\n")


class _Art(object):
    parity_on = True
    slug = "unit-p144"

    def __init__(self, lang, body):
        self.langs = [lang]
        self._body = body

    def body(self, lg):
        return self._body


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits(m, lang, body):
    out = []
    m.run(_View(_Art(lang, body)), _emit_collector(out))
    return [x for x in out if x[0].startswith(lang + "/")]


def unit_main():
    m = _load("p144_draft")
    ok = True

    cs_date = ("Prechodny rezim plati od 1. ledna 2026 do 31. cervence 2027 "
               "pro vsechny vyrobky.")
    h = _hits(m, "cs", cs_date)
    if h:
        print("  FAIL cs date range od 1. ledna 2026 do 31. cervence 2027 must pass: %r" % (h,))
        ok = False

    h = _hits(m, "cs", "Lhutu zkracuje na 3 do 2 mesicu dle nove upravy.")
    if len(h) != 1:
        print("  FAIL cs bare 3 do 2 must still hit once, got %r" % (h,))
        ok = False

    h = _hits(m, "ru", "\u0420\u0430\u0437\u043c\u0435\u0440 \u0432\u043e\u0437\u043c\u0435\u0449\u0435\u043d\u0438\u044f "
                      "\u0432 1 \u0434\u043e 5 \u0440\u0430\u0437 \u043f\u0440\u0435\u0432\u044b\u0448\u0430\u0435\u0442 "
                      "\u0432\u044b\u0433\u043e\u0434\u0443.")
    if len(h) != 1:
        print("  FAIL ru v 1 do 5 must hit once, got %r" % (h,))
        ok = False

    h = _hits(m, "pl", "Komisja skraca termin sprzeciwu z 3 miesiecy do 2 miesiecy.")
    if h:
        print("  FAIL pl z ... do ... must pass: %r" % (h,))
        ok = False

    h = _hits(m, "be", "\u0417\u0432\u044b\u0447\u0430\u0439\u043d\u0430 \u0430\u0434 -4 \u0434\u0430 0 "
                      "\u0433\u0440\u0430\u0434\u0443\u0441\u0430\u045e.")
    if h:
        print("  FAIL be ad -4 da 0 must pass: %r" % (h,))
        ok = False

    print("  %-4s P144 unit (%s)" % ("OK" if ok else "FAIL",
          "date-year exemption + bare range still red + E-09 kept"))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P144", mutate, "ru range written as v 1 do 5", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
