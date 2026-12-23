# -*- coding: utf-8 -*-
"""自检：P57 —— 小数/千分位必须符合本语规范

REG323（NHC 2026 年第 7 号「三新食品」公告）回流臂：证明新豁免只认形状，
不整体放行。
"""
import importlib.util as _ilu
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _mod(name):
    spec = _ilu.spec_from_file_location(
        name, Path(H.KIT) / "plugins" / (name + ".py"))
    m = _ilu.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m



ZH = "\n现行税率约 9.1 个百分点，按季调整。\n"
FR_BAD = "\nLe taux actuel est de 9.1 points, ajusté chaque trimestre.\n"
ZH_ROWS = "\n1.1　动物双歧杆菌乳亚种CP-9\n\n2.13　D-泛酸钙（发酵法）\n"


def _check_locant_layer():
    """位次记号掩码层自检：2,5 放行，真小数/千分位缺陷仍报红。"""
    m = _mod("numbers-separator")
    name = "4-羟基-2,5-二甲基-3(2H)呋喃酮"
    masked = m._mask(name)
    fr_line = "4-hydroxy-2,5-dimethyl-3(2H)furanone à 9.1 %"
    ok = (
        "2,5" not in masked                       # 位次记号被掩
        and len(masked) == len(name)              # 等长，不破坏偏移
        and m.separator_hits("zh", masked) == []  # zh 不再报小数点
        and m.separator_hits("de", masked) == []
        and m.separator_hits("fr", m._mask(fr_line)) != []   # 同行真小数仍报
        # 真千分位/小数不带连字符，不得被掩
        and "12,500" in m._mask("12,500 Einheiten")
        and m.separator_hits("de", m._mask("12,500 Einheiten")) != []
        and "1,5" in m._mask("1,5 Prozent")
        # v2.22：附表行锚点编号不是数值
        and m._mask("1.1　动物双歧杆菌").startswith("XXX　")
        and m.separator_hits("de", m._mask("1.1　Tierische")) == []
        and m.separator_hits("de", m._mask("2.13　D-Pantothenat")) == []
        # v2.23：位次记号尾向接阿文/谚文/天城体/泰文也掩
        and "2,5" not in m._mask("4-هيدروكسي-2,5-ثنائي")
        and "2,5" not in m._mask("4-하이드록시-2,5-디메틸")
        and "2,5" not in m._mask("4-हाइड्रॉक्सी-2,5-डाइमिथाइल")
        # v2.24：食品类别号是标识符；含量值后接单位不得被掩
        and m.separator_hits("de", m._mask("Kategorie 14.01 und 01.03.02")) == []
        and m.separator_hits("vi", m._mask("loại 14.0, 13.01")) == []
        and "85.0" in m._mask("85.0 g/100 g")
        and m.separator_hits("de", m._mask("85.0 g/100 g")) != []
        and "98,5" in m._mask("98,5 g/100 g")
        # v2.25：单位须整词——tr「13.05 gıda kategorisi」的 g 是 gıda 词首
        and m.separator_hits("tr", m._mask("Alan — 13.05 gıda kategorisi")) == []
        and m.separator_hits("tr", m._mask("01.03.02, 16.01 gıda kategorileri")) == []
        and m.separator_hits("de", m._mask("13.05 g Zucker")) != []
    )
    if not ok:
        raise AssertionError("P57 化学位次记号掩码断言失败")


def _check_decimal_sep_layer():
    """v2.26：三位小数的分隔符歧义按母版判读——假阳归零、真千分位仍报红。"""
    m = _mod("numbers-separator")
    zh_mirror = m.separator_shapes("1 千卡 ≈ 4.184 千焦，钠 NRV 2000 mg")
    zh_thou = m.separator_shapes("共 1,234 家企业完成备案")
    ok = (
        # 母版是三位小数：本地化写成 4,184 / 4.184 都不再报千分位
        m.separator_hits(
            "ru", m._mask("1 ккал ≈ 4,184 кДж", "ru", zh_mirror),
            zh_mirror) == []
        and m.separator_hits(
            "en", m._mask("1 kcal ≈ 4.184 kJ", "en", zh_mirror),
            zh_mirror) == []
        and m.separator_hits(
            "de", m._mask("1 kcal ≈ 4,184 kJ", "de", zh_mirror),
            zh_mirror) == []
        # 等长掩码，不破坏偏移
        and len(m._mask("≈ 4,184 kJ", "ru", zh_mirror)) == len("≈ 4,184 kJ")
        # 母版是千分位：译语照抄 1,234 仍报（ru 千分位应为 ' '）
        and m.separator_hits(
            "ru", m._mask("1,234 ta korxona", "ru", zh_thou), zh_thou) != []
        # 不给母版时该层空转，千分位判据照旧
        and m.separator_hits("ru", m._mask("4,184 kJ")) != []
    )
    if not ok:
        raise AssertionError("P57 三位小数歧义掩码断言失败")


def _append(work, lang, para):
    p = H.lang_file(work, lang)
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n" + para)


def mutate(work):
    # fr 应写小数逗号 9,1：写成 9.1 是本语规范问题（数字本身没错）
    _append(work, "zh", ZH)
    _append(work, "fr", FR_BAD)
    # 附表行锚点编号与正文同篇共存时不得报（v2.22）
    _append(work, "zh", ZH_ROWS)


if __name__ == "__main__":
    _check_locant_layer()
    _check_decimal_sep_layer()
    raise SystemExit(H.main([("P57", mutate, "fr 小数逗号写成小数点")]))
