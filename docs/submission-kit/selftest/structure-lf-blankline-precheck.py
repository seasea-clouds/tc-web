# -*- coding: utf-8 -*-
"""自检臂：P116 扩 insight 线（v1.81，K-08 实证）。
① insight 稿段间空行丢失（纯 LF 多行无空行）→ error；
② insight 稿 CRLF 注入 → error；
③ 干净基线归零。regulation 线两臂行为不变（回归）。"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _find_kit() -> Path:
    p = _HERE
    for _ in range(8):
        if (p / "submission-kit").is_dir():
            return p / "submission-kit"
        p = p.parent
    raise RuntimeError("未定位 submission-kit")


_KIT = _find_kit()
if str(_KIT) not in sys.path:
    sys.path.insert(0, str(_KIT))
sys.path.insert(0, str(_KIT / "selftest"))
import _harness as H                                     # noqa: E402

_PLUG = _HERE.parent / "plugins" / "structure-lf-blankline-precheck.py"
_spec = importlib.util.spec_from_file_location("p116_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def _direct() -> bool:
    ok = True
    if "insight" not in M.APPLIES_TO:
        print("  FAIL APPLIES_TO 未含 insight")
        ok = False
    src = "段落一。\n\n段落二。\n\n段落三。"
    import re
    glued = src.replace("\n\n", "\n")
    if not (glued.count("\n") >= 1 and not re.search(r"\n\s*\n", glued)):
        print("  FAIL 空行丢失形状判定失效")
        ok = False
    if not re.search(r"\n\s*\n", src):
        print("  FAIL 正常基线缺空行（测试串构造错误）")
        ok = False
    print("  %-4s P116 insight 扩域直测" % ("OK" if ok else "FAIL"))
    return ok


def mutate_blank(work):
    p = H.lang_file(work, "bg", "insight")
    body = H.body_of(p)
    H.write_body(p, body.replace("\n\n", "\n"))


def mutate_crlf(work):
    p = H.lang_file(work, "de", "insight")
    raw = p.read_bytes().decode("utf-8")
    p.write_bytes(raw.replace("\n", "\r\n").encode("utf-8"))


def mutate_reg(work):
    p = H.lang_file(work, "bg", "regulation")
    body = H.body_of(p)
    H.write_body(p, body.replace("\n\n", "\n"))


if __name__ == "__main__":
    d = _direct()
    r = H.main([
        ("P116", mutate_blank, "bg insight 段间空行丢失塌块", "insight"),
        ("P116", mutate_crlf, "de insight CRLF 落盘", "insight"),
        ("P116", mutate_reg, "bg regulation 空行丢失（回归）", "regulation"),
    ])
    raise SystemExit(0 if (d and r == 0) else 1)
