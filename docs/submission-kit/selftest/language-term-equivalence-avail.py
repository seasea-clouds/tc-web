# -*- coding: utf-8 -*-
"""自检：P124 —— 「生物等效性」被译成本语「生物利用度」（概念近邻误译）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _append(work, lang, block):
    p = H.lang_file(work, lang, kind="regulation")
    body = H.body_of(p)
    H.write_body(p, body.rstrip("\n") + "\n\n" + block + "\n")


def mutate_en_avail(work):
    # REG321 fr 实证：母版说「生物等效性试验」，译文写成 biodisponibilité（生物利用度）
    _append(work, "zh", "第一百条　生物等效性试验应当按照本规范的要求开展。")
    _append(work, "en",
            "Article 100. Bioavailability studies shall be conducted in "
            "accordance with the requirements of this Regulation.")


def mutate_de_avail(work):
    # 同族另一语向：Bioverfügbarkeit 与 Bioäquivalenz 混用
    _append(work, "zh", "第一百零一条　生物等效性试验的数据应当完整保存。")
    _append(work, "de",
            "Artikel 101. Die Daten aus Studien zur Bioverfügbarkeit sind "
            "vollständig aufzubewahren.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P124", mutate_en_avail, "en 生物等效性→bioavailability", "regulation"),
        ("P124", mutate_de_avail, "de 生物等效性→Bioverfügbarkeit", "regulation"),
    ]))
