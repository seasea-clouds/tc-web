# -*- coding: utf-8 -*-
"""自检：P82 —— 属名缩写后种加词首字母大写
v1.2：注入臂（zh 同块含 A 国占位符时 sq 形占位符 0 报、真学名照报）+ 单元臂直调。"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

_HERE = Path(__file__).resolve()
_DRAFT = _HERE.parent.parent / "plugin" / "language-sci-name-abbrev.py"
_KIT = None
for _up in _HERE.parents:
    if (_up / "submission-kit" / "plugins" / "language-sci-name-abbrev.py").exists():
        _KIT = _up / "submission-kit"
        break
_PLUGIN = _DRAFT if _DRAFT.exists() else (_KIT / "plugins" / "language-sci-name-abbrev.py"
                                          if _KIT else None)


def mutate(work):
    fr = H.lang_file(work, "fr", kind="regulation")
    H.write_body(fr, H.body_of(fr).rstrip("\n")
                 + "\n\n对照学名 P. Lilacinus 已记录。\n")


def _load():
    sp = importlib.util.spec_from_file_location("p82_arm_plugin", str(_PLUGIN))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class _Art:
    """最小 view 灰具：zh 同块含「A 国」占位符。"""
    slug = "unit-p82"
    master_lang = "zh"
    parsed = {"zh": True, "sq": True, "sw": True, "fr": True}
    parity_on = True

    @staticmethod
    def blocks(lg):
        z = ["A 国工厂负责加工，B 国冷库负责贮存。",
             "该学名 Vibrio parahaemolyticus 常缩写为 V. parahaemolyticus。"]
        if lg == "zh":
            return list(z)
        if lg == "sq":
            return list(z)  # 灰具复用 zh 块序列占位（判定只看 zh 块内容）
        if lg == "sw":
            return list(z)
        return list(z)


def unit_main():
    m = _load()
    out = []

    def emit(rule, sev, loc, msg):
        out.append(msg)

    # 场景一：zh 第 0 块含 A 国占位符 + sq 第 0 块 sq 形占位符 → 0 报
    class ArtA(_Art):
        parsed = {"zh": True, "sq": True}

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return ["A 国工厂负责加工，B 国冷库负责贮存。"]
            return ["Frutat venir në vendin A. Magazina për verë."]

    # 场景二：zh 无占位符 + fr 真学名种加词大写 → 报 1
    class ArtB(_Art):
        parsed = {"zh": True, "fr": True}

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return ["进口水产制品须检验致病菌。"]
            return ["对照学名 S. Aureus 已记录于附表。"]

    # 场景三：zh 含占位符但点非 ASCII（hy ։）→ 仍报（豁免不覆盖「点非 ASCII」分支）
    class ArtC(_Art):
        parsed = {"zh": True, "hy": True}

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return ["A 国工厂负责加工。"]
            return ["Երկիր A։ Magazina պահեստում։"]

    # 场景四（v1.3）：ro 落款国别缩写形态 R.P. Chine → 0 报
    class ArtD(_Art):
        parsed = {"zh": True, "fr": True}

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return ["公告由市场监管总局发布。"]
            return ["Certificat emis de R.P. Chine en 2025 pour les produits."]

    # 场景五（v1.3）：种加词是国家名 S. Chine → 0 报；sinensis 照报。
    # 注意：属名用 S（非罗马字母）——C/V/X 等在 _ROMAN 表里会被既有
    # 罗马序号豁免跳过（`C. Sinensis` 真学名缩写漏检为存量局限，
    # 句中罗马小节引用 `II. General` 需要该豁免，不放宽）。
    class ArtE(_Art):
        parsed = {"zh": True, "fr": True}

        @staticmethod
        def blocks(lg):
            if lg == "zh":
                return ["公告由市场监管总局发布。"]
            return ["对照学名 S. Chine 已记录。", "对照学名 S. Sinensis 已记录。"]

    for cls, exp_n, desc in ((ArtA, 0, "zh A 国占位符 → sq 占位符放行"),
                             (ArtB, 1, "无占位符 → 真学名大写照报"),
                             (ArtC, 1, "zh 占位符 → 点非 ASCII 照报"),
                             (ArtD, 0, "v1.3 R.P. Chine 国别缩写放行"),
                             (ArtE, 1, "v1.3 国名词放行、sinensis 照报")):
        out.clear()
        inst = cls()
        view = type("V", (), {"articles": [inst]})()   # 插件 run 遍历 view.articles
        m.run(view, emit)
        got = len(out)
        if got != exp_n:
            raise SystemExit("P82 单元臂 %s：exp=%d got=%d %s"
                             % (desc, exp_n, got, out[:1]))
        print("  P82 单元臂 OK %s" % desc)
    print("P82 单元臂 PASS（占位符豁免三向）")


if __name__ == "__main__":
    if "--unit" in sys.argv:
        raise SystemExit(unit_main())
    rc = H.main([("P82", mutate, "fr 学名缩写大写", "regulation")])
    if rc:
        raise SystemExit(rc)
    raise SystemExit(unit_main())
