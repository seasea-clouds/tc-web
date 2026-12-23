# -*- coding: utf-8 -*-
"""自检：P50 —— CTA 末行缺终止标点"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # 末行去掉句号：页面上表现为句子没写完
    p = H.lang_file(work, "fr")
    body = H.body_of(p).rstrip("\n")
    if not body.endswith("."):
        raise RuntimeError("官方尺 fr 正文不是以句点结尾，注入点不成立")
    H.write_body(p, body[:-1] + "\n")


def _check_unit():
    """v1.70（A-10 阶段 3 回流）纯逻辑断言：si 本土句末 `෴` 放行。

    harness 的 red/green 两模式都表达不了「注入后放行」，故按 P10/P131 先例
    做成单元断言；同时锁死非 si 语向仍只认 P50_TERMINAL（si 专属扩展不泄漏）。
    """
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "p50u", Path(H.KIT) / "plugins" / "text-cta-terminal.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    si = mod._terminal_for("si")
    fr = mod._terminal_for("fr")
    return ("෴" in si and "." in si and "෴" not in fr and "." in fr)


if __name__ == "__main__":
    if not _check_unit():
        print("FAIL P50 单元断言（si ෴ 放行 / 非 si 不泄漏）失败")
        raise SystemExit(1)
    raise SystemExit(H.main([("P50", mutate, "fr 末行去掉句号")]))
