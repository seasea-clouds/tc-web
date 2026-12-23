# -*- coding: utf-8 -*-
"""自检：P30 —— 非拉丁语向夹用英文原词

v2.27：交集改为「全篇」口径、词元按连字符/撇号拆开。两条断言把新口径
的**正负两格**都钉住：法定代号必须进共享豁免集；只有少数语向用的英文词
不得进（否则放宽成全篇交集后会放过真残留）。
v2.28：补两字母全大写代号（PC/PS/PE/PP/UV）——断言 ⑥ 钉正格（母版有、
多语沿用 → 放行），⑦ 钉负格（母版没有的 UV → 不放行）。
"""
import importlib.util as ilu
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

KIT = Path(H.__file__).resolve().parents[1]


def _plugin():
    spec = ilu.spec_from_file_location(
        "text-latin-residue", KIT / "plugins" / "text-latin-residue.py")
    m = ilu.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class _Art(object):
    """假 art：只提供 _verbatim_latin 需要的三个属性。"""

    def __init__(self, blocks_by_lang, master="zh"):
        self.master_lang = master
        self.parsed = list(blocks_by_lang)
        self._b = blocks_by_lang

    def blocks(self, lg):
        return self._b[lg]

    def body(self, lg):
        # v2.29：_binomial_pairs 走 body()，与真实 PackageView 同口径（块间空行拼接）
        return "\n\n".join(self._b[lg])


try:
    P30 = _plugin()
    # ① 词元归一：口径必须与 latin_residue 一致（CJ-B1-P22 → cj-b，尾连字符去掉）
    t = P30._tokens("CP-9 与 CP\u20119 与 PCN-plast 与 CJ-B1-P22 与 PET-flaske")
    assert {"cp", "pcn-plast", "cj-b", "pet-flaske"} <= t, t
    # ② 母版互锁 + ≥3 语向：代号各语向分布不同、形态被格后缀黏过也放行
    art = _Art({
        "zh": ["1.1\u3000PCN 塑料：来源——…", "正文提到 CP-9 菌株", "别的块"],
        "ru": ["1.1\u3000PCN пластик: …", "штамм CP-9", "другое"],
        "no": ["1.1\u3000PCN-plast: …", "stamme CP\u20119", "annet"],
        "ja": ["1.1\u3000PCN 樹脂：…", "CP-9 株", "その他"],
    })
    shared = P30._verbatim_latin(art)
    assert "pcn" in shared and "cp" in shared, shared
    # ③ 负向对照：母版没有的 workforce，只在 ar/fa 用，不得进共享集
    bad = _Art({
        "zh": ["母版没有这个词"],
        "ar": ["母版没有这个词 workforce"],
        "fa": ["母版没有这个词 workforce"],
        "ru": ["母版没有这个词"],
    })
    assert "workforce" not in P30._verbatim_latin(bad)
    # ④ 负向对照：母版有但只有 1 个语向沿用 → 不算「多数一致」，不放行
    rare = _Art({
        "zh": ["legacy 这个词母版里有"],
        "ru": ["legacy 沿用了"],
        "ja": ["别的写法"],
        "ar": ["别的写法"],
    })
    assert "legacy" not in P30._verbatim_latin(rare)
    # ⑤ 语向不足 3 个时一律不放行
    tiny = _Art({"zh": ["CP-9"], "ru": ["CP-9"]})
    assert P30._verbatim_latin(tiny) == frozenset()
    # ⑥ v2.28：两字母全大写代号（母版「PC、PS、PET」）必须进母版词集
    assert {"ps", "pc", "pet"} <= P30._tokens("由 PC、PS、PET 扩大而来"), P30._tokens(
        "由 PC、PS、PET 扩大而来")
    abbr = _Art({
        "zh": ["3.2\u3000…由 PC、PS、PET 扩大而来"],
        "ka": ["3.2\u3000…გაფართოვდა PC, PS და PET-დან"],
        "sr": ["3.2\u3000…проширени с PC, PS и PET"],
        "ja": ["3.2\u3000…PC、PS、PET から拡大"],
    })
    assert "ps" in P30._verbatim_latin(abbr), P30._verbatim_latin(abbr)
    # ⑦ v2.28 负向：母版没有的 UV（母版写「抗紫外线」）即使多语沿用也不放行
    uv = _Art({
        "zh": ["3.1\u3000…提高耐光性和抗紫外线性能"],
        "sr": ["3.1\u3000…UV-заштиту PCN"],
        "hr": ["3.1\u3000…UV-zaštitu PCN"],
        "bs": ["3.1\u3000…UV-zaštitu PCN"],
    })
    assert "uv" not in P30._verbatim_latin(uv), P30._verbatim_latin(uv)
    # ⑧ v2.29：双名法跨语一致对进 info 集（≥2 语向逐字保留）
    bio = _Art({
        "zh": ["副溶血性弧菌检测要求如下。"],
        "ja": ["Vibrio parahaemolyticus の検査。Vibrio parahaemolyticus ふくむ。"],
        "ko": ["Vibrio parahaemolyticus 검사。Vibrio parahaemolyticus 포함。"],
        "ru": ["Vibrio parahaemolyticus 的检测 Vibrio parahaemolyticus"],
    })
    pairs = P30._binomial_pairs(bio)
    assert ("vibrio", "parahaemolyticus") in pairs, pairs
    # ⑨ v2.29 负向：单语保留的连写对不进 info 集（照走 warning）
    solo = _Art({
        "zh": ["保税要求如下。"],
        "ja": ["Bonded warehouse が必要。Bonded warehouse は別の文。"],
        "ko": ["보세 창고가 필요하다。보세 구역은 별도。"],
        "ru": ["требуется склад"],
    })
    assert P30._binomial_pairs(solo) == frozenset(), P30._binomial_pairs(solo)
    # ⑩ v2.29 负向：功能词表配对（句首大写普通词组）不进 info 集
    stop = _Art({
        "zh": ["保税要求如下。"],
        "ja": ["Bonded warehouse が必要。Bonded warehouse は別。"],
        "ko": ["Bonded warehouse 가 필요。Bonded warehouse 는 별도。"],
        "ru": ["склад"],
    })
    assert P30._binomial_pairs(stop) == frozenset(), P30._binomial_pairs(stop)
except AssertionError as exc:                            # 断言失败＝臂无效
    raise SystemExit("P30 v2.29 口径断言失败：%r" % (exc,))


def mutate(work):
    # ru 正文两次保留 bonded（母版「保税」已本地化）：同一术语两种写法
    p = H.lang_file(work, "ru")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nПроверьте bonded склад и bonded зону перед отправкой.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("P30", mutate, "ru 保留英文 bonded")]))
