# -*- coding: utf-8 -*-
"""自检：R22 —— 法规正文禁用数字列表块"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate_zh_ol(work):
    # 官方序号写成 markdown 有序列表；并注入 sr 无空格日期「24.Децембар」
    # （P86/R22 实测盲区：点后无空格时旧 _OL_RE 漏放）
    p = H.lang_file(work, "zh", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n1. 境外企业应当在出口前办理注册。\n"
                 + "2. 未办理注册的批次不予受理。\n"
                 + "\n24.Децембар 2025\n")


def mutate_pl_date(work):
    # FEEDBACK 2026-12-03 回流：整行「日+点+月名+年」是本语正字法落款日期，
    # 不是有序列表——此注入改为正向用例（R22 应 0 命中），由 H.main 的
    # negative 参数排除（见 main 列表）。真列表仍由 mutate_zh_ol/ur 覆盖。
    p = H.lang_file(work, "pl", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n17. sierpnia 2026\n")


def mutate_ur_exotic(work):
    # REG236 阶段5回流：ur 乌尔都点 U+06D4 序号属 _OL_RE 盲区
    p = H.lang_file(work, "ur", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n1۔ برآمد سے پہلے رجسٹریشن ضروری ہے۔\n")


if __name__ == "__main__":
    rc = H.main([
        ("R22", mutate_zh_ol, "zh 出现 1./2. 数字列表"),
        ("R22", mutate_ur_exotic, "ur 乌尔都点 1۔ 异形序号", "regulation"),
    ])
    # 正向断言：落款日整行豁免后 R22 不报（注入后 0 命中，与负向臂互补）
    import importlib.util as _ilu
    _plug = Path(__file__).resolve().parent.parent / "plugin" / "text-reg-ol-block.py"
    if not _plug.exists():
        _plug = Path(H.KIT) / "plugins" / "text-reg-ol-block.py"
    spec = _ilu.spec_from_file_location("r22", _plug)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ok = bool(mod._DAY_LEAD_DATE_RE.match("17. sierpnia 2026")) and \
        not mod._DAY_LEAD_DATE_RE.match("1. 境外企业应当注册")
    print("PASS pl 落款日整行豁免 / 真列表不豁免" if ok else
          "FAIL pl 落款日整行豁免 / 真列表不豁免")
    # REG442 回流：尾点落款日与「日号. 月名 年」起首句豁免；真列表不豁免
    ok2 = (bool(mod._DAY_LEAD_DATE_RE.match("25. prosinca 2020."))
           and bool(mod._DAY_LEAD_DATE_SENT_RE.match(
               "1. tammikuuta 2022 alkaen uudet hakemukset arvioidaan."))
           and not mod._DAY_LEAD_DATE_SENT_RE.match(
               "1. Importers shall register before shipment."))
    print("PASS REG442 尾点落款 / 句首日期句豁免" if ok2 else
          "FAIL REG442 尾点落款 / 句首日期句豁免")
    raise SystemExit(rc or (0 if (ok and ok2) else 1))
