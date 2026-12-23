# -*- coding: utf-8 -*-
"""自检：P184 —— 罗曼语系逗号直连疑问词（comma splice）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate_es_comma_question(work):
    # es：提问义线索词 + 逗号 + 疑问词（应为冒号）
    p = H.lang_file(work, "es", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLa autoridad pregunta, cuál producto se analiza.\n")


def mutate_fr_comma_question(work):
    # fr：demande + 逗号 + quel
    p = H.lang_file(work, "fr", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLe rapport demande, quel produit a été testé.\n")


def mutate_it_comma_question(work):
    # it：domanda + 逗号 + quale
    p = H.lang_file(work, "it", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLa domanda è una sola, quale prodotto viene testato.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P184", mutate_es_comma_question, "es 逗号直连 cuál", "insight"),
        ("P184", mutate_fr_comma_question, "fr 逗号直连 quel", "insight"),
        ("P184", mutate_it_comma_question, "it 逗号直连 quale", "insight"),
    ]))