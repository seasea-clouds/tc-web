# -*- coding: utf-8 -*-
"""自检：P182 —— 术语写成不存在的词形 / 跨语假友"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate_es_apiaria(work):
    # es 蜂场阴性造词：本语正形 colmenar / apiario
    p = H.lang_file(work, "es", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nLa miel se recoge en la apiaria de la cooperativa.\n")


def mutate_af_partytjie(work):
    # af 把「一批」写成「小聚会」
    p = H.lang_file(work, "af", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nDie versending bevat 'n partytjie heuning.\n")


def mutate_ur_kidney(work):
    # ur 把花粉（زرگل）写成同形异义词「肾」（گردہ）
    p = H.lang_file(work, "ur", kind="insight")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nشہد اور گردہ ایک جیسے نہیں ہیں۔\n")


def verify_negative():
    """v1.1 负向控制：ur「肾形」正译不得报 P182；母版一旦含「花粉」必须报红。

    全库语料反证：REG7/REG123 的 `گردے نما`（肾斑皮蠹 / 肾形线虫）共 5 处
    均对应母版「肾」或线虫学名，无一处「花粉」。条件化不能削弱 F-13 原始防护。
    """
    dest, work = H._copy_fixture("insight")
    try:
        up = H.lang_file(work, "ur", kind="insight")
        zp = H.lang_file(work, "zh", kind="insight")
        ub = H.body_of(up)
        zb = H.body_of(zp)
        # 首段替换：母版不含「花粉」，ur 写「肾斑皮蠹」正译
        H.write_body(up, ub.replace(ub.split("\n\n")[0],
                     "گردے نما داغ والا چمڑے کا کیڑا (Trogoderma inclusum)۔", 1))
        assert not [f for f in H._findings(work) if f.rule == "P182"], \
            "P182 v1.1 假阳：母版无「花粉」时 ur「肾形」正译被判红"
        # 母版加入「花粉」锚，同一 ur 文本必须报红
        H.write_body(zp, zb.replace(zb.split("\n\n")[0],
                     "花粉检验：在订舱之前，先确认四件事。", 1))
        assert [f for f in H._findings(work) if f.rule == "P182"], \
            "P182 v1.1 漏报：母版含「花粉」时 ur 错形未判红"
    finally:
        H._archive(dest)


if __name__ == "__main__":
    verify_negative()
    raise SystemExit(H.main([
        ("P182", mutate_es_apiaria, "es 蜂场阴性造词 apiaria", "insight"),
        ("P182", mutate_af_partytjie, "af 一批误作 partytjie", "insight"),
        ("P182", mutate_ur_kidney, "ur 花粉误作 گردہ（肾）", "insight"),
    ]))