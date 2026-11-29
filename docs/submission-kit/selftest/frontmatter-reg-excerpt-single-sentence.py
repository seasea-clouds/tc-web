# -*- coding: utf-8 -*-
"""自检：R28 —— 法规 excerpt 须为单句（序数点 / 缩写点豁免）

说明：官方样例 template/regulation 的 ja/ko 摘录本就是两句形状，管线基线不为
本条判红，故本臂以纯函数直测为主：多句堆叠必须判红，单句（含序数点、缩写点）
必须放行。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location(
    "r28", KIT / "plugins" / "frontmatter-reg-excerpt-single-sentence.py")
R28 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R28)


def _direct():
    ok = True
    # (摘要, 是否含多余句末标点, 语向)
    cases = [
        # 单句：含 fi/hr/sr 日期序数点与 br./No. 缩写点，均应豁免
        ("Asetus 284, voimassa 1. joulukuuta 2026, siirtää tarkastuksen määränpäähän.", False, "fi"),
        ("Uredba br. 284 od 1. prosinca 2026 prenosi uvoznu kontrolu.", False, "hr"),
        ("Уредба № 284 од 1. децембра 2026 преноси контролу.", False, "sr"),
        ("Decree No. 284, effective 1 December 2026, moves inspection to the destination.", False, "en"),
        # v2（REG298）：本语题录缩写点豁免，按 lang 生效
        ("Съобщение № 126 от 2021 г. изисква персонал.", False, "bg"),
        ("Anuncio n.º 126 de 2021 de la NMPA: una sola frase.", False, "es"),
        ("Oznámení č. 126/2021: jedna věta.", False, "cs"),
        ("Obvestilo št. 126/2021: en stavek.", False, "sl"),
        ("Обавештење бр. 126/2021: једна реченица.", False, "sr"),
        ("Tangazo la NMPA Na. 126/2021: sentensi moja.", False, "sw"),
        ("NMPA सूचना नं. 126/2021: एक वाक्य।", False, "ne"),
        # v3（REG301 hy）：U+2024 单点引导符也是句读，内部出现即多句
        ("Մեկ նախադասություն։", False, "hy"),
        ("Առաջին մասը․ երկրորդ մասը.", True, "hy"),
        # 两句堆叠：除结尾外还有一个句末标点
        ("Uredba br. 284 od 1. prosinca 2026 prenosi kontrolu. Drugi opis odredbi.", True, "hr"),
        ("第一条规定明确检验地点。第二条明确样品免检安排。", True, "zh"),
        # 本语缩写表不得全球放宽：en 的 n. 不是缩写，仍是多句
        ("Notice n. 126 applies. A second sentence follows.", True, "en"),
    ]
    for excerpt, want_bad, lang in cases:
        bad = bool(R28.extra_sentence_marks(excerpt, lang))
        good = bad == want_bad
        print("  %-4s [%s] %-58s multi=%s want=%s"
              % ("OK" if good else "FAIL", lang, excerpt[:58], bad, want_bad))
        ok &= good
    return ok


def main():
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if _direct() else "FAIL"))
    return 0 if _direct() else 1


if __name__ == "__main__":
    sys.exit(main())
