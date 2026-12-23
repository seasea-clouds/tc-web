# -*- coding: utf-8 -*-
"""自检：P141 —— 附表列头五列须在译语同块完整出现

臂注进 zh 与 en 两处（母版语向在不同篇目里可能是 zh 也可能是 en，注两处
保证无论哪个是母版都有列头可数），其余语向没这块 → 必报「缺附表列头」。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

BLOCK = "\n\n附表四 3 项（列：名称／用途／限量）\n"


def mutate(work):
    for lg in ("zh", "en"):
        try:
            p = H.lang_file(work, lg, "regulation")
        except Exception:                                # 夹具可能没有该语向
            continue
        H.write_body(p, H.body_of(p).rstrip("\n") + BLOCK)


if __name__ == "__main__":
    # 第 4 项显式指定官方尺类别：P141 只作用于 regulation（run() 里有 is_reg 门），
    # 而 P 族默认夹具是 insight——不传就整条空转，臂会假绿。
    raise SystemExit(H.main([("P141", mutate, "母版列头译语缺失", "regulation")]))
