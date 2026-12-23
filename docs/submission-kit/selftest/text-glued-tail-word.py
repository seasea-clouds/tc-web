# -*- coding: utf-8 -*-
"""自检：P111 —— 句尾同语粘词（bn সুবিধা）。"""
import sys
import importlib.util as _ilu
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _check_legit():
    """合法形（前导空格）不得判红：直接调插件 _hit_lines 断言。"""
    spec = _ilu.spec_from_file_location(
        "glued", Path(H.KIT) / "plugins" / "text-glued-tail-word.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    legit = "সরঞ্জাম বা সুবিধা রয়েছে।\n" * 12
    glued = "কাজটি করেসুবিধা।\n" * 12
    return (not mod._hit_lines(legit, "bn", "সুবিধা", 10)
            and bool(mod._hit_lines(glued, "bn", "সুবিধা", 10)))


def mutate(work):
    """注入 REG337 实测缺陷：সুবিধা 粘到 12 个句尾。"""
    p = H.lang_file(work, "bn", kind="regulation")
    body = H.body_of(p).rstrip("\n")
    body += "\n\n" + "\n".join(
        "কাজটি সম্পন্ন করেসুবিধা।" for _ in range(12)) + "\n"
    H.write_body(p, body)


if __name__ == "__main__":
    if not _check_legit():
        print("FAIL P111 合法空格形不得判红 / 粘连形必须判红 断言失败")
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("P111", mutate, "bn 12 处 সুবিধা 粘句尾", "regulation"),
    ]))
