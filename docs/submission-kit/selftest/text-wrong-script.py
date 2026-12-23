# -*- coding: utf-8 -*-
"""自检臂：P56 v1.81 Brahmic 交叉升档（K-08 实证）。
正注入：si insight 稿混孟加拉词 → error；hi insight 稿混 Mc 元音附标 া → error。
负断言（直测）：danda ।（Po）不收、bn 稿孟加拉自脚本不收、en 稿 CJK 不进本臂。
regulation 线原口径回归：hi 稿混孟加拉仍 error（is_reg 档）。"""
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

_PLUG = _HERE.parent / "plugins" / "text-wrong-script.py"
_spec = importlib.util.spec_from_file_location("p56_draft", str(_PLUG))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def _direct() -> bool:
    ok = True
    # 1. si × BENGALI 字母命中（K-08 形状）
    if not M._brahmi_cross_hits("පරිচ্ছেද නව", "si"):
        print("  FAIL si×BENGALI 未命中")
        ok = False
    # 2. hi × BENGALI Mc 元音附标（O1 形状：डेट + 孟加拉 া U+09BE）
    hits = M._brahmi_cross_hits("\u0921\u0947\u091F\u09BE", "hi")
    if not hits or hits[0][1] != "\u09BE":
        print("  FAIL hi×Mc া 未命中")
        ok = False
    # 3. danda（Po）不收——bn/ne/hi 共享句末标点；但同串里的孟加拉字母仍收
    if M._brahmi_cross_hits("।", "si"):
        print("  FAIL danda 被误收")
        ok = False
    if not M._brahmi_cross_hits("এটা ঠিক।", "si"):
        print("  FAIL 孟加拉字母+danda 串未命中字母部分")
        ok = False
    # 4. 本脚本自身不收：bn 稿孟加拉、hi 稿天城（含 matra/组合符）
    if M._brahmi_cross_hits("পরিশিষ্ট", "bn"):
        print("  FAIL bn 自脚本被误收")
        ok = False
    if M._brahmi_cross_hits("उदाहरण", "hi"):
        print("  FAIL hi 自脚本被误收")
        ok = False
    # 5. 非婆罗米语向不进本臂（en 走原 warning 档）
    if M._brahmi_cross_hits("测试", "en"):
        print("  FAIL en 进了婆罗米臂")
        ok = False
    # 6. si 稿混天城 matra（Mn）应命中
    if not M._brahmi_cross_hits("किताब", "si"):
        print("  FAIL si×DEVANAGARI matra 未命中")
        ok = False
    print("  %-4s P56 v1.81 Brahmic 升档直测" % ("OK" if ok else "FAIL"))
    return ok


def mutate_si(work):
    p = H.lang_file(work, "si", "insight")
    body = H.body_of(p).rstrip("\n")
    H.write_body(p, body + "\n\nපරිচ্ছেද එකතු කිරීම.\n")


def mutate_hi(work):
    p = H.lang_file(work, "hi", "insight")
    body = H.body_of(p).rstrip("\n")
    H.write_body(p, body + "\n\nयह \u0921\u0947\u091F\u09BE परीक्षण है।\n")


def mutate_reg(work):
    p = H.lang_file(work, "si", "regulation")
    body = H.body_of(p).rstrip("\n")
    H.write_body(p, body + "\n\nපරිচ্ছেද එකතු කිරීම.\n")


if __name__ == "__main__":
    d = _direct()
    r = H.main([
        ("P56", mutate_si, "si insight 混孟加拉词身升 error", "insight"),
        ("P56", mutate_hi, "hi insight 混 Mc া 升 error", "insight"),
        ("P56", mutate_reg, "si regulation 混孟加拉（回归）", "regulation"),
    ])
    raise SystemExit(0 if (d and r == 0) else 1)
