# -*- coding: utf-8 -*-
"""自检：F14 —— excerpt 超长 × 题录不一致互锁提示

注入：en excerpt 超长 + submission.json excerpt 漂移 → 必须报 F14；还原归零。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H  # noqa: E402

LONG_EN = ("This English excerpt deliberately exceeds the 185 character limit "
           "by repeating filler words and never condensing the regulation into one "
           "concise sentence suitable for the listing card summary view on the site.")


def mutate(work):
    en = H.lang_file(work, "en", "regulation")
    H.patch_fm(en, "excerpt", LONG_EN)
    H.patch_json(work, "excerpt",
                 "A drifted submission excerpt that does not match the en frontmatter.",
                 kind="regulation")


if __name__ == "__main__":
    raise SystemExit(H.main([("F14", mutate, "excerpt 超长且题录不一致", "regulation")]))
