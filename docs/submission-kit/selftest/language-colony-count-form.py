# -*- coding: utf-8 -*-
"""自检：P183 —— 菌落总数被写成细菌/微生物总数"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate_da_bakterietal(work):
    # da：「菌落总数」应为 samlet kimtal，不是 samlet bakterietal
    p = H.lang_file(work, "da", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nGrænsen gælder for den samlede bakterietal i produktet.\n")


def mutate_el_bacteria(work):
    # el：应为 συνολικός αριθμός αποικιών（菌落），不是 βακτηρίων（细菌）
    p = H.lang_file(work, "el", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nΤο όριο αφορά τον συνολικό αριθμό βακτηρίων.\n")


def mutate_tr_bacteria(work):
    # tr：应为 toplam koloni sayısı，不是 toplam bakteri sayısı
    p = H.lang_file(work, "tr", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nSınır toplam bakteri sayısı için geçerlidir.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P183", mutate_da_bakterietal, "da 菌落总数写成总菌数", "insight"),
        ("P183", mutate_el_bacteria, "el 菌落总数写成细菌总数", "insight"),
        ("P183", mutate_tr_bacteria, "tr 菌落总数写成总细菌数", "insight"),
    ]))