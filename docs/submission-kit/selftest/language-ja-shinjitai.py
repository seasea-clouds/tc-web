# -*- coding: utf-8 -*-
"""自检臂：L09 v1.92 简体字表扩充（K-11 实证）。
正注入：ja insight 稿含 档(U+6863)/适(U+9002) → error。
负断言（直测）：新十字全在表内；强/制/適/国/学 不在表内（日文合法形不误报）；
run() 对纯日文正文零命中、对「設備档案」「不适合」命中并报 档/适。"""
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

_PLUG = _HERE.parent / "plugins" / "language-ja-shinjitai.py"
_spec = importlib.util.spec_from_file_location("l09_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


class _Art:
    slug = "t"
    parsed = {"ja": True}

    def __init__(self, body, fm=None):
        self._b = body
        self._fm = fm or {"title": "", "excerpt": ""}

    def fm(self, lg):
        return self._fm

    def body(self, lg):
        return self._b


class _View:
    def __init__(self, arts):
        self.articles = arts


def _run_on(body, fm=None):
    out = []
    M.run(_View([_Art(body, fm)]), lambda r, s, t, m: out.append((r, s, t, m)))
    return out


def _direct() -> bool:
    ok = True
    # 1. 新增十字全在表内（真实码位：档祛们她它让极历丰墙适）
    for ch in "\u6863\u795b\u4eec\u5979\u5b83\u8ba9\u6781\u5386\u4e30\u5899\u9002":
        if ch not in M.JA_SIMPLIFIED_ONLY:
            print("  FAIL 新字未入表:", hex(ord(ch)))
            ok = False
    # 2. 不收字：强（签署栏歧义）、制/適（日文同形/正形）、国/学（共用新字体）
    for ch in "\u5f3a\u5236\u9069\u56fd\u5b66":
        if ch in M.JA_SIMPLIFIED_ONLY:
            print("  FAIL 误收合法字:", hex(ord(ch)))
            ok = False
    # 3. run() 纯日文零命中
    clean = "設備台帳と記録の保全、不適合項目の手当て、壁面の点検。"
    if _run_on(clean):
        print("  FAIL 纯日文被误报")
        ok = False
    # 4. run() 缺陷形命中并报出 档/适
    bad = "設備档案と維持記録、不适合の場合。一档違えば日程が滑る。"
    got = _run_on(bad)
    if not got or ("档" not in got[0][3]) or ("适" not in got[0][3]):
        print("  FAIL 档/适 未命中")
        ok = False
    # 5. frontmatter 射程：title 含 祛 也报
    got = _run_on("本文はクリーン。", {"title": "祛斑と美白", "excerpt": ""})
    if not got or "祛" not in got[0][3]:
        print("  FAIL frontmatter 祛 未命中")
        ok = False
    print("  %-4s L09 v1.92 字表扩充直测" % ("OK" if ok else "FAIL"))
    return ok


def mutate_ja(work):
    p = H.lang_file(work, "ja", "insight")
    body = H.body_of(p).rstrip("\n")
    H.write_body(p, body + "\n\n設備档案の整備で不适合が生じた。\n")


if __name__ == "__main__":
    d = _direct()
    r = H.main([
        ("L09", mutate_ja, "ja insight 混 档/适 简体字报 error", "insight"),
    ])
    raise SystemExit(0 if (d and r == 0) else 1)
