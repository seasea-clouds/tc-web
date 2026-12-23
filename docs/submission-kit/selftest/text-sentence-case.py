# -*- coding: utf-8 -*-
"""自检：P58 —— 句末标记后小写开头

三臂：
  1) insight：fr 句号后紧跟小写开头（原臂，确认 v1.76 未削弱既有防线）；
  2) regulation：hu 行首罗马章号 `VIII. fejezet.` 之后的**真**句末小写仍须报红
     （确认章号豁免没有把同一段里的正字法硬伤一起掩掉）；
  3) regulation：hu 只有章号、无真错时不得报红（v1.76 新增的负向防线，
     台架按「注入报红」判，故负向口径写在下面的行为断言里直接判）。

另有 v1.76 行为断言：行首罗马章号豁免的形状边界。
v1.77 行为断言：hu 日期序数 `1993. február` 点不是句末；同句真句末小写照报。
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
    """REG311 回流：行首罗马章号后的点不是句末；同段真错照报。
    REG343 回流：行首「单字母 + )/）/./、」枚举标记（致敏物质 a)-h)）不是句首小写。
    REG341 回流（v1.77）：hu 日期序数 `1993. február` 的点不是句末。"""
    from plugins._health import _p58_case_hits
    m = _load_plugin()
    cases = [
        # (文本, 语向, 期望命中数)
        ("VIII. fejezet. Felügyelet és kezelés", "hu", 0),
        # REG340 回流：markdown 章标题 `## VIII. fejezet` 的罗马章号点不是句末
        ("## VIII. fejezet Gyógyszerárak és gyógyszerreklám", "hu", 0),
        ("## VIII. fejezet Gyógyszerárak. a részlet", "hu", 1),  # 真错照报
        ("VIII. Kapitel. Zuständige Behörden", "de", 0),
        ("Chapitre VIII. Dispositions finales", "fr", 0),
        ("X. fejezet. Záró rendelkezések", "hu", 0),
        ("VIII. fejezet. felügyelet és kezelés", "hu", 1),   # 真错照报
        ("A eseményeket kezelik. afálló helyzetben", "hu", 1),
        ("Le dossier est prêt. la suite arrive.", "fr", 1),
        # REG343：致敏物质枚举标记 a) b) 行首（上行句号收尾）不误报
        ("示警如下。\na) gluten.\nb) crustaces.", "fr", 0),
        ("Allergene:\na) cerealias.\nb) crustaceos.", "es", 0),
        ("Lista:\nA) Getreide.\nB) Krebstiere.", "de", 0),
        # 真句首小写（多字母词首字母）仍须报，豁免未写宽
        ("Allergene:\nla liste suit. les details", "fr", 1),
        # v1.77（REG341 hu 实证）：日期序数点不是句末
        ("módosítva az 7. Országgyűlés Állandó Bizottságának 30. ülésén "
         "1993. február 22-én elfogadott", "hu", 0),
        ("A törvény 2027. január 1-jén lép hatályba. a regisztrált oltalmak "
         "érvényesek maradnak", "hu", 1),  # 真句末小写照报
        ("Először módosította 1993. február 22-én. Az érintett felek", "hu", 0),
        # v1.79（REG396 实证）：日期位于句首时，掩码不得把月份词暴露成句首小写
        ("Kínában korábban nem létezett alapvető törvény. 2025. szeptember "
         "12-én a 14. Országos Népi Gyűlés elfogadta", "hu", 0),
        ("E törvény 2026. január 15-én lép hatályba.", "hu", 0),
        # 非 hu 语向不受日期掩码影响（de 同形行为与 v1.76 一致，掩码不生效）
        ("Der Vertrag endete am 1. Mai. die Frist lief aus", "de", 0),
        # v1.78（REG323 实证）：句号后接希腊前缀符号不判句首小写；真小写照报
        ("Zugelassen. β-Lactoglobulin darf nicht verwendet werden.", "de", 0),
        ("Authorised. β-lactoglobulin is excluded here.", "en", 0),
        ("Zugelassen.\nβ-Laktoglobulin jest wykluczona.", "pl", 0),  # 跨行同形
        ("Zugelassen. die Frist lief aus.", "de", 1),         # 真句首小写照报
        # v2.28（REG440 实证）：cs/sk `resp.`（respektive「即」缩写，4 字母）
        # 后的小写是缩写连词，不是句首；同块真句首小写照报。
        ("vyvezeny zpět, resp. dovezeny zpět", "sk", 0),
        ("článek 33, resp. článek 34 pravidel", "cs", 0),
        ("vyvezeno, resp. dovezeno. další odstavec", "sk", 1),  # 真句末小写照报
    ]
    for text, lg, exp in cases:
        got = len(_p58_case_hits(
            m._mask_greek_heads(m._mask_hu_dates(
                m._mask_enum_heads(m._mask_roman_heads(text)), lg)), lg))
        if got != exp:
            raise SystemExit("P58 罗马/枚举/日期豁免断言失败: %r(%s) got=%d exp=%d"
                             % (text[:40], lg, got, exp))
    print("P58 罗马+枚举+hu日期豁免行为断言 %d/%d PASS" % (len(cases), len(cases)))


_assert_roman_head_exempt()


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P58", mutate, "fr 句号后小写开头"),
        ("P58", mutate_roman_real, "hu 罗马章号同段真句末小写", "regulation"),
    ]))
