# -*- coding: utf-8 -*-
"""自检：P119 v2 —— 数量词+泛称机构词相邻性（REG374 bg 假阳回归）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

MARK = "<!-- original -->"


def _check_qty_boundaries():
    """词界回归：纯拉丁数量词干不得在无关词内部子串命中（REG354 假阳）。

    台架 red 模式只能表达「注入报红」，表达不了「子串不该命中」；这里直接
    载插件取 `_QTY_RE` 做对照断言。
    """
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "p119", Path(H.KIT) / "plugins" / "language-reg-generic-agency-count.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rex = mod._QTY_RE
    # 假阳形状：statue(法「裁决」)/între(罗「之间」)内部含 tatu/tre，须不中
    fp = [
        "l'administration nationale statue sous 15 jours ouvrables",
        "omologarea e valabilă între 2 și 5 ani",
        "Industrie und Ministerium",            # tri 子串
        # REG438：ka 财政部 `სამინისტრომ` 内含 სამი，不是数量词「三」
        "ფინანსთა სამინისტრომ გამოაცხადა ახალი ინსტრუქცია",
    ]
    # 真阳形状：独立数量词三，须命中
    tp = [
        "trei organe naționale au emis anunțul",
        "trois administrations ont publié",
        "Tri národné orgány",
        "სამი ეროვნული უწყება ერთობლივი განცხადება",   # ka 独立「三部门」
    ]
    ok = (not any(rex.search(s) for s in fp)
          and all(rex.search(s) for s in tp))
    return ok


def mutate_sk(work):
    # REG341 实证：sk 首块泛称 Tri národné orgány（三机构）
    p = H.lang_file(work, "sk", kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, "Tri národné orgány vydali spoločné oznámenie.\n\n"
                 + MARK + tail)


def mutate_ko(work):
    # ko 首块 세 부처（三部门）
    p = H.lang_file(work, "ko", kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, "세 부처가 공동으로 공고를 발표하였다.\n\n"
                 + MARK + tail)


def mutate_ka(work):
    # REG438 真阳形状：ka 首块 სამი ეროვნული უწყება（三部门）泛称
    p = H.lang_file(work, "ka", kind="regulation")
    body = H.body_of(p)
    head, tail = body.split(MARK, 1)
    H.write_body(p, "სამი ეროვნული უწყება ერთობლივი განცხადება გამოაქვეყნა.\n\n"
                 + MARK + tail)


def _check_adjacency():
    """REG374：数量词「三（次）」与「部」异地出现时不得判红；紧邻短语仍判红。"""
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "p119b", Path(H.KIT) / "plugins" / "language-reg-generic-agency-count.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fp = [
        "Настоящите правила са обнародвани от Министерството на здравеопазването "
        "на 6 март 1989 г., преработени са три пъти през 2010, 2016 и 2019 г.",
        "De regels zijn drie keer herzien en uitgegeven door het ministerie.",
    ]
    tp = [
        "Трите национални администрации издадоха съвместно съобщение.",
        "Tri národné orgány vydali spoločné oznámenie.",
        "세 부처가 공동으로 공고를 발표하였다.",
    ]
    return (not any(mod._triggers(s) for s in fp)
            and all(mod._triggers(s) for s in tp))


if __name__ == "__main__":
    if not _check_adjacency():
        print("FAIL P119 相邻性断言失败（异地数量词/机构词仍判红，或紧邻短语被误杀）")
        raise SystemExit(1)
    if not _check_qty_boundaries():
        print("FAIL P119 数量词词界断言失败（子串假阳未消除或真阳被误杀）")
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("P119", mutate_sk, "sk 首块 Tri národné orgány 泛称机构", "regulation"),
        ("P119", mutate_ko, "ko 首块 세 부처 泛称部门", "regulation"),
        ("P119", mutate_ka, "ka 首块 სამი ეროვნული უწყება 泛称部门", "regulation"),
    ]))
