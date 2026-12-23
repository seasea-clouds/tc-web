# -*- coding: utf-8 -*-
"""自检：P69 —— 官方日期追加数字括注"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def mutate(work):
    # 完整日期后追加 (2026-9-28)：为凑数字校验的取巧写法
    p = H.lang_file(work, "fr")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nPublié le 28 septembre 2026 (2026-9-28).\n")


def _assert_message_hint():
    """FEEDBACK 2026-12 回流：报错消息必须附「删括注留本语完整日期形」修法。"""
    dest, work = H._copy_fixture("insight")
    try:
        mutate(work)
        hits = H._rules_hit(work, "P69")
        if not hits:
            raise SystemExit("P69 消息臂未报红")
        d = hits[0].detail
        for kw in ("删去括注", "本语完整日期形", "ISO"):
            if kw not in d:
                raise SystemExit("P69 消息缺修法提示 %r: %s" % (kw, d))
    finally:
        H._archive(dest)
    print("P69 修法提示消息断言 PASS")


if __name__ == "__main__":
    _assert_message_hint()
    raise SystemExit(H.main([("P69", mutate, "fr 日期加数字括注")]))
