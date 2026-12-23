# -*- coding: utf-8 -*-
"""自检：P60 —— 引号/括号配对与方向"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

FAM_OP, FAM_CL = chr(0x00AB), chr(0x00BB)                # « »


def mutate_de_ascii_close(work):
    # „ 开 + ASCII " 闭：闭引号跨族（应为 “）
    p = H.lang_file(work, "de")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + '\n\nDer Antrag heißt „Registrierung" im Formular.\n')


def mutate_fr_guillemet_mismatch(work):
    # « 开而无 » 闭：全文开/闭计数不等
    p = H.lang_file(work, "fr", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n«Bonjour au revoir.\n")


def mutate_fr_wrong_close(work):
    # « 开而闭引号写成 ”（错族）
    p = H.lang_file(work, "fr", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n«Bonjour ” au revoir.\n")


def mutate_ar_bracket_unbalanced(work):
    # RTL 语向括号缺配：( 无 )
    p = H.lang_file(work, "ar", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\n(طلب التسجيل لدى السلطة المختصة.\n")


def mutate_pl_mixed_family(work):
    # v2.09（F-11 #2）：同篇 „ 的闭符既写 “ 又写 ” → warning 混族
    p = H.lang_file(work, "pl", kind="regulation")
    H.write_body(p, H.body_of(p).rstrip("\n")
                 + "\n\nPierwsza „cytat“ uwaga.\n"
                 + "\n\nDruga „cytat” uwaga.\n")


def sample_broadcast():
    """v2.08 正向控制：fr 正文注入成对 «…» 后，P60 必须出现一条 info 级
    引号族采样播报（不计 error/warning），报文含 fr 与 «» 计数。"""
    dest, work = H._copy_fixture("regulation")
    try:
        p = H.lang_file(work, "fr", kind="regulation")
        H.write_body(p, H.body_of(p).rstrip("\n")
                     + "\n\n«Première citation» puis «seconde citation».\n")
        fams = [f for f in H._findings(work)
                if f.rule == "P60" and f.severity == "info"
                and f.slug.startswith("fr/") is False]
        # 条目级 info（slug 无 lang 前缀）＝采样播报
        entry_info = [f for f in fams if "/" not in f.slug
                      and "fr" in f.detail and FAM_OP in f.detail]
        assert entry_info, "P60 引号族采样播报缺失：%s" % fams
        base_err = [f for f in H._findings(work)
                    if f.rule == "P60" and f.severity != "info"]
        assert not base_err, "成对 «…» 不应触发 error：%s" % base_err
    finally:
        H._archive(dest)
    print("  P60  引号族采样 info 播报 OK（成对 «» 静默 + 条目级 info 含 fr «»）")


if __name__ == "__main__":
    sample_broadcast()
    raise SystemExit(H.main([
        ("P60", mutate_de_ascii_close, "de „ 用 ASCII 直引号闭"),
        ("P60", mutate_fr_guillemet_mismatch,
         "fr « 无 » 闭，开闭锁计数不等", "regulation"),
        ("P60", mutate_fr_wrong_close,
         "fr « 误用 ” 闭引号", "regulation"),
        ("P60", mutate_ar_bracket_unbalanced,
         "ar RTL 正文括号未配平", "regulation"),
        ("P60", mutate_pl_mixed_family,
         "pl 闭引号两族并现（F-11 #2）", "regulation"),
    ]))
