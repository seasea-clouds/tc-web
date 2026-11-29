# -*- coding: utf-8 -*-
"""自检：R42 —— 可不提交被译成禁止提交"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _langs(work):
    root = H.article_root(work, "regulation") / "content"
    return sorted(p.name for p in root.iterdir() if p.is_dir())


def _fill(work, bad_lang, bad_text):
    for lg in _langs(work):
        if lg == "zh":
            tail = "符合认可条件的，可不提交本条第（二）和（三）项内容。"
        elif lg == bad_lang:
            tail = bad_text
        else:
            tail = "Eligible applicants may omit items (II) and (III) of this article."
        body = ("Intro paragraph.\n\n"
                "Background paragraph.\n\n"
                + tail + "\n\n"
                "<!-- original -->\n\n"
                "**Article 1**  Sample provision.")
        H.write_body(H.lang_file(work, lg, "regulation"), body)


def mutate_it(work):
    _fill(work, "it", "I punti (II) e (III) non devono essere presentati.")


def mutate_de(work):
    _fill(work, "de", "Die Punkte (II) und (III) dürfen nicht vorgelegt werden.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R42", mutate_it, "it B35 non devono", "regulation"),
        ("R42", mutate_de, "de B35 dürfen nicht", "regulation"),
    ]))

