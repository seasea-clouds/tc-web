# -*- coding: utf-8 -*-
"""自检：P148 —— 条/章标记语种错配（bg 用俄语 Статья；cs 用英文 Chapter）"""
import importlib.util as _ilu
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    for _c in (_up / "_harness.py", _up / "submission-kit" / "selftest" / "_harness.py"):
        if _c.exists():
            sys.path.insert(0, str(_c.parent))
            break
    else:
        continue
    break
import _harness as H                                     # noqa: E402

NAME = "text-article-label-foreign.py"


def mutate(work):
    # bg 追加一条用俄语词形的条文标记
    p = H.lang_file(work, "bg", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nСтатья 99\u3000Настоящата наредба се прилага за всички "
                   "знания по традиционна китайска медицина.\n")


def mutate_chapter(work):
    """v3 臂：cs 追加一条用英文词形的章标记（母版对应「第X章」）。"""
    p = H.lang_file(work, "cs", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nChapter I Obecná ustanovení a rozsah působnosti.\n")


def _load_mod(tag):
    _draft = Path(__file__).resolve().parent.parent / "plugin" / NAME
    _src = _draft if _draft.exists() else Path(H.KIT) / "plugins" / NAME
    spec = _ilu.spec_from_file_location(tag, str(_src))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _check_ch_label():
    """v3 行为断言：章词归属表按语族共用登记，本语形不得被判为外来。"""
    mod = _load_mod("p148ch")
    # 外来形：cs/pl 写英文 Chapter 必须报（owners 有登记、本语向不在其中）
    for lang in ("cs", "pl", "de", "ru"):
        owners = mod._CH_LABEL.get("chapter")
        if not owners or lang in owners:
            return False
    # 本语形必须放行
    for lang, word in (("de", "kapitel"), ("cs", "kapitola"), ("ru", "глава"),
                       ("en", "chapter"), ("fr", "chapitre"), ("pl", "rozdział")):
        owners = mod._CH_LABEL.get(word)
        if owners is None or lang not in owners:
            return False
    # 块首识别：`Chapter I` 命中章标记；`Article 1` 归条标记口径、不算章标记
    if not mod._HEAD_CH.match("Chapter I Obecná ustanovení"):
        return False
    m2 = mod._HEAD_CH.match("Article 1 Za účelem")
    if not m2 or m2.group(1).casefold() in mod._CH_LABEL:
        return False
    return True


if __name__ == "__main__":
    if not _check_ch_label():
        sys.exit("FAIL P148 章标记词表断言失败")
    sys.exit(H.main([
        ("P148", mutate, "bg 条标记误用俄语 Статья", "regulation"),
        ("P148", mutate_chapter, "cs 章标记误用英文 Chapter", "regulation"),
    ]))
