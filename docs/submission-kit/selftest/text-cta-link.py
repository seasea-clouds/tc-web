# -*- coding: utf-8 -*-
"""自检：B09 v1.2 —— 报点带 CTA 行原文与对照表来源。

注入臂保留（URL 错注入报红，H.main 红绿对）；v1.2 新增单元臂直调 run，
断言三类报错文案都带「CTA 行：<原文>」位置与「phrase-block cta-text」
对照表来源（FEEDBACK 2026-12-12 回流：多篇复发里写手拿到报错仍要翻
glossary 才知道正形从哪来、错在哪行）。法规线豁免与缺链接文案不变。
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_HERE = Path(__file__).resolve()
_DRAFT = _HERE.parent.parent / "plugin" / "text-cta-link.py"
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / "text-cta-link.py").exists():
        _KIT = _up / "submission-kit"
        break
_PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / "text-cta-link.py"
                                          if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "fr")
    b = H.body_of(p)
    assert "](/fr/packages/)" in b, b[-300:]
    H.write_body(p, b.replace("](/fr/packages/)", "](/fr/packages-old/)"))


def _load():
    sp = importlib.util.spec_from_file_location("b09_arm_plugin", str(_PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _unit():
    m = _load()
    m.phrase_block = lambda view, name: {
        "fr": [("Contactez-nous",)],
        "en": [("Contact us",)],
    }  # mock 对照表：de 未登记

    class _Art:
        slug = "unit-b09"
        kind = "insight"
        langs = ["fr", "en", "de"]

        def body(self, lg):
            if lg == "fr":
                return ("正文。\n\n[Contactez-nous](/fr/packages-old/)")
            if lg == "en":
                return ("正文。\n\n[contact us](/en/packages/)")
            return ("正文。\n\n[Contact us](/de/packages/)")

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, tag, msg):
        out.append((rule, sev, tag, msg))

    m.run(_View(), emit)
    msgs = [x[3] for x in out if x[0] == "B09"]
    fails = []

    def chk(name, cond, detail=""):
        print("  %-4s %s %s" % ("OK" if cond else "FAIL", name, detail))
        if not cond:
            fails.append(name)

    # ① URL 错（fr）：文案带 CTA 行原文
    u = [x for x in msgs if "packages-old" in x]
    chk("URL 错报 1 条", len(u) == 1, str(u))
    chk("URL 错文案带 CTA 行位置",
        u and "CTA 行：[Contactez-nous](/fr/packages-old/)" in u[0],
        repr(u[0][:90] if u else ""))
    # ② 文字错（en 小写 contact us）：带对照表来源＋位置
    t = [x for x in msgs if "应为" in x]
    chk("文字错报 1 条", len(t) == 1, str(t))
    chk("文字错文案带对照表来源",
        t and "phrase-block cta-text 本语对照" in t[0],
        repr(t[0][:90] if t else ""))
    chk("文字错文案带 CTA 行位置",
        t and "CTA 行：" in t[0])
    # ③ 未翻译且无登记（de）：提示维护者补词行
    n = [x for x in msgs if "未翻译" in x]
    chk("未翻译报 1 条", len(n) == 1, str(n))
    chk("未翻译文案带补词行提示",
        n and "补 phrase-block cta-text 词行" in n[0],
        repr(n[0][:90] if n else ""))
    # ④ 报点 rule/severity 不变（red 通道兼容）
    chk("rule 与 severity 不变",
        all(x[0] == "B09" and x[1] == "error" for x in out))
    return fails


if __name__ == "__main__":
    if "--unit" in sys.argv:
        f = _unit()
        print("B09 单元臂：%s" % ("FAIL %d" % f if f else "全部 OK"))
        raise SystemExit(1 if f else 0)
    rc = H.main([("B09", mutate,
                  "结尾 10 行内必须有一个 `[<本语 Contact us>](/<lang>/packages/)`；"
                  "法规线豁免。v1.2 报点带 CTA 行原文与对照表来源。")])
    print("--- 单元臂 ---")
    f2 = _unit()
    sys.exit(rc or (1 if f2 else 0))
