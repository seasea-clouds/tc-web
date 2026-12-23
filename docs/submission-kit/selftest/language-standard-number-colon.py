# -*- coding: utf-8 -*-
"""自检：P170 —— 编号/标准号里的全角冒号。
注入臂：zh 正文追加「《规则》（CNCA-C09-01：2023）适用。」→ 必须报；还原 → 归零。
单元臂：直调 run()，断言「要求如下：」等汉字后全角冒号不报、半角标准号不报、
拉丁编号+全角冒号报 error、URL/行内代码不被算。"""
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

NAME = "language-standard-number-colon.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def mutate(work):
    p = H.lang_file(work, "zh", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n本规则依据《强制性产品认证实施规则》（CNCA-C09-01：2023）执行。\n")


def _load():
    sp = importlib.util.spec_from_file_location("p170_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def unit_main():
    m = _load()

    class _Art:
        slug = "unit-p170"
        langs = ("zh", "en")

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return [
                    "现将有关要求公告如下：请各机构遵照执行。",
                    "依据《规则》（CNCA-C09-01：2023）与 GB/T 26572-2011 执行。",
                    "备注：如下事项另行通知。",
                    "详见 [说明](https://example.com/a：1) 与 `X：1` 示例。",
                    "## 一个 worked example：30 万枚标签怎么消化",
                ]
            return ["According to CNCA-C09-01:2023 the rule applies.",
                    "See the notice: requirements below."]

    class _View:
        articles = [_Art()]

    out = []

    def emit(rule, sev, loc, msg):
        out.append((loc, sev, msg))

    m.run(_View(), emit)
    zh = [msg for l, _, msg in out if l.startswith("zh/")]
    if not zh:
        raise SystemExit("P170 单元臂：中文标准号全角冒号未报")
    if len(zh) != 1:
        raise SystemExit("P170 单元臂：中文应只报 1 条汇总，实得 %d" % len(zh))
    for bad in ("要求公告如下", "备注", "com/a", "X"):
        if bad in zh[0]:
            raise SystemExit("P170 单元臂：合法全角冒号 %s 不应命中：%s" % (bad, zh[0]))
    if "example：30" not in zh[0]:
        raise SystemExit("P170 单元臂：标题行 example：30 应命中：%s" % zh[0])
    if "CNCA-C09-01" not in zh[0]:
        raise SystemExit("P170 单元臂：报点未指出 CNCA-C09-01：%s" % zh[0])
    # F-11 回流：标题行命中给「空格连接」改法，正文命中给「改半角」。
    if "空格连接" not in zh[0]:
        raise SystemExit("P170 单元臂：标题行命中应附空格连接改法：%s" % zh[0])
    if any(l.startswith("en/") for l in [x[0] for x in out]):
        raise SystemExit("P170 单元臂：半角英文不应报")
    print("  报点样例：%s" % zh[0][:150])
    print("P170 单元臂 PASS（全角命中 + 标题行空格改法 + 汉字后/半角/链接/代码放行）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P170", mutate, "zh 正文标准号全角冒号", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
