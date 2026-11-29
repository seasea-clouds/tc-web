# -*- coding: utf-8 -*-
"""自检：M04 —— 日期不存在（含 REG313 法规线 1800 下界行为断言）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    H.patch_json(work, "date", "2026-13-45")


def _assert_reg_date_behavior():
    """REG313 回流：法规 1997 合法、无效日期仍拒、博客 2000 下界不变。"""
    import importlib.util
    here = Path(__file__).resolve()
    draft = here.parent.parent / "plugin" / "frontmatter-date-valid.py"
    root = None
    for p in here.parents:
        if (p / "submission-kit" / "plugins" / "frontmatter-date-valid.py").exists():
            root = p
            break
    plug = draft if draft.exists() else (
        root / "submission-kit" / "plugins" / "frontmatter-date-valid.py")
    sp = importlib.util.spec_from_file_location("m04_date_behavior", str(plug))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    # 法规线：1997 发布、2016 修订合法；更早但真实的 1800 也合法
    for good in ("1997-01-03", "2016-06-19", "1800-01-01", "2100-12-31"):
        if not m._valid_reg_date(good):
            raise SystemExit("M04 法规线合法日期被拒: %s" % good)
    # 法规线：无效日历 / 越界仍拒
    for bad in ("2026-13-45", "1700-01-01", "2200-01-01", "1997-1-3", "abc"):
        if m._valid_reg_date(bad):
            raise SystemExit("M04 法规线非法日期被放行: %s" % bad)
    # 博客线：2000 下界不变（1997 仍非法）
    if m.valid_iso_date("1997-01-03"):
        raise SystemExit("M04 博客线下界被错误放宽")
    if not m.valid_iso_date("2020-01-01"):
        raise SystemExit("M04 博客线合法日期被拒")
    print("M04 法规线 1800 下界行为断言 10/10 PASS")


if __name__ == "__main__":
    _assert_reg_date_behavior()
    raise SystemExit(H.main([("M04", mutate, "题录 date 改成 2026-13-45")]))
