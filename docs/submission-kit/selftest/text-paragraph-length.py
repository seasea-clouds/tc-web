# -*- coding: utf-8 -*-
"""自检：W02 —— 超长段落（超母版膨胀系数）"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

LONG = ("Les documents doivent être présentés au bureau de douane compétent "
        "avant l'expédition, avec la liste des produits et l'attestation. ") * 6

ZH_LONG = ("跨境电子商务零售进口的商品监管要求涉及主体、商品与流向的三重核验，"
           "任何一项缺失都会在清单放行前被退回，企业需要提前把三份文件准备齐。") * 7

# v1.72 表块豁免正向控制：守恒单号/金额撑大的对账表（R5 实证 502 字符）
TBL_ROWS = [
    "| 对账单号 | 账期 | 交易笔数 | 应收（元） | 实收（元） | 差异（元） | 状态 | 操作 |",
    "| --- | --- | --- | --- | --- | --- | --- | --- |",
    "| DZ202609-01 | 2026-09 | 3165 | 1426500.00 | 1426500.00 | 0.00 | 已对平 | 详情 日志 |",
    "| DZ202609-02 | 2026-09 | 1208 | 544320.00 | 544218.00 | 102.00 | 待核销 | 详情 日志 |",
    "| DZ202608-01 | 2026-08 | 4201 | 1923400.00 | 1923400.00 | 0.00 | 已对平 | 详情 日志 |",
    "| DZ202608-02 | 2026-08 | 962 | 431180.00 | 431180.00 | 0.00 | 已对平 | 详情 日志 |",
    "| DZ202607-01 | 2026-07 | 3846 | 1755900.00 | 1755868.00 | 32.00 | 已对平 | 详情 日志 |",
]


def mutate(work):
    # fr 首段写到 700+ 字符：母版段长 × 6.0 也放不下
    p = H.lang_file(work, "fr")
    blocks = H.body_of(p).split("\n\n")
    for i, b in enumerate(blocks):
        if b.strip() and not b.strip().startswith(("#", "-", "!")):
            blocks[i] = LONG.strip()
            break
    H.write_body(p, "\n\n".join(blocks))


def mutate_zh(work):
    # zh 母版散文块 400+ 字符：母版对齐恒为 False，按 CJK 绝对阈值 340 必报
    p = H.lang_file(work, "zh")
    blocks = H.body_of(p).split("\n\n")
    for i, b in enumerate(blocks):
        if b.strip() and not b.strip().startswith(("#", "-", "!", "|")):
            blocks[i] = ZH_LONG.strip()
            break
    H.write_body(p, "\n\n".join(blocks))


def table_exempt():
    """正向控制：zh 母版注入 7 行 md 表（>340 字符，单号金额守恒形态），
    W02 必须静默——表格不是散文，膨胀判据不适用（v1.72）。"""
    tbl = "\n".join(TBL_ROWS)
    assert len(tbl) > 340, len(tbl)
    dest, work = H._copy_fixture("insight")
    try:
        p = H.lang_file(work, "zh")
        H.write_body(p, H.body_of(p).rstrip("\n") + "\n\n" + tbl + "\n")
        hits = [f for f in H._findings(work) if f.rule == "W02"]
        assert not hits, "表块未豁免（v1.72 失效）：%s" % hits
    finally:
        H._archive(dest)
    print("  W02  表块豁免正向控制 OK（zh 母版 %d 字符 md 表静默）" % len(tbl))


# v1.73 th 单列 4.9（2026-12-02 A-10 实证）：fixture zh 块4 为 102 字符
# 图片锚点（判据只跳过 `-`/`|` 开头，`![` 不跳过），作 th 膨胀基准。
#   正向：th 块4 注 430 字符（膨胀 4.22，> 默认 DENSE 4.0、<= th 覆盖 4.9）
#         必须静默——覆盖系数放行自然膨胀。
#   负向：th 块4 注 520 字符（膨胀 5.10，> 4.9）必须报红——真注水照报。
TH_BASE = "การทดลองตลาดปริมาณน้อยเดินตามจังหวะกระชับได้ โดยเริ่มจากตรวจสอบบัญชี"


def th_ratio_override():
    dest, work = H._copy_fixture("insight")
    try:
        zp = H.lang_file(work, "zh")
        tp = H.lang_file(work, "th")
        zblocks = H.body_of(str(zp)).split("\n\n")
        tblocks = H.body_of(str(tp)).split("\n\n")
        base_idx = next((i for i, b in enumerate(zblocks)
                         if b.strip() and not b.strip().startswith(("-", "|"))
                         and len(b.strip()) >= 100), None)
        assert base_idx is not None, "fixture 找不到 >=100 字符非列表/表 zh 块"
        zlen = len(zblocks[base_idx].strip())
        assert zlen == 102, "fixture zh 基准块应为 102 字符（实际 %d）" % zlen
        th = lambda n: (TH_BASE * (n // len(TH_BASE) + 1))[:n]   # noqa: E731
        # 正向：膨胀 4.22（430/102），在 4.0~4.9 区间 → 静默
        tblocks[base_idx] = th(430)
        H.write_body(str(tp), "\n\n".join(tblocks))
        hits = [f for f in H._findings(work)
                if f.rule == "W02" and f.slug.startswith("th/")]
        assert not hits, "th 膨胀 4.22 未放行（v1.73 覆盖失效）：%s" % hits
        # 负向：膨胀 5.10（520/102）> 4.9 → 报红
        tblocks[base_idx] = th(520)
        H.write_body(str(tp), "\n\n".join(tblocks))
        hits = [f for f in H._findings(work)
                if f.rule == "W02" and f.slug.startswith("th/")]
        assert hits, "th 膨胀 5.10 未报红（v1.73 阈值失效）"
    finally:
        H._archive(dest)
    print("  W02  th 覆盖 4.9 正向 4.22 静默 / 负向 5.10 报红 OK")


# v1.74 原文区豁免：法规 fixture 母版自带 `<!-- original -->` 标记。
#   正向：标记**之后**照录 700+ 字符（zh/fr 同位）→ 必须静默；
#   负向：标记**之前**导语区注入 700+ 字符 → 必须照报（豁免不越界）。
FR_ORIGINAL = ("Conformément à la loi sur la sécurité alimentaire, les entreprises "
               "étrangères doivent soumettre une demande d'enregistrement complète "
               "auprès de l'administration des douanes avant toute exportation, "
               "et présenter un rapport annuel d'auto-contrôle au premier trimestre. ") * 3


def _long_zh(n):
    zh = ("海关总署公告原文：根据《中华人民共和国食品安全法》及其实施条例，"
          "进口食品境外生产企业应当向海关总署申请注册并提交完整材料，"
          "未获注册企业的产品一律不得向中华人民共和国境内出口，"
          "已获注册企业应当在每年第一季度提交上一年度自查报告备查。")
    return (zh * (n // len(zh) + 1))[:n]


def original_zone_exempt():
    assert len(FR_ORIGINAL.strip()) > 700 and len(_long_zh(760)) > 700
    dest, work = H._copy_fixture("regulation")
    try:
        zp = H.lang_file(work, "zh", kind="regulation")
        fp = H.lang_file(work, "fr", kind="regulation")
        # 正向：标记后追加超长照录块 → 静默
        H.write_body(str(zp), H.body_of(str(zp)).rstrip("\n") + "\n\n"
                     + _long_zh(760) + "\n")
        H.write_body(str(fp), H.body_of(str(fp)).rstrip("\n") + "\n\n"
                     + FR_ORIGINAL.strip() + "\n")
        hits = [f for f in H._findings(work)
                if f.rule == "W02" and (f.slug.startswith("fr/")
                                        or f.slug.startswith("zh/"))]
        assert not hits, "原文区块未豁免（v1.74 失效）：%s" % hits
        # 负向：标记**前**导语区注入 700+ → 照报（豁免不越界）
        zp2 = H.lang_file(work, "zh", kind="regulation")
        blocks = H.body_of(str(zp2)).split("\n\n")
        zi0 = next(i for i, b in enumerate(blocks) if "original -->" in b)
        blocks[max(zi0 - 1, 0)] = _long_zh(720)
        H.write_body(str(zp2), "\n\n".join(blocks))
        hits2 = [f for f in H._findings(work)
                 if f.rule == "W02" and f.slug.startswith("zh/")]
        assert hits2, "标记前导语区 720 字符未报红（豁免越界）"
    finally:
        H._archive(dest)
    print("  W02  原文区豁免 OK（标记后 zh 760/fr 7xx 静默；标记前 720 照报）")


# v1.74 母版列举段放宽正向控制：母版导语区（标记前）注入 ≥5 顿号列举单段
# （≥120 字符），fr 在标记前注入 780 字符长段且多插一块（块数失配 → 未对齐
# → 比值放行不可用，只有 cap 800 能放行）；负向：母版无列举 → 同长照报
# （cap 只在有列举时生效）。insight 线 700+ 报红由 H.main 既有 case 承担。
ENUM_ZH = ("海关总署二〇二六年修订的《进出口食品安全监督管理办法》配套实施细则明确，"
           "海关对备案管理、申报核验、日常巡查、抽样检验、风险评估、信用管理、"
           "召回处置、信息公示等环节实施监督，由属地海关按分工执行并定期汇总上报，"
           "相关企业应当在此之前完成内部自查与人员培训，确保各项记录完整可追溯。")
_FR_SENT = ("Les documents à présenter comprennent la déclaration d'enregistrement, "
            "la liste des produits importés et l'attestation d'origine. ")


def enumerated_relax():
    assert ENUM_ZH.count("、") >= 5 and len(ENUM_ZH) >= 120, "列举夹具不达标"
    fr_long = (_FR_SENT * 12)[:780].strip()
    assert 700 < len(fr_long) < 800, "fr 夹具须落在 (700, 800)：%d" % len(fr_long)
    dest, work = H._copy_fixture("regulation")
    try:
        zp = H.lang_file(work, "zh", kind="regulation")
        fp = H.lang_file(work, "fr", kind="regulation")
        zblocks = H.body_of(str(zp)).split("\n\n")
        zi0 = next(i for i, b in enumerate(zblocks) if "original -->" in b)
        zblocks.insert(zi0, ENUM_ZH)                    # 标记前插列举单段
        H.write_body(str(zp), "\n\n".join(zblocks))
        fblocks = H.body_of(str(fp)).split("\n\n")
        fi0 = next(i for i, b in enumerate(fblocks) if "original -->" in b)
        fblocks[fi0 - 1] = fr_long                      # 标记前长段
        fblocks.insert(fi0, fr_long)                    # 再插两块 → 与母版
        fblocks.insert(fi0 + 1, fr_long)                # 块数失配（未对齐）
        H.write_body(str(fp), "\n\n".join(fblocks))
        hits = [f for f in H._findings(work)
                if f.rule == "W02" and f.slug.startswith("fr/")]
        assert not hits, "列举段未放宽（v1.74 cap 失效）：%s" % hits
    finally:
        H._archive(dest)
    # 负向：母版无列举单段 → 同长 780 照报（cap 不生效）
    dest2, work2 = H._copy_fixture("regulation")
    try:
        zp = H.lang_file(work2, "zh", kind="regulation")
        fp = H.lang_file(work2, "fr", kind="regulation")
        fblocks = H.body_of(str(fp)).split("\n\n")
        fi0 = next(i for i, b in enumerate(fblocks) if "original -->" in b)
        fblocks[fi0 - 1] = fr_long
        fblocks.insert(fi0, fr_long)
        fblocks.insert(fi0 + 1, fr_long)
        H.write_body(str(fp), "\n\n".join(fblocks))
        hits = [f for f in H._findings(work2)
                if f.rule == "W02" and f.slug.startswith("fr/")]
        assert hits, "母版无列举时 780 字符未照报（cap 越界）"
    finally:
        H._archive(dest2)
    print("  W02  列举段放宽 OK（母版列举 → fr 780 未对齐静默；无列举照报）")


if __name__ == "__main__":
    table_exempt()
    th_ratio_override()
    original_zone_exempt()
    enumerated_relax()
    raise SystemExit(H.main([("W02", mutate, "fr 首段 700+ 字符"),
                             ("W02", mutate_zh, "zh 母版散文 400+ 字符绝对阈值")]))
