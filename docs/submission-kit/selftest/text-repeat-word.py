# -*- coding: utf-8 -*-
"""自检：P10 —— 相邻重复单词"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402


def _check_whitelist_layer():
    """白名单过滤层机制自检：登记成对词形放行、未登记仍判重复。

    台架 red 模式只能表达「注入报红 / 还原归零」，表达不了「该形状放行」；
    这里直接调插件内 `_whitelisted` 做对照断言，失败即 FAIL。
    """
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location(
        "repw", Path(H.KIT) / "plugins" / "text-repeat-word.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # F-04 阶段 5 回流（2026-12-13）：tr「satır satır」能产重叠副词、
    # sw「hiyo hiyo」指示代词重叠强调式放行；同语真重复仍红。
    # 断言放在覆盖 sw 集合之前，否则测不到插件原表。
    if not (mod._whitelisted("tr", "satır satır")
            and mod._whitelisted("sw", "hiyo hiyo")
            and not mod._whitelisted("tr", "hane hane")
            and not mod._whitelisted("sw", "hilo hilo")):
        print("FAIL P10 F-04 回流词形断言失败")
        return False

    mod._PLUGIN_REPEAT_OK["sw"] = {"kutamkwa kwa", "lile lile", "yale yale"}
    ok = (mod._whitelisted("sw", "kutamkwa kwa")
          and not mod._whitelisted("sw", "mawe mawe")
          and not mod._whitelisted("en", "the the")
          # REG317：vi「使用历史」lịch sử sử dụng 放行；普通同形重复仍红
          and mod._whitelisted("vi", "sử sử")
          and not mod._whitelisted("vi", "sản phẩm sản phẩm")
          # A-10 阶段 3 回流：fr「Sud-Est est」地名+系动词、de「Sie sie」
          # 尊称+代词，语法必需放行；未登记形状仍报红
          and mod._whitelisted("fr", "est est")
          and mod._whitelisted("de", "sie sie")
          # REG354 回流：de「für die die Typzulassung」关系代词+冠词、vi「quốc gia
          # gia hạn」复合词尾字+复合词首字，跨词同形放行；同语真重复仍报红。
          and mod._whitelisted("de", "die die")
          and not mod._whitelisted("de", "Haus Haus")
          # REG377 回流：跨词同形假红（de der der / fr en en / en in in /
        # nl dat dat het het）放行；同语真重复仍红。
        and mod._whitelisted("de", "der der")
        and not mod._whitelisted("de", "Haus Haus")
        and mod._whitelisted("fr", "en en")
        and mod._whitelisted("en", "in in")
        and not mod._whitelisted("en", "the the")
        and mod._whitelisted("nl", "dat dat")
        and mod._whitelisted("nl", "het het")
        and not mod._whitelisted("nl", "huis huis")
        # D-14 回流：nl「een een-op-een-overeenkomst」不定冠词+复合词首元素放行；
        # da/no/sv「en en-til-en / en en-till-en」同族；同语真重复仍红。
        and mod._whitelisted("nl", "een een")
        and not mod._whitelisted("nl", "huis huis")
        and mod._whitelisted("da", "en en")
        and not mod._whitelisted("da", "hus hus")
        and mod._whitelisted("no", "en en")
        and not mod._whitelisted("no", "hus hus")
        and mod._whitelisted("sv", "en en")
        and not mod._whitelisted("sv", "hus hus")
        and mod._whitelisted("vi", "gia gia")
          and not mod._whitelisted("vi", "nhà nhà")
          and not mod._whitelisted("fr", "fait fait")
          and not mod._whitelisted("de", "und und")
          # A-10 阶段 3 回流：vi「nói chung chung」重叠词（笼统）放行；
          # 普通同形重复仍红
          and mod._whitelisted("vi", "chung chung")
          and not mod._whitelisted("vi", "hàng hóa hàng hóa")
          # A-07 阶段 5 回流：bn/ur 标准重叠惯用放行（逐步/分别/各自），
          # 未登记的真重复（bn খাবার খাবার、ur ایک ایک）仍报红
          and mod._whitelisted("bn", "ধাপে ধাপে")
          and not mod._whitelisted("bn", "খাবার খাবার")
          # B-05 阶段 5 回流第二批：hi/si/sw/bn 本语重叠式放行，同语真重复仍红
          and mod._whitelisted("hi", "अलग अलग")
          and not mod._whitelisted("hi", "बहुत बहुत")
          and mod._whitelisted("si", "එක් එක්")
          and not mod._whitelisted("si", "පොත පොත")
          and mod._whitelisted("sw", "lile lile")
          and mod._whitelisted("sw", "yale yale")
          and mod._whitelisted("bn", "এক এক")
          and mod._whitelisted("ur", "الگ الگ")
          and mod._whitelisted("ur", "اپنی اپنی")
          and not mod._whitelisted("ur", "ایک ایک")
          # B-04 阶段 5 回流：tr/sık sık（常常）与 bn 五种能产重叠式放行；
          # 同语未登记的真重复仍报红
          and mod._whitelisted("tr", "sık sık")
          and not mod._whitelisted("tr", "hane hane")
          and mod._whitelisted("bn", "দেখে দেখে")
          and mod._whitelisted("bn", "ধরে ধরে")
          and mod._whitelisted("bn", "এক এক করে")
          and mod._whitelisted("bn", "অর্ধেক অর্ধেক")
          and mod._whitelisted("bn", "কিছু কিছু")
          # A-10 阶段 3 回流：bn 词典化重叠副词「逐日/频繁」放行；
          # 同语未登记的真重复仍报红
          and mod._whitelisted("bn", "দিনে দিনে")
          and mod._whitelisted("bn", "ঘন ঘন")
          and not mod._whitelisted("bn", "খাবার খাবার")
          # B-05 阶段 5 回流第二批：hi/si/sw/bn 本语重叠式放行，同语真重复仍红
          and mod._whitelisted("hi", "अलग अलग")
          and not mod._whitelisted("hi", "बहुत बहुत")
          and mod._whitelisted("si", "එක් එක්")
          and not mod._whitelisted("si", "පොත පොත")
          and mod._whitelisted("sw", "lile lile")
          and mod._whitelisted("sw", "yale yale")
          and mod._whitelisted("bn", "এক এক")
          # A-09 阶段 5 回流：bn「শব্দে শব্দে」、el「βήμα βήμα」、tr「harf harf」/
          # 「adım adım」本语重叠惯用放行；同语未登记的真重复仍报红
          and mod._whitelisted("bn", "শব্দে শব্দে")
          and not mod._whitelisted("bn", "খাবার খাবার")
          and mod._whitelisted("el", "βήμα βήμα")
          and not mod._whitelisted("el", "σπίτι σπίτι")
          and mod._whitelisted("tr", "harf harf")
          and mod._whitelisted("tr", "adım adım")
          and not mod._whitelisted("tr", "hane hane")
          # REG370 回流：「hành vi vi phạm」= 复合词尾字 + 复合词首字，跨词
          # 同形放行；同语真重复（không không）仍报红
          and mod._whitelisted("vi", "vi vi")
          and not mod._whitelisted("vi", "không không")
          # REG370 回流第二批：hu 指示代词 + 定冠词同形放行；同语真重复仍报红
          and mod._whitelisted("hu", "az az")
          and not mod._whitelisted("hu", "ház ház")
          # REG370 回流第三批：ca 附着代词 + 定冠词同形放行，真重复仍报红
          and mod._whitelisted("ca", "la la")
          and not mod._whitelisted("ca", "casa casa")
          # REG370 回流第四批：he 主语名词+谓语动词同形放行；真重复仍报红
          and mod._whitelisted("he", "משקיע משקיע")
          and not mod._whitelisted("he", "סעיף סעיף")
          # D-10 回流（2026-12-10）：vi 五+年、si 一+一眼、no 关系代词+
          # 主语 det 跨词同形放行；同语真重复仍报红。
          and mod._whitelisted("vi", "năm năm")
          and not mod._whitelisted("vi", "năm năm năm năm")
          and mod._whitelisted("si", "එක එක")
          and not mod._whitelisted("si", "පොත් පොත්")
          and mod._whitelisted("no", "det det")
          and not mod._whitelisted("no", "hus hus"))
    return ok


def mutate(work):
    # 「the the」：批量产稿的常见痕迹（复制粘贴半句）
    p = H.lang_file(work, "en")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nPlease check the the form before filing.\n")


def mutate_ur_real_defect(work):
    """负向控制：ur 词典化搭配 ساتھ ساتھ 已放行，但「逐一」重叠
    ایک ایک 是真缺陷，必须仍报红（防白名单扩表时误伤放水）。"""
    p = H.lang_file(work, "ur")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nپھل ایک ایک کر کے دھوئے جاتے ہیں۔\n")


def mutate_sw_demonstrative_redup(work):
    """负向控制（REG43 阶段 3 实证，2026-11-14）：sw 指示词强调重叠
    `kundi hilo hilo na shamba hilo hilo`（同一批次及同一农场）虽是合法
    语法形态，但站方口径「相邻重复词一律改写，即使语法成立」；本篇可用
    回指 `kundi hilo na shamba hilo` 承载「同一」而不丢义，故改稿、不扩
    REDUPLICATION_OK。此臂锁死「不得把 sw 指示词重叠族整类豁免」。"""
    p = H.lang_file(work, "sw")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nMawe kutoka kundi hilo hilo na shamba hilo hilo.\n")


def mutate_vi_real_repeat(work):
    """负向控制（REG370 回流）：vi「vi vi」已按跨词同形放行，
    真重复（không không）必须仍报红，防白名单扩表放水。"""
    p = H.lang_file(work, "vi")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nThủ tục này không không được áp dụng.\n")


def mutate_sw_plain_repeat(work):
    """负向控制：非指示词的普通同形重复仍报红（防白名单扩表放水）。"""
    p = H.lang_file(work, "sw")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nMawe mawe yalikusanywa leo.\n")


if __name__ == "__main__":
    if not _check_whitelist_layer():
        print("FAIL P10 白名单过滤层断言失败")
        raise SystemExit(1)
    raise SystemExit(H.main([
        ("P10", mutate, "en 出现 the the"),
        ("P10", mutate_ur_real_defect,
         "ur 逐一重叠 ایک ایک 仍报红", "insight"),
        ("P10", mutate_sw_demonstrative_redup,
         "sw 指示词重叠 hilo hilo 仍报红（REG43 改稿不扩白名单）", "insight"),
        ("P10", mutate_sw_plain_repeat,
         "sw 普通同形重复仍报红", "insight"),
        ("P10", mutate_vi_real_repeat,
         "vi 真重复 không không 仍报红", "insight"),
    ]))
