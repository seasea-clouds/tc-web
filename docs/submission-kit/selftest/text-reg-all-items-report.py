# -*- coding: utf-8 -*-
"""自检：R41 —— 全项目检验报告被缩成部分项目"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _langs(work):
    root = H.article_root(work, "regulation") / "content"
    return sorted(p.name for p in root.iterdir() if p.is_dir())


def _fill(work, target):
    for lg in _langs(work):
        if lg == "zh":
            body = ("导语。\n\n"
                    "背景。\n\n"
                    "申请产品注册时提交的自检报告应当是符合产品技术要求的全项目检验报告。\n\n"
                    "<!-- original -->\n\n"
                    "**第1条**　示例。")
        elif lg == "en":
            body = ("Intro paragraph.\n\n"
                    "Background paragraph.\n\n"
                    + target + "\n\n"
                    "<!-- original -->\n\n"
                    "**Article 1**  Sample provision.")
        else:
            body = ("Intro paragraph.\n\n"
                    "Background paragraph.\n\n"
                    "The registration report must be a full testing report covering "
                    "all items of the product technical requirements.\n\n"
                    "<!-- original -->\n\n"
                    "**Article 1**  Sample provision.")
        H.write_body(H.lang_file(work, lg, "regulation"), body)


def mutate_partial(work):
    _fill(work, "The report shall be a partial testing report.")


def mutate_missing_all(work):
    _fill(work, "The report shall cover the tested items of this product.")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R41", mutate_partial, "en B22 partial testing report", "regulation"),
        ("R41", mutate_missing_all, "en B22 缺全量限定", "regulation"),
    ]))

