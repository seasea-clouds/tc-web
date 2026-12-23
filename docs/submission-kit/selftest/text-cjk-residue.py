# -*- coding: utf-8 -*-
"""自检：P185 —— 非 zh/ja 语向正文的裸汉字残留。
注入臂：fa 正文追加「本产品委托生产」→ 必须报；还原 → 归零。
单元臂：直调 run()，断言商品名商标/引号/表格/证号/组装规则豁免、
zh/ja 射程排除、真残留报 warning。"""
import importlib.util
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
for _up in _HERE.parents:
    for _c in (_up / "_harness.py", _up / "submission-kit" / "selftest" / "_harness.py"):
        if _c.exists():
            sys.path.insert(0, str(_c.parent))
            break
    else:
        continue
    break
import _harness as H                                     # noqa: E402

NAME = "text-cjk-residue.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "fa", kind="regulation")
    body = H.body_of(p)
    head, tail = body.split("<!-- original -->", 1)
    H.write_body(p, head.rstrip("\n") + "\n\nاین محصول 委托 生产 می‌شود.\n\n<!-- original -->" + tail)


def _load():
    sp = importlib.util.spec_from_file_location("p185_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-p185"
        langs = ("fa", "ko", "zh", "ja", "en")

        @staticmethod
        def blocks(lg):
            if lg == "fa":
                return ["این محصول 委托 生产 می‌شود."]
            if lg == "ko":
                return [
                    "유효기간이 남아 있는 「港澳居民來往內地通行證」 또는 증명.",
                    "국산 제품: 国妆特字 + 4자리 연도 + 순서 번호.",
                    "상호가 «速解灵®» 로 변경되었다.",
                    "| 외수리약증자호 | (2021) 외수리약증자47호 |",
                    "이 규칙은 外兽药证字47호 에 적용된다.",
                ]
            if lg == "en":
                return ["The license 外兽药证字47号 was renewed."]
            return ["这是中文块。", "これは日本語のブロックです。"]

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, sev, msg))

    m.run(_View(), emit)
    fa = [msg for l, sev, msg in out if l.startswith("fa/")]
    if not fa or "委托" not in fa[0]:
        raise SystemExit("P185 单元臂：fa 真残留未报：%s" % fa)
    if any(sev != "warning" for l, sev, msg in out):
        raise SystemExit("P185 单元臂：严重级应为 warning：%s" % out)
    if any(l.startswith(("zh/", "ja/")) for l, _, _ in out):
        raise SystemExit("P185 单元臂：zh/ja 应在射程外")
    ko_loc = [msg for l, sev, msg in out if l.startswith("ko/")]
    if ko_loc:
        raise SystemExit("P185 单元臂：ko 证件名/证号/商标/表格/组装规则应全部豁免：%s" % ko_loc)
    if any(l.startswith("en/") for l, _, _ in out):
        raise SystemExit("P185 单元臂：en 证号模式应豁免")
    print("  报点样例：%s" % fa[0][:120])
    print("P185 单元臂 PASS（真残留报 warning + 商标/引号/表格/证号/组装豁免 + zh/ja 排除）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P185", mutate, "fa 正文中文词残留", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
