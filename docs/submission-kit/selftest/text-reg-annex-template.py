# -*- coding: utf-8 -*-
"""自检：R40 —— 附件模板句整句漏译/截断"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _langs(work):
    root = H.article_root(work, "regulation") / "content"
    return sorted(p.name for p in root.iterdir() if p.is_dir())


def _fill(work, en_tail):
    for lg in _langs(work):
        if lg == "zh":
            body = ("导语。\n\n"
                    "背景。\n\n"
                    "境外申请人要注意两点：境外集团或其子公司拥有经认可的实验室，"
                    "经集团授权可以为申请人自检。附件模板按官方原文下载。\n\n"
                    "<!-- original -->\n\n"
                    "**第1条**　示例。")
        else:
            tail = en_tail if lg == "en" else (
                "Annex templates shall be downloaded from the official original text.")
            body = ("Intro paragraph.\n\n"
                    "Background paragraph.\n\n"
                    "Overseas applicants: the QMS inspection checks every item. "
                    + tail + "\n\n"
                    "<!-- original -->\n\n"
                    "**Article 1**  Sample provision.")
        H.write_body(H.lang_file(work, lg, "regulation"), body)


def mutate_missing_sentence(work):
    _fill(work, "False reports are punished under the Regulation.")


def mutate_no_source(work):
    _fill(work, "Annex templates are available for applicants.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R40", mutate_missing_sentence, "en B03 整句缺失", "regulation"),
        ("R40", mutate_no_source, "en B03 有模板无官方/原文/下载", "regulation"),
    ]))

