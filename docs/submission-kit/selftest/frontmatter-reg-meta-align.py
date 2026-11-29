# -*- coding: utf-8 -*-
"""自检：R23 —— 逐语 frontmatter 与题录对齐（含 REG313 法规日期 1800 下界）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # fr 的 status 落成 draft，题录是 in_force：标签与数据源分叉
    p = H.lang_file(work, "fr", kind="regulation")
    H.patch_fm(p, "status", "draft")


def _assert_reg_date_behavior():
    """REG313：R23 逐语日期校验与 M04 同口径（1800 下界），无效日历仍拒。"""
    import importlib.util
    here = Path(__file__).resolve()
    draft = here.parent.parent / "plugin" / "frontmatter-reg-meta-align.py"
    root = None
    for p in here.parents:
        if (p / "submission-kit" / "plugins" / "frontmatter-reg-meta-align.py").exists():
            root = p
            break
    plug = draft if draft.exists() else (
        root / "submission-kit" / "plugins" / "frontmatter-reg-meta-align.py")
    sp = importlib.util.spec_from_file_location("r23_date_behavior", str(plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    for good in ("1997-01-03", "2016-10-01", "1800-01-01", "2100-12-31"):
        if not m._valid_reg_date(good):
            raise SystemExit("R23 法规线合法日期被拒: %s" % good)
    for bad in ("2026-13-45", "1700-01-01", "2200-01-01", "1997-1-3"):
        if m._valid_reg_date(bad):
            raise SystemExit("R23 法规线非法日期被放行: %s" % bad)
    print("R23 法规线日期 1800 下界行为断言 8/8 PASS")


if __name__ == "__main__":
    _assert_reg_date_behavior()
    raise SystemExit(H.main([("R23", mutate, "fr status 与题录不一致")]))
