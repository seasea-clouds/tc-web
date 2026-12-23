# -*- coding: utf-8 -*-
"""工具级自检臂：v2.30 S08 锚语落在标题块的标注探针。

对应 `submission-kit/tools/audit_prep.py` 的 `_heading_anchor_scan`。
只读标注，不 emit error，故本臂验证四件事：

1. 注入报红：锚语落在 zh 标题块（`#` 开头）时必须出 suspects 行，
   且行内含契约 id、块号 bNN 与「照抄契约词形」简报要求；anchors.md
   用的 notes dict 必须把该块号标进对应契约 id。
2. 还原转绿：同一锚语只出现在正文块（S08 常态射程）时不出标注——
   否则探针会在每篇审校里刷屏，逼出假红。
3. 锚语不在母版：契约未激活（非本篇契约），不标。
4. require 缺失契约与纯词形契约都标注；terms 显式传入零 IO。
"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
for p in (str(KIT), str(KIT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from audit_prep import _heading_anchor_scan  # noqa: E402

CASES = []


def chk(name, cond, detail=""):
    CASES.append((name, bool(cond), str(detail)))


ZH_BS = [
    "进口宠物食品归类决定直接影响检测项目。",   # b01 正文块（含锚语，常态）
    "## 归类决定",                              # b02 标题块（含锚语——本轮缺陷形状）
    "海关按归类决定出具证书。",                 # b03 正文块
]
ZH_BODY = "\n".join(ZH_BS)

TERMS = [
    {"id": "body:a1-classification-decision",
     "zh": "归类决定",
     "require": {"en": ["classification decision"], "ja": ["分類決定"]}},
]

# ---- 1 注入报红 ----
sus, notes = _heading_anchor_scan(ZH_BODY, ZH_BS, terms=TERMS)
chk("标题块锚语出 1 行 suspects", len(sus) == 1, str(sus))
chk("suspects 行含契约 id", sus and "body:a1-classification-decision" in sus[0])
chk("suspects 行含块号 b02", sus and "b02" in sus[0])
chk("suspects 行含照抄词形简报", sus and "照抄" in sus[0])
chk("notes 把 b02 标进契约", notes.get(1) == ["body:a1-classification-decision"],
    str(notes))
chk("正文块 b01 不进 notes", 0 not in notes)

# ---- 2 还原转绿：锚语只在正文块（S08 常态射程）不标 ----
sus2, notes2 = _heading_anchor_scan(ZH_BODY, [ZH_BS[0], ZH_BS[2]],
                                    terms=TERMS)
chk("无标题块锚语 0 行 suspects", sus2 == [], str(sus2))
chk("无标题块锚语 notes 空", notes2 == {})

# ---- 3 锚语不在母版：契约未激活，不标 ----
sus3, notes3 = _heading_anchor_scan("本篇正文不含该锚语。", ["## 其他标题"],
                                    terms=TERMS)
chk("锚语不在母版 0 行", sus3 == [] and notes3 == {})

# ---- 4 纯词形契约（无 require 键）同样标注 ----
TERMS_WORD = [{"id": "body:word-only", "zh": "归类决定"}]
sus4, _ = _heading_anchor_scan(ZH_BODY, ZH_BS, terms=TERMS_WORD)
chk("词形契约也标注", len(sus4) == 1 and "词形" in sus4[0], str(sus4))

# ---- 5 多契约同块：notes 合并多 id ----
TERMS2 = TERMS + [{"id": "body:second", "zh": "归类决定"}]
sus5, notes5 = _heading_anchor_scan(ZH_BODY, ZH_BS, terms=TERMS2)
chk("多契约同块出 2 行", len(sus5) == 2, str(sus5))
chk("notes 合并 2 个 id", notes5.get(1) ==
    ["body:a1-classification-decision", "body:second"], str(notes5))

# ---- 6 terms=None 且库不可用/异常时静默降级（空返回，不崩）----
sus6, notes6 = _heading_anchor_scan(ZH_BODY, ZH_BS, terms=[])
chk("terms=[] 静默返回空", sus6 == [] and notes6 == {})

fails = 0
for name, ok, detail in CASES:
    print("  %-4s %s %s" % ("OK" if ok else "FAIL", name, detail))
    if not ok:
        fails += 1
print("S08 标题块锚语探针：%d 个用例，FAIL %d" % (len(CASES), fails))
raise SystemExit(1 if fails else 0)
