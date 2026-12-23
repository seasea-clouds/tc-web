# -*- coding: utf-8 -*-
"""自检：P122 —— 法规正文块首编号与正文之间缺分隔"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

MARK = "<!-- original -->"


def _append(work, lang, block):
    p = H.lang_file(work, lang, kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, head.strip() + "\n\n" + MARK + tail.rstrip("\n")
                 + "\n\n" + block + "\n")


def mutate_en(work):
    # REG320 附表 3 第 4 行形态：编号与正文粘连，U+3000 丢失
    _append(work, "en", "3.4Other biological products receive no data protection.")


def mutate_az(work):
    # 逗号小数语种同型：3,4 粘连
    _append(work, "az", "3,4Digər bioloji məhsullara məlumatların qorunması verilmir.")


def ordinal_not_glue():
    """REG367 回流：法语序数 1er 不判粘连，真粘连照报。"""
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "plugins" / "numbers-annex-row-glue.py"
    spec = importlib.util.spec_from_file_location("p122draft", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod._GLUE.match("1er décembre 2026") is None
    assert mod._GLUE.match("2e trimestre") is None
    assert mod._GLUE.match("1st January 2027") is None
    # 正向控制：真粘连仍报
    assert mod._GLUE.match("3.4Other biological products") is not None
    assert mod._GLUE.match("1Klasa") is not None
    # v3（存量体检 2026-12-21）：ta/bn/ur 本语序数/类别/纪元后缀放行
    for ok in ("2026ஆம் ஆண்டு", "154ஆம் பிரிவு", "5টি সংগনিরোধ", "21শে ডিসেম্বর",
               "2026ء کے اعلان"):
        assert mod._GLUE.match(ok) is None, ok
    assert mod._GLUE.match("5Klas") is not None


if __name__ == "__main__":
    rc = H.main([
        ("P122", mutate_en, "en 块首 3.4Other 粘连", "regulation"),
        ("P122", mutate_az, "az 块首 3,4Digər 粘连", "regulation"),
    ])
    if rc:
        raise SystemExit(rc)
    ordinal_not_glue()
    print("P122 ordinal-not-glue OK")
    raise SystemExit(0)
