# -*- coding: utf-8 -*-
"""自检：R45 —— 法规正文 H2 与 frontmatter.title 首词语序互换

R45 为纯函数判据，本臂直接测 title_order_violation：
it/ro 旧语序判红，修正后判绿；CJK 无词间距语向跳过。
"""
import importlib.util
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))
_spec = importlib.util.spec_from_file_location(
    "r45", KIT / "plugins" / "parity-reg-title-body-order.py")
R45 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R45)


def _direct():
    ok = True
    cases = [
        # (语向, frontmatter.title, 正文 H2, 是否应报)
        ("it", "Disposizioni della Cina sulla protezione dei prodotti a indicazione geografica",
         "Cina Disposizioni sulla protezione dei prodotti a indicazione geografica", True),
        ("it", "Disposizioni della Cina sulla protezione dei prodotti a indicazione geografica",
         "Disposizioni della Cina sulla protezione dei prodotti a indicazione geografica", False),
        ("ro", "Regulamentul Chinei privind protecția produselor cu indicație geografică",
         "China Regulamentul privind protecția produselor cu indicație geografică", True),
        ("ro", "Regulamentul Chinei privind protecția produselor cu indicație geografică",
         "Regulamentul Chinei privind protecția produselor cu indicație geografică", False),
        ("en", "China Measures for the Protection of Geographical Indication Products",
         "China Measures for the Protection of Geographical Indication Products", False),
        ("en", "Measures of China for the Protection of Geographical Indication Products",
         "China Measures for the Protection of Geographical Indication Products", True),
        ("de", "China Maßnahmen zum Schutz geografischer Angaben",
         "China Maßnahmen zum Schutz geografischer Angaben", False),
        ("fr", "Dispositions de la Chine sur la protection des produits à indication géographique",
         "Dispositions de la Chine sur la protection des produits à indication géographique", False),
        ("ja", "中国地理的表示製品保護弁法", "中国地理的表示製品保護弁法", False),
        ("zh", "中国地理标志产品保护办法", "地理标志产品保护办法", False),
        # 站方 11-29 回流：H2 冠词 + 短词干不得误报
        ("hu", "Kínai vámigazgatósági rendelet a behozott élelmiszerekről",
         "A Kínai Népköztársaság Vámigazgatóságának rendelete (249. sz.)", False),
        ("ne", "चीनको कच्चा औषध आयात सम्बन्धी प्रावधान",
         "कच्चा औषध आयात सम्बन्धी प्रावधान", False),
        ("", "", "", False),
    ]
    for lang, title, h2, want in cases:
        got = bool(R45.title_order_violation(title, h2, lang))
        good = got == want
        print("  %-4s %-4s %-45s report=%s want=%s"
              % ("OK" if good else "FAIL", lang or "-", h2[:45], got, want))
        ok &= good
    return ok


def main():
    ok = _direct()
    print("%s：%s" % (Path(sys.argv[0]).name, "OK" if ok else "FAIL"))
    return 0 if ok else 1


import _harness as H                                     # noqa: E402


if __name__ == "__main__":
    H.script_main(main, sys.argv[1:])
