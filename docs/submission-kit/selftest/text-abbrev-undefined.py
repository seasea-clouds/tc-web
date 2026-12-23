# -*- coding: utf-8 -*-
"""自检：P147 —— 未界定缩写；标准编号前缀（GB/GB-T/ISO 9001）不算未界定缩写（v3 REG427）"""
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

NAME = "text-abbrev-undefined.py"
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
    p = H.lang_file(work, "en", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nThe QZX scheme applies to sampled lots. QZX covers all "
                   "tools here. QZX is final.\n")


class _Art(object):
    slug = "unit-p147"

    def __init__(self, lang, body):
        self.langs = [lang]
        self._body = body

    def body(self, lg):
        return self._body


class _View(object):
    def __init__(self, art):
        self.articles = [art]


def _hits_sev(m, lang, body):
    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, sev, msg))

    m.run(_View(_Art(lang, body)), emit)
    return [x for x in out if x[0].startswith(lang + "/")]


def _hits(m, lang, body):
    return [(loc, msg) for loc, sev, msg in _hits_sev(m, lang, body)]


def unit_main():
    m = _load("p147_draft")
    ok = True

    gb = ("Products shall be assessed under GB 26572-2025; where GB/T 26572-2011 "
          "was used before, GB 26572-2025 replaces it. The GB series stays valid.")
    h = _hits(m, "en", gb)
    if h:
        print("  FAIL GB standard designation must not be reported: %r" % (h,))
        ok = False

    iso = ("The lab is accredited to ISO 9001. ISO 9001 audits apply, and ISO 9001 "
           "records are kept for five years.")
    h = _hits(m, "en", iso)
    if h:
        print("  FAIL ISO 9001 designation must not be reported: %r" % (h,))
        ok = False

    und = ("The QZX scheme applies to sampled lots. QZX covers all tools here. "
           "QZX is final.")
    h = _hits(m, "en", und)
    if len(h) != 1:
        print("  FAIL undefined QZX must still be reported once, got %r" % (h,))
        ok = False

    # v4：国际通用缩写降 info；机构缩写（NMPA）仍 warning；真未界定缩写（QZX）仍 warning。
    common = ("Scan the QR code. The QR code links to the lot. The QR is printed.")
    h = _hits_sev(m, "en", common)
    if len(h) != 1 or h[0][1] != "info":
        print("  FAIL QR (common abbreviation) must be info, got %r" % (h,))
        ok = False
    org = ("NMPA issued the rule. NMPA published it. NMPA enforces it.")
    h = _hits_sev(m, "en", org)
    if len(h) != 1 or h[0][1] != "warning":
        print("  FAIL NMPA (agency abbreviation) must stay warning, got %r" % (h,))
        ok = False

    print("  %-4s P147 unit (%s)" % ("OK" if ok else "FAIL",
          "designation exempt + common=info + agency/undefined=warning"))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P147", mutate, "en undefined acronym QZX three times", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
