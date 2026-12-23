# -*- coding: utf-8 -*-
"""自检：P142 —— 概念锚块内的既定语顶替"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _harness as H                                     # noqa: E402

ZH = "非自愿许可由国务院知识产权行政部门依职权决定。"
OTHER = {
    "en": "A compulsory licence under this Regulation is granted by the "
          "competent authority of the State Council.",
    "de": "Eine Zwangslizenz nach dieser Verordnung wird von der zuständigen "
          "Behörde des Staatsrates erteilt.",
    "ru": "Принудительная лицензия по настоящему Положению выдаётся "
          "компетентным органом Государственного совета.",
    "fr": "Une licence obligatoire au titre du présent règlement est "
          "accordée par l'autorité compétente du Conseil des affaires d'État.",
}


def _append(path, para):
    H.write_body(path, H.body_of(path).rstrip("\n") + "\n\n" + para + "\n")


def mutate(work):
    _append(H.lang_file(work, "zh", kind="regulation"), ZH)
    for lg, para in OTHER.items():
        try:
            p = H.lang_file(work, lg, kind="regulation")
        except Exception:                                # noqa: BLE001
            continue
        if p.exists():
            _append(p, para)
            return


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P142", mutate, "译语把「非自愿许可」写成强制许可既定语", "regulation"),
    ]))


