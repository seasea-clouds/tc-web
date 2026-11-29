# -*- coding: utf-8 -*-
"""自检：P78 —— 领域术语禁用形（词表 term-guard）

REG324 回流：词表补入 it 省文撇号构词族与 si/cs/sk/tr 四条语义真错。
下方纯函数断言锁住每条词形的两侧——错形必报、正形 0 命中；词表被
误删/改宽时当场报红，不必等人工逐语读。severity 也一并核对：it 行
因 REG8 存量未清暂时 warning，清后可升 error（这里只断言当前值存在）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _assert_term_guard_forms():
    """REG324 五语词形：错形报红、正形 0 命中。"""
    import importlib.util
    from core import db
    from core.model import Context

    here = Path(__file__).resolve()
    root = here.parent.parent
    plug = here.parent.parent / "plugins" / "text-term-form-guard.py"
    sp = importlib.util.spec_from_file_location("p78_forms", str(plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)

    pv = db.current_policy(kit_dir=str(root))
    ctx = Context(kit_dir=str(root), policy=pv, lexicons=pv.lexicons)
    v = type("V", (), {"ctx": ctx})()
    table = m.phrase_block(v, "term-guard")

    cases = [
        ("it", "Larticolo è valido.", "L'articolo è valido."),
        ("si", "විදේශීය ව්‍යවසායන් චීනයේ සෘජුවම පළිබෝධනාශක විකුණා ඇත.",
         "විදේශීය ව්‍යවසායන් චීනයේ සෘජුවම පළිබෝධනාශක විකුණන්නේ නැත."),
        ("cs", "svůj v Číně neregistrovaný herbicid",
         "v zemi původu registrovaný herbicid"),
        ("sk", "svoj v Číne neregistrovaný herbicíd",
         "v krajine pôvodu registrovaný herbicíd"),
        ("tr", "analiz yöntemlerinive kontrol etti.",
         "analiz yöntemlerini ve kontrol etti."),
    ]
    fails = 0
    for lang, bad, good in cases:
        rows = table.get(lang) or ()
        if not rows:
            print("  FAIL P78 %s 词表缺行" % lang)
            fails += 1
            continue
        def hit(text):
            for form, meta in rows:
                if m._hits(form, (meta.get("mode") or "word").strip(), text):
                    return True
            return False
        if not hit(bad):
            print("  FAIL P78 %s 错形漏报：%r" % (lang, bad))
            fails += 1
        if hit(good):
            print("  FAIL P78 %s 正形误报：%r" % (lang, good))
            fails += 1
    if fails:
        raise SystemExit("P78 词形断言 FAIL %d" % fails)
    print("P78 词形断言 %d/%d PASS" % (len(cases) * 2, len(cases) * 2))


def _append(work, lang, para):
    p = H.lang_file(work, lang, kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n" + para + "\n")


def mutate(work):
    # 同一缺陷族的两种匹配模式：de 走 phrase（多词短语），ja 走 substring（CJK）
    _append(work, "de", "Die Ware ist vom indonesischen Seite zugelassen.")
    _append(work, "ja", "魚粉一隻分を輸送する。")


if __name__ == "__main__":
    _assert_term_guard_forms()
    raise SystemExit(H.main([("P78", mutate, "de 介词格错 + ja 船隻量词误用",
                             "regulation")]))
