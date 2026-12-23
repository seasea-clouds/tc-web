# -*- coding: utf-8 -*-
"""自检：R03 —— 正文不得出现价格 / 金额

v1.11（REG370 回流）单元断言锁死「法规线只看货币符号」的门控：
harness 的注入只表达「必报红」，表达不了「必须放行」，故按 P131 臂先例
直接装载插件模块调纯函数 `_scan`。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _append_zh(work, para):
    p = H.lang_file(work, "zh", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n" + para + "\n")


def mutate(work):
    # 硬报价（非近似表述）：命中「符号 + 数字」
    _append_zh(work, "单批次代办费 ¥ 800，含预审与申报。")


def _check_unit():
    """法规线放行货币码/…dollars，仍拦货币符号；非法规线三形态照旧。"""
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "r03u", Path(H.KIT) / "plugins" / "text-price-claim.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    approx = re.compile(r"(?!)")                      # 近似词表不参与本断言
    price = [("sym", r"¥\s?\d"), ("cur", r"\bUSD\s?\d")]
    return (
        # 法规：法定门槛金额放行（3亿美元 → USD 300 million）
        mod._scan("amounts of USD 300 million or more", approx, price, is_reg=True) == []
        # 法规：货币符号仍拦（真报价 / 外来引用）
        and mod._scan("service fee ¥ 800 per batch", approx, price, is_reg=True) == ["sym"]
        # 非法规：货币码照旧拦
        and mod._scan("amounts of USD 300 million or more", approx, price) == ["cur"]
    )


if __name__ == "__main__":
    if not _check_unit():
        print("FAIL R03 单元断言（法规线货币符号门控）失败")
        raise SystemExit(1)
    raise SystemExit(H.main([("R03", mutate, "zh 正文出现硬报价 ¥800")]))
