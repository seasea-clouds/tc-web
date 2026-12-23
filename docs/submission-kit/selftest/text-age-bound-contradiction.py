# -*- coding: utf-8 -*-
"""P197 自检臂：法规篇 en 正文注入「under 12 (including 12)」矛盾句 → 必报；
另做行为断言：包含式（12 and under / 12 años o menos / 12歳以下）不报，
未收词表语向不报，排他上界无括注不报。"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_ROOT = next(p for p in Path(__file__).resolve().parents
             if (p / "submission-kit" / "plugins").exists())
_ST = _ROOT / "submission-kit" / "selftest"
if _ST.exists():
    sys.path.insert(0, str(_ST))
import _harness as H                                     # noqa: E402

_DRAFT = Path(__file__).resolve().parent.parent / "plugin" / "text-age-bound-contradiction.py"
_KIT = _ROOT / "submission-kit" / "plugins" / "text-age-bound-contradiction.py"
PLUG = _DRAFT if _DRAFT.exists() else _KIT

BAD = ("Children's toothpaste means toothpaste claimed to be suitable for "
       "children under the age of 12 (including 12).")


def mutate(work):
    p = H.lang_file(work, "en", "regulation")
    body = H.body_of(p)
    head, tail = body.split("<!-- original -->", 1)
    H.write_body(p, head.rstrip("\n") + "\n\n" + BAD + "\n\n<!-- original -->" + tail)


def _load():
    sp = importlib.util.spec_from_file_location("p197_arm", str(PLUG))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()
    case = {
        "en": ["suitable for children under the age of 12 (including 12).",
               "suitable for children aged 12 and under (including 12).",
               "children under 12 (no inclusive note)."],
        "de": ["für Kinder unter 12 Jahren (einschließlich 12 Jahre).",
               "für Kinder bis 12 Jahre (einschließlich 12)."],
        "ja": ["12歳未満（12歳を含む。）の子ども。", "12歳以下（12歳を含む。）の子ども。"],
        "ko": ["12세 미만(12세 포함) 아동.", "12세 이하(12세 포함) 아동."],
        "es": ["niños menores de 12 años (incluidos los de 12 años).",
               "niños de 12 años o menos (incluidos los de 12 años)."],
        "it": ["adatto a bambini di età pari o inferiore a 12 anni (compresi i 12 anni)."],
        "bn": ["12 বছর বা কম (12 বছরসহ) শিশু।", "12 বছরের কম বয়সী শিশুদের (12 বছরসহ)।"],
        "tr": ["12 yaş ve altı (12 yaş dahil) çocuklar.", "12 yaşından küçük (12 yaş dahil) çocuklar."],
        "qq": ["under 12 (including 12)."],        # 未收词表语向：跳过不报
    }
    want = {("en", 0): 1, ("en", 1): 0, ("en", 2): 0,
            ("de", 0): 1, ("de", 1): 0,
            ("ja", 0): 1, ("ja", 1): 0,
            ("ko", 0): 1, ("ko", 1): 0,
            ("es", 0): 1, ("es", 1): 0,
            ("it", 0): 0,
            ("bn", 0): 0, ("bn", 1): 1,
            ("tr", 0): 0, ("tr", 1): 1,
            ("qq", 0): 0}
    for (lg, i), n in want.items():
        got = len(m.scan_block(lg, case[lg][i]))
        if got != n:
            raise SystemExit("P197 单元臂 FAIL：%s #%d 期望 %d 处命中，实得 %d：%s"
                             % (lg, i, n, got, case[lg][i]))
    # 伪命中：只在括注里含「含 12」但前文是肯定式
    got = m.scan_block("en", "children aged 12 and under (including 12).")
    if got:
        raise SystemExit("P197 单元臂 FAIL：包含式被误报 %s" % got)
    print("P197 单元臂 PASS（矛盾形 9 例中真矛盾 6 例全抓、包含式 0 误报、未收语向跳过）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P197", mutate, "en 正文注入 under 12 (including 12)", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())