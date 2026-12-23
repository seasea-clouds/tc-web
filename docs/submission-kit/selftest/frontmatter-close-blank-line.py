# -*- coding: utf-8 -*-
"""自检：P165 —— frontmatter 闭合分隔线后必须空行
单元臂直调 run()：缺空行报 1、有空行归零、未闭合/无文本不归本条、
多闭合线取第二个。"""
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

NAME = "frontmatter-close-blank-line.py"
_DRAFT = _HERE.parent.parent / "plugin" / NAME
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / NAME).exists():
        _KIT = _up / "submission-kit"
        break
PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / NAME if _KIT else None)


def _load():
    sp = importlib.util.spec_from_file_location("p165_arm_plugin", str(PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _run_one(text):
    m = _load()
    out = []

    def emit(rule, sev, loc, detail):
        out.append((rule, loc, detail))

    class _Art:
        slug = "unit-p165"
        langs = ("zh",)

        class mdx_info:
            pass

    art = _Art()
    art.mdx_info = {"zh": {"text": text}}
    m.run(type("V", (), {"articles": [art]}), emit)
    return out


def unit_main():
    # 1) 缺空行（--- 后紧跟正文）→ 报 1
    out = _run_one("---\ntitle: t\nslug: s\n---\n正文第一段")
    assert len(out) == 1, "缺空行应报: %r" % out
    assert "缺空行" in out[0][2]

    # 2) 有空行 → 归零
    out = _run_one("---\ntitle: t\nslug: s\n---\n\n正文第一段")
    assert out == [], "健康文件不应报: %r" % out

    # 3) 未闭合（只有一条 ---）→ 不归本条（P97/F01 管）
    out = _run_one("---\ntitle: t\nslug: s\n正文直接开始")
    assert out == [], "未闭合不应由本条管: %r" % out

    # 4) 正文里出现 ---（第三个）→ 仍只看第二个闭合线
    out = _run_one("---\ntitle: t\n---\n\n正文A\n\n---\n\n正文B")
    assert out == [], "正文分隔线不应影响判定: %r" % out

    # 5) 闭合线后紧跟另一条 ---（文件头尾粘连）→ 报
    out = _run_one("---\ntitle: t\n---\n---\n\n正文")
    assert len(out) == 1, "闭合线粘连应报: %r" % out

    print("单元臂 5 组断言 OK（缺空行/健康/未闭合/正文分隔线/粘连）")


if __name__ == "__main__":
    raise SystemExit(0 if unit_main() is None else 1)
