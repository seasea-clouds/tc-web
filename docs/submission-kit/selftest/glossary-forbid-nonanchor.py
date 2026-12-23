# -*- coding: utf-8 -*-
"""自检：P138 —— 契约禁用形非锚块条件化（warning）

隔离术语夹具（case[5] gl）：zh 锚「备案」（官方尺 insight 含该词，锚块激活）、
nonanchor_trigger="申报"、forbid sw=[tangazo]、forbid_licensed_by sw=公告。
注入：zh 追加含「申报」的非锚块 + sw 同块追加 tangazo → 必报红；还原归零。
负向（纯函数）：①母版同块含「公告」授权词 → 不报；②母版同块不含触发族 →
不报；③锚块内命中不归本条（S08 管辖）。
"""
import sys
from pathlib import Path

for _p in Path(__file__).resolve().parents:
    if (_p / "submission-kit" / "selftest" / "_harness.py").exists():
        sys.path.insert(0, str(_p / "submission-kit" / "selftest"))
        break
import _harness as H                                     # noqa: E402

GL = {"terms": [{
    "id": "body:p138-arm-declaration", "zh": "备案", "scope": "all",
    "require": {"sw": ["ritisha"]}, "forbid": {"sw": ["tangazo"]},
    "forbid_licensed_by": {"sw": "公告"},
    "nonanchor_trigger": "申报",
}]}


def mutate(work):
    zh = H.lang_file(work, "zh", kind="insight")
    sw = H.lang_file(work, "sw", kind="insight")
    # 追加「申报」非锚块（母版）与 sw 同块 tangazo（禁形）
    H.write_body(zh, H.body_of(zh).rstrip("\n")
                 + "\n\n企业应当在首次进口前完成申报。\n")
    H.write_body(sw, H.body_of(sw).rstrip("\n")
                 + "\n\nKampuni inapaswa kufanya tangazo kabla ya agizo la kwanza.\n")


def _negative():
    import importlib.util
    here = Path(__file__).resolve()
    root = next(p for p in here.parents
                if (p / "submission-kit" / "plugins").exists())
    draft = here.parent.parent / "plugin" / "glossary-forbid-nonanchor.py"
    plug = draft if draft.exists() else root / "submission-kit" / "plugins" / "glossary-forbid-nonanchor.py"
    spec = importlib.util.spec_from_file_location("_p138_mod", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    import re as _re

    t = dict(GL["terms"][0])
    base = ["第二块：备案要求在签合同之前完成。",
            "公告：本清单不构成法律意见。"]
    ok = True

    # ① 触发块 + 无授权词 → 命中
    loc = {"sw": ["Hii ni ritisha ya kwanza.", "Tunafanya tangazo hapa."],
           "zh": ["第二块：备案要求在签合同之前完成。", "公告：本清单不构成法律意见。"]}
    base2 = ["第二块：备案要求在签合同之前完成。", "企业应当完成申报。"]
    loc2 = {"sw": ["Hii ni ritisha ya kwanza.", "Tunafanya tangazo hapa."],
            "zh": ["第二块：备案要求在签合同之前完成。", "企业应当完成申报。"]}
    rx = _re.compile("申报")
    r1 = m.evaluate(base2, loc2, t, rx)
    print("① 触发块命中:", "PASS" if list(r1) == ["sw"]
          and r1["sw"] == [(2, "tangazo")] else "FAIL %r" % (r1,))
    ok &= bool(r1) and list(r1) == ["sw"]

    # ② 母版同块含授权词「公告」→ 放行
    base3 = ["第二块：备案要求在签合同之前完成。", "公告：申报事项见附件。"]
    r2 = m.evaluate(base3, loc2, t, rx)
    print("② 授权词放行:", "PASS" if not r2 else "FAIL %r" % (r2,))
    ok &= not r2

    # ③ 母版同块不含触发族 → 放行
    base4 = ["第二块：备案要求在签合同之前完成。", "集装箱应当适载。"]
    r3 = m.evaluate(base4, loc2, t, rx)
    print("③ 无触发族放行:", "PASS" if not r3 else "FAIL %r" % (r3,))
    ok &= not r3

    # ④ 锚块（备案块）本身命中不归本条
    base5 = ["备案要求在签合同之前完成，并需申报。"]
    loc5 = {"sw": ["Ritisha ya kwanza ina tangazo."], "zh": base5}
    t5 = dict(t, scope="block")
    r4 = m.evaluate(base5, loc5, t5, rx)
    print("④ 锚块不归本条:", "PASS" if not r4 else "FAIL %r" % (r4,))
    ok &= not r4

    # ⑤ REG388 按语向授权：sw 声明「直播」→ 母版含直播时放行 matangazo
    # 构造器：锚词「备案」在块0（=锚块，跳过）；触发族「申报」在块1（非锚块）
    t_sw = dict(t, forbid_licensed_by_lang={"sw": ["直播"]},
                forbid={"sw": ["tangazo", "matangazo"], "th": ["ประกาศ"]})
    base5 = ["第一块：备案要求在此登记。",
             "第二块：企业须在进口前申报并建立直播间。"]
    loc5 = {"sw": ["Ritisha ya kwanza.", "Chumba cha matangazo kinahitaji usajili."],
            "th": ["การยื่นครั้งแรก", "ประกาศในห้องถ่ายทอด"]}
    rx5 = _re.compile("申报")
    r5 = m.evaluate(base5, loc5, t_sw, rx5,
                    lang_lic=t_sw.get("forbid_licensed_by_lang"))
    sw_ok = "sw" not in r5
    th_ok = "th" in r5  # th 未声明「直播」授权词 → 仍报红
    print("⑤ sw 按语向放行:", "PASS" if sw_ok else "FAIL %r" % (r5,))
    print("⑥ th 不被全局放宽:", "PASS" if th_ok else "FAIL %r" % (r5,))
    ok &= sw_ok and th_ok

    # ⑦ 未声明该键时行为不变（回归基线）
    r7 = m.evaluate(base5, loc5, t_sw, rx5)
    base_ok = "sw" in r7 and "th" in r7
    print("⑦ 未传 lang_lic 行为不变:", "PASS" if base_ok else "FAIL %r" % (r7,))
    ok &= base_ok

    if not ok:
        raise SystemExit("P138 负向断言未全过")
    print("P138 负向断言 7/7 PASS")


if __name__ == "__main__":
    _negative()
    raise SystemExit(H.main([("P138", mutate, "非锚块申报块 sw tangazo 报红",
                              "insight", "red", GL)]))
