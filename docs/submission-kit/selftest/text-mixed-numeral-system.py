# -*- coding: utf-8 -*-
"""自检：P112 —— 同篇本语数字与 ASCII 数字混用（REG335 回流）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

RULE = "P112"


def _append(work, lang, sentence):
    p = H.lang_file(work, lang, "insight")
    body = H.body_of(p).rstrip()
    H.write_body(p, body + "\n\n" + sentence + "\n")


def mutate_mixed_ne(work):
    """负向在前：整篇统一本语数字不报、整篇 ASCII 不报；再注入混用必须报。"""
    _append(work, "bn",
            "এই তালিকায় ২০২৬ সালের ১০ তারিখে ১২টি পণ্য, ৩০ দিন, ৫টি নমুনা, "
            "২০ কার্যদিবস, ৫৭ নম্বর, ৮০ শতাংশ এবং ১৫ দিন উল্লেখ করা হয়েছে।")
    if H._rules_hit(work, RULE):
        raise AssertionError("P112 对整篇统一使用本语数字的篇目误报")
    _append(work, "ne",
            "यो सूचना 2026 को वर्ष 10 को महिनाको 1 तारिखदेखि लागू हुन्छ, "
            "12 उत्पादन, 30 दिन, 5 नमुना, 20 कार्यदिन, 57 नम्बर, 80 प्रतिशत, "
            "15 दिन, 9 जिल्ला र 3 धारा लागू हुन्छन्।")
    if H._rules_hit(work, RULE):
        raise AssertionError("P112 对整篇 ASCII 数字的篇目误报")
    _append(work, "ne", "यसको साथै २०२६ को सूचना पनि लागू हुन्छ।")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P112 未报出尼泊尔语混用天城数字与 ASCII 数字")


def mutate_mixed_ur(work):
    _append(work, "ur",
            "یہ اطلاع 2026 کے سال 10 کے مہینے کی 1 تاریخ سے نافذ ہے، 12 مصنوعات، "
            "30 دن، 5 نمونے، 20 کاروباری دن، 57 نمبر، 80 فیصد، 15 دن اور ۳ اشاعت۔")
    if not H._rules_hit(work, RULE):
        raise AssertionError("P112 未报出乌尔都语混用波斯-阿拉伯数字与 ASCII")


if __name__ == "__main__":
    raise SystemExit(H.main([
        ("P112", mutate_mixed_ne, "ne 同篇混用天城数字与 ASCII（含整篇统一负向）",
         "insight"),
        ("P112", mutate_mixed_ur, "ur 同篇混用波斯-阿拉伯数字与 ASCII", "insight"),
    ]))
