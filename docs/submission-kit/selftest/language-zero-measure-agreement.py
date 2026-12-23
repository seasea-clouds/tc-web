# -*- coding: utf-8 -*-
"""自检：P164 —— 数词短语定冠词与中心名词性数不一致"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # es：El cero visitas（阳性单数冠词 el 配阴性复数 visitas）
    p = H.lang_file(work, "es")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nEl cero visitas significa otra cosa.\n")


if __name__ == "__main__":
    raise SystemExit(H.main([("P164", mutate, "es 写 El cero visitas")]))
