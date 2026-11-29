# -*- coding: utf-8 -*-
"""自检：P58 —— 句末标记后小写开头

三臂：
  1) insight：fr 句号后紧跟小写开头（原臂，确认 v1.76 未削弱既有防线）；
  2) regulation：hu 行首罗马章号 `VIII. fejezet.` 之后的**真**句末小写仍须报红
     （确认章号豁免没有把同一段里的正字法硬伤一起掩掉）；
  3) regulation：hu 只有章号、无真错时不得报红（v1.76 新增的负向防线，
     台架按「注入报红」判，故负向口径写在下面的行为断言里直接判）。

另有 v1.76 行为断言：行首罗马章号豁免的形状边界。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402


def mutate(work):
    # fr 句号后小写开头：本语正字法硬伤
    p = H.lang_file(work, "fr")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLe dossier est prêt. la suite arrive lundi.\n")


def mutate_roman_real(work):
    # hu：`VIII. fejezet.` 章号本身必须放行，但同一块里 `kezelés.\nafálló` 是真错
    p = H.lang_file(work, "hu", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nVIII. fejezet. Felügyelet és kezelés\n\n"
                   "A 54. cikk. Az eseményeket szintezetten kezelik. "
                   "afálló helyzetben jár el.\n")


def _load_plugin():
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "text-sentence-case.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "text-sentence-case.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "text-sentence-case.py")
    sp = importlib.util.spec_from_file_location("p58_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _assert_roman_head_exempt():
    """REG311 回流：行首罗马章号后的点不是句末；同段真错照报。"""
    from plugins._health import _p58_case_hits
    m = _load_plugin()
    cases = [
        # (文本, 语向, 期望命中数)
        ("VIII. fejezet. Felügyelet és kezelés", "hu", 0),
        ("VIII. Kapitel. Zuständige Behörden", "de", 0),
        ("Chapitre VIII. Dispositions finales", "fr", 0),
        ("X. fejezet. Záró rendelkezések", "hu", 0),
        ("VIII. fejezet. felügyelet és kezelés", "hu", 1),   # 真错照报
        ("A eseményeket kezelik. afálló helyzetben", "hu", 1),
        ("Le dossier est prêt. la suite arrive.", "fr", 1),
    ]
    for text, lg, exp in cases:
        got = len(_p58_case_hits(m._mask_roman_heads(text), lg))
        if got != exp:
            raise SystemExit("P58 罗马章号豁免断言失败: %r(%s) got=%d exp=%d"
                             % (text[:40], lg, got, exp))
    print("P58 罗马章号豁免行为断言 %d/%d PASS" % (len(cases), len(cases)))


_assert_roman_head_exempt()


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P58", mutate, "fr 句号后小写开头"),
        ("P58", mutate_roman_real, "hu 罗马章号同段真句末小写", "regulation"),
    ]))
