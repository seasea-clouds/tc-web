# -*- coding: utf-8 -*-
"""自检：P178 —— RTL 语向不得使用德语族低开引号 „"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

LOW9, CURLY_CL = chr(0x201E), chr(0x201D)


def _check_negative_controls():
    """负向对照：德语族语向整族合法，RTL 语向用 «…» 也合法。"""
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "rtllow9", Path(H.KIT) / "plugins" / "language-quote-rtl-low9.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cases = [
        (u'Die Frist heißt %sAnmeldung%s im Formular.' % (LOW9, CURLY_CL), "de", 0),
        (u'Lehota sa volá %sRegistrácia%s.' % (LOW9, CURLY_CL), "sk", 0),
        (u'%sذاتی%s لکھا ہونا فیصلے کا معیار نہیں بدلتا' % (chr(0x00AB), chr(0x00BB)),
         "ur", 0),
        (u'وصل الطرد الشخصي وأُعيد.', "ar", 0),
        (u'%sذاتی%s لکھا ہونا فیصلے کا معیار نہیں بدلتا' % (LOW9, CURLY_CL), "ur", 1),
    ]
    for text, lg, want in cases:
        got = len(mod._low9_hits(text)) if lg in mod._RTL else 0
        if got != want:
            print("FAIL P178 负向对照 %s/%s：期望 %d 命中，实得 %d"
                  % (lg, text, want, got))
            return False
    return True


def mutate_ur_low9(work):
    # ur 正文整族误用德语低开引号 „…“（配对完整，P60/P63/P81 全绿）
    p = H.lang_file(work, "ur")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + u"\n\nپارسل پر %sذاتی%s لکھا ہونا فیصلے کا معیار نہیں بدلتا۔\n"
                 % (LOW9, CURLY_CL))


def mutate_he_low9(work):
    # he 正文同形状
    p = H.lang_file(work, "he", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + u"\n\nהטופס נקרא %sרישום היצואן%s במערכת.\n" % (LOW9, CURLY_CL))


if __name__ == "__main__":
    if not _check_negative_controls():
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("P178", mutate_ur_low9, "ur 正文用德语族低开引号 „", "insight"),
        ("P178", mutate_he_low9, "he 正文用德语族低开引号 „", "regulation"),
    ]))
