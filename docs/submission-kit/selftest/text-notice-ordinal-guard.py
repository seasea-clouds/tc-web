# -*- coding: utf-8 -*-
"""自检：P121 —— 法规正文块以 Markdown 有序列表标记开头"""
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


def mutate_en_dot(work):
    # REG320 实证：公告「三」被写成 3. → 整块被解析成有序列表
    _append(work, "en", "3. This Measures shall enter into force on 15 May 2026.")


def mutate_de_paren(work):
    # N) 形式同样触发 Markdown 列表
    _append(work, "de", "2) Die zustaendige Behoerde veroeffentlicht die Angaben.")


if __name__ == "__main__":
    rc = H.main([
        ("P121", mutate_en_dot, "en 条目编号写成 3.", "regulation"),
        ("P121", mutate_de_paren, "de 条目编号写成 2)", "regulation"),
    ])
    # REG442 回流正向断言：日号+月名+年三连起首的日期句按日期放行；
    # 真条目编号（3. This Measures…）不匹配日期形。
    import importlib.util as _ilu
    _plug = Path(__file__).resolve().parent.parent / "plugin" / "text-notice-ordinal-guard.py"
    if not _plug.exists():
        _plug = Path(H.KIT) / "plugins" / "text-notice-ordinal-guard.py"
    spec = _ilu.spec_from_file_location("p121", _plug)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ok = (bool(mod._SENT_DATE.match(
                "1. tammikuuta 2022 alkaen uudet hakemukset arvioidaan."))
          and not mod._SENT_DATE.match(
                "3. This Measures shall enter into force on 15 May 2026."))
    print("PASS REG442 句首日期句放行 / 真条目编号不匹配" if ok else
          "FAIL REG442 句首日期句放行 / 真条目编号不匹配")
    raise SystemExit(rc or (0 if ok else 1))
