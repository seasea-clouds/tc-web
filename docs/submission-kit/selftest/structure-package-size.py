# -*- coding: utf-8 -*-
"""自检：S06 —— 单语 mdx 超过 100 KB。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    art = H.article_root(work, "insight")
    p = next((art / "content" / "en").glob("*.mdx"))
    p.write_bytes(p.read_bytes() + b"\n\n" + b"x" * (110 * 1024) + b"\n")


def _assert_dynamic_limit():
    """REG337 回流：动态上沿 max(7万, 母版×5.1) 行为断言。"""
    import importlib.util
    _here = Path(__file__).resolve()
    _draft = _here.parent.parent / "plugin" / "structure-package-size.py"
    _root = None
    for _p in _here.parents:
        if (_p / "submission-kit" / "plugins" / "structure-package-size.py").exists():
            _root = _p
            break
    _plug = _draft if _draft.exists() else (
        _root / "submission-kit" / "plugins" / "structure-package-size.py")
    sp = importlib.util.spec_from_file_location("s06_behavior", str(_plug))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    cases = [
        (29302, 149440),   # REG337 母版 2.9万 → 上沿 14.9万，en 10.7万放行
        (5000, 70000),     # 短篇固定下限 7万
        (20000, 102000),   # 中等篇幅 20k×5.1
    ]
    for master_vis, exp in cases:
        got = m._visible_limit(master_vis)
        if got != exp:
            raise SystemExit("S06 动态上沿断言失败: %d got=%d exp=%d"
                             % (master_vis, got, exp))
    # 粘 HTML：母版 2.9万 而译语 11万 无关文本 → 仍超上沿（15万）需报
    if m._visible_limit(29000) >= 200000:
        raise SystemExit("S06 动态上沿失控")
    print("S06 动态上沿断言 3/3 PASS")


if __name__ == "__main__":
    _assert_dynamic_limit()
    raise SystemExit(H.main([("S06", mutate, "en mdx 追加 110KB")]))
