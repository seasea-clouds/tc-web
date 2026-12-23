# -*- coding: utf-8 -*-
"""自检：R26 —— 法规标题不得写成文号式堆叠"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

KIT = Path(__file__).resolve().parents[1]
# v2（第四批前修）：exec 正式插件而非 tmp/rule-draft 草稿——草稿是导入前
# 的过程产物，归档后臂就成了断臂（2026-12-06 实测 FileNotFoundError）。
# title_violations 在正式插件里同名存在，直测正式源码才是稳定契约。
_spec = importlib.util.spec_from_file_location(
    "r26mod", KIT / "plugins" / "frontmatter-reg-title-stack.py")
R26 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R26)


def mutate(work):
    # v2：注入点改为译语（en）标题的文号式堆叠；zh 官方题名豁免
    p = H.lang_file(work, "en", kind="regulation")
    H.patch_fm(p, "title",
               "GACC Decree 284 Import Export Cosmetics Inspection Measures")


def _direct():
    ok = True
    cases = [
        # (标题, 是否应判违规)
        ("China's Inspection and Quarantine Measures for Imported and Exported Cosmetics", False),
        ("中华人民共和国海关进出口化妆品检验检疫监督管理办法", False),
        ("GACC Decree 284 Import Export Cosmetics Inspection Measures", True),
        ("GACC Besluit 284 Cosmetic maatregelen", True),
        ("Asetus 284 tuontitarkastuksesta", True),
        # REG346 v3：修订年份不是文号，decree 词干 + 年份不报
        ("Lääkinnällisten laitteiden asetus (2021, muutettu)", False),
        ("Uredba o nadzoru (2021, izmjena)", False),
        ("Asetus 739 tuontitarkastuksesta", True),
    ]
    for title, want_bad in cases:
        bad = bool(R26.title_violations(title))
        good = bad == want_bad
        print("  %-4s %-55s flagged=%s want=%s"
              % ("OK" if good else "FAIL", title[:55], bad, want_bad))
        ok &= good
    return ok


if __name__ == "__main__":
    rc = H.main([("R26", mutate, "zh 标题写成 GACC Decree 284 文号式堆叠")])
    sys.exit(0 if rc == 0 and _direct() else 1)
