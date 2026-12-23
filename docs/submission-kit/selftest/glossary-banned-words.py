# -*- coding: utf-8 -*-
"""自检：P43 —— 禁用译法（词形合法但概念用错）

夹具自带隔离禁用条款（lang=fr，整篇匹配），不读共享库。
v1.95：注入臂验证报红与还原归零；单元臂直调 _glossary_banned_check 断言
zh 锚条款的对账读数（锚块外命中进报点，偏差显式化）。
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_HERE = Path(__file__).resolve()
_DRAFT = _HERE.parent.parent / "plugin" / "glossary-banned-words.py"
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / "glossary-banned-words.py").exists():
        _KIT = _up / "submission-kit"
        break
_PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / "glossary-banned-words.py"
                                          if _KIT else None)

GL = {
    "version": "selftest",
    "banned": [{
        "id": "selftest-banned",
        "lang": "fr",
        "terms": ["guichet douanier"],
    }],
}

GL_ANCHOR = {
    "version": "selftest-anchor",
    "banned": [{
        "id": "selftest-anchor-banned",
        "lang": "fr",
        "zh": "海关窗口",
        "terms": ["guichet douanier"],
    }],
}


def mutate(work):
    # 注入合法词组但概念错位（「海关窗口」代替「海关」）：拼写与语法都没问题
    p = H.lang_file(work, "fr")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLe guichet douanier reste fermé le week-end.\n")


def _load_mod(name):
    sp = importlib.util.spec_from_file_location(name, str(_PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_anchor_reconcile():
    """zh 锚条款：锚块 1 处 + 锚块外 2 处 → 报点含对账读数（全篇 3 处/射程外 2 处）。"""
    from plugins._glossary import _glossary_banned_check
    body = ("Bloc un parle de 海关窗口 avec le guichet douanier fermé.\n\n"
            "Bloc deux sans aucun terme sensible.\n\n"
            "Bloc trois mentionne aussi le guichet douanier ailleurs.\n\n"
            "Bloc quatre évoque le guichet douanier une troisième fois.")
    parsed = {
        "fr": ({"title": "Titre", "excerpt": "Résumé", "references": []}, body),
        "zh": ({"title": "海关窗口政策说明", "excerpt": "摘要", "references": []},
               "第一条　海关窗口　规则内容。\n\n其他块无锚词。"),
    }
    out = []
    _glossary_banned_check(GL_ANCHOR, parsed, "unit-anchor",
                           lambda rule, sev, loc, detail: out.append(detail))
    if not out:
        raise SystemExit("P43 anchor 单元臂：未报")
    msg = out[0]
    for token in ("1 处", "全篇实际 3 处", "射程外 2 处未计"):
        if token not in msg:
            raise SystemExit("P43 anchor 单元臂缺对账读数 %r，实际：%s"
                             % (token, msg))
    print("  P43 anchor 对账断言 OK：%s" % msg[:130])

    # 无锚条款（GL）：全篇四个面全扫，hits 即全量，不应出现对账后缀
    out2 = []
    _glossary_banned_check(GL, parsed, "unit-full",
                           lambda rule, sev, loc, detail: out2.append(detail))
    msg2 = out2[0] if out2 else ""
    if "射程外" in msg2:
        raise SystemExit("P43 单元臂：无锚条款不应出现对账后缀：%s" % msg2)
    print("  P43 无锚条款不缀对账读数 OK")

    # v1.96（E-04 ur 回流）：重复词对形禁用词按整词边界判——
    # «ایک ایکسپورٹر»（一个出口商）不再是 «ایک ایک» 的词内命中；
    # 独立使用的 «ایک ایک» 照报。
    GL_DUP = {
        "version": "selftest-dup",
        "banned": [{"id": "selftest-dup-pair", "lang": "ur",
                    "terms": ["ایک ایک"]}],
    }
    out3 = []
    _glossary_banned_check(GL_DUP, {
        "ur": ({"title": "T", "excerpt": "E", "references": []},
               "یہ ایک ایکسپورٹر کی فہرست ہے۔\n\n"
               "اس فہرست میں ایک ایک لکھا گیا ہے۔"),
    }, "unit-dup", lambda rule, sev, loc, detail: out3.append(detail))
    joined = "\n".join(out3)
    if "ایک ایکسپورٹر" in joined:
        raise SystemExit("P43 v1.96 单元臂：重复词对禁形仍词内命中"
                         "（«ایک ایکسپورٹر» 不应报）：%s" % joined)
    if "ایک ایک لکھا" not in joined:
        raise SystemExit("P43 v1.96 单元臂：独立使用的重复词形漏报：%s"
                         % joined)
    print("  P43 重复词对整词边界 OK（词内不报、独立照报）")
    print("P43 单元臂 PASS（anchor 对账 + 无锚不缀 + 重复词对边界）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        _load_mod("p43_arm_plugin")
        raise SystemExit(unit_anchor_reconcile())
    rc = H.main([("P43", mutate, "fr 正文出现禁用译法", "insight", "red", GL)])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_anchor_reconcile())
