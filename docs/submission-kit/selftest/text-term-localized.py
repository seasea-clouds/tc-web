# -*- coding: utf-8 -*-
"""自检：P31 —— 拉丁语向术语未本地化 + Unicode 词边界"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # nl 用英文 bonded warehouse，本语应有词形（策略库 term-localization 词表）
    p = H.lang_file(work, "nl")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nWij controleren het bonded warehouse elke week.\n")


def unicode_boundary():
    p = Path(__file__).resolve().parents[1] / "plugins" / "text-term-localized.py"
    spec = importlib.util.spec_from_file_location("p31draft", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    table = {"import": {"es": "importación"}}
    bad = mod._term_hits(table, "es",
                         "La mercancía sigue importándose sin control.")
    assert bad == [], bad
    good = mod._term_hits(table, "es", "import de mercancías sin control.")
    assert good == [("import", "importación")], good
    accent = mod._term_hits(table, "es", "La importación sigue sin control.")
    assert accent == [], accent


if __name__ == "__main__":
    rc = H.main([("P31", mutate, "nl 使用英文 bonded")])
    if rc:
        raise SystemExit(rc)
    unicode_boundary()
    print("P31 unicode boundary OK")
    raise SystemExit(0)
