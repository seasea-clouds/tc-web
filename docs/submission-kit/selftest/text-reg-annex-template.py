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


def mutate_zh_no_source_word(work):
    """站方 11-29 回流：母版只说「附…模板」（无官方/下载语义），
    译语若把模板词整句删掉（真漏译），仍须报 R40——防线不削弱。"""
    for lg in _langs(work):
        if lg == "zh":
            body = ("导语。\n\n"
                    "背景。\n\n"
                    "公告附检验要求与声明模板两个附件，内容涵盖箱体完整性。\n\n"
                    "<!-- original -->\n\n"
                    "**第1条**　示例。")
        elif lg == "en":
            body = ("Intro.\n\n"
                    "Background.\n\n"
                    "Two annexes cover inspection requirements: body integrity, "
                    "weather tightness.\n\n"
                    "<!-- original -->\n\n"
                    "**Article 1** Sample.")
        else:
            body = ("Intro.\n\n"
                    "Background.\n\n"
                    "Annexes cover requirements only.\n\n"
                    "<!-- original -->\n\n"
                    "**Article 1** Sample.")
        H.write_body(H.lang_file(work, lg, "regulation"), body)


def mutate_sq_missing_template(work):
    """REG359 回流：sq 射程自检——母版含「附件+模板」，sq 删模板词须报 R40。
    补 shabllon/formular 词形后，用 sq 本语合法词写回应归绿；本臂注入 sq 整句
    删模板词形态，验证判据对 sq 仍有效（不是靠豁免放行）。"""
    for lg in _langs(work):
        if lg == "sq":
            body = ("Hyrje.\n\n"
                    "Sfond.\n\n"
                    "Aplikantët duhet të paraqesin kërkesën sipas aneksit, "
                    "pa asnjë material tjetër.\n\n"
                    "<!-- original -->\n\n"
                    "**Neni 1**  Shembull.")
        elif lg == "zh":
            body = ("导语。\n\n"
                    "背景。\n\n"
                    "附件模板按官方原文下载。\n\n"
                    "<!-- original -->\n\n"
                    "**第1条**　示例。")
        else:
            body = ("Intro.\n\n"
                    "Background.\n\n"
                    "Annex templates shall be downloaded from the official original text.\n\n"
                    "<!-- original -->\n\n"
                    "**Article 1**  Sample provision.")
        H.write_body(H.lang_file(work, lg, "regulation"), body)


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("R40", mutate_missing_sentence, "en B03 整句缺失", "regulation"),
        ("R40", mutate_no_source, "en B03 有模板无官方/原文/下载", "regulation"),
        ("R40", mutate_zh_no_source_word,
         "母版无官方词、译语删模板词仍报", "regulation"),
        ("R40", mutate_sq_missing_template,
         "REG359 sq 删模板词仍报（补词形后射程不缩）", "regulation"),
    ]))

