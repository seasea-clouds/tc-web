# -*- coding: utf-8 -*-
"""W02：超长段落（膨胀感知）

绝对阈值按文字系统分档；与母版逐块对齐成功时，长度 ≤ 母版段长 × 膨胀系数
视为翻译自然膨胀放行；对齐失败退回纯绝对阈值。
"""
from core.consts import CJK_LANGS

# W02_EXPANSION_CJK（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）

W02_EXPANSION_CJK = 1.5

# W02_EXPANSION_DENSE（原 core/consts/thresholds.py，第四批 4a 归位：单用名随判据走）

W02_EXPANSION_DENSE = 4.0

# W02_EXPANSION_LATIN（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）
# v1.59 W02 膨胀感知系数：译文段长 ≤ 母版段长 × 系数时视为自然膨胀放行。
# REG1（法律条文，中文高度浓缩）实测拉丁膨胀 2.9-5.5x（中位 3.86x）；
# 普通博客正文膨胀 1.5-2.5x 更在射程内。
# v1.71 按 M1-M3 实测回填：拉丁峰值为 el 5.02x（中文 98 字符的希腊文
# 段落 492 字符，内容逐句对应、无冗余），5.0 差 0.02 仍报假红，上调 5.1；
# th 峰值 3.56x（M3 第 23 段），3.0 连报 6 段，上调 3.6。系数只放行
# 「与母版逐块对齐且段长成比例」的段落，真正的注水段在绝对阈值处仍会报。
# v2.09 按 REG13 逐块对齐实测再校准：47 语 × 75 块里超 400 字符的 393 段
# 全部是逐句对应的自然膨胀，峰值拉丁 el 5.97x（zh 120 字 → 717 字符）、
# fr 5.92x（zh 89 字 → 527）、dense th 3.91x。旧系数 5.1/3.6 在 19 语上
# 报了 19 条咨询噪声。整类放宽不做——仍要求与母版逐块对齐且段长成比例，
# 绝对阈值 400/340/300 也不动，真注水段照旧出声。
W02_EXPANSION_LATIN = 6.0

# DENSE_SCRIPT_LANGS（原 core/consts/thresholds.py，第四批 4a 归位：单用名随判据走）
# 同样「单字成词」的语言：字符数比词数更接近阅读负担，
# 超长段落判定使用更紧的阈值（见 MAX_PARAGRAPH_CHARS_CJK）。
DENSE_SCRIPT_LANGS = CJK_LANGS | {"th", "my", "km", "lo"}

# MAX_PARAGRAPH_CHARS（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）
# W02 超长段落：按文字系统给出不同口径。
# 拉丁/西里尔/希腊等语言一个字符≈半个词，400 字符约等于 70 词；
# 中日韩等语言一个字符≈一个词，同样篇幅的段落阅读负担更重，
# 因此对这类语言收紧阈值，避免同一内容在不同语言上判定不一致。
MAX_PARAGRAPH_CHARS = 400

# MAX_PARAGRAPH_CHARS_CJK（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）

MAX_PARAGRAPH_CHARS_CJK = 340

# MAX_PARAGRAPH_CHARS_DENSE（原 core/consts/metadata.py，第四批 4a 归位：单用名随判据走）

MAX_PARAGRAPH_CHARS_DENSE = 300

# v1.74 母版列举段放宽上限（db-write-2 REG401 诉求）：母版同块是「单段内
# 多项列举」（≥5 个 、，, 分隔）时，译文逐项展开天然超绝对阈值（fr 第七条
# 十类监督 698 字符对母版 250 字符实证），列举项不能删、拆段又破 P23 对齐。
# 对这类篇目把译语上限放宽到 800——仍远超正常散文段，真注水照报。
W02_LIST_LIMIT = 800

RULE = "W02"
RULES = [RULE]
PHASE = 60
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

# 逐语膨胀系数覆盖（判据层，不改 core 常量）。
# REG319 实证：《专利法（2020 年修正）》58 块，ko 对 zh 母版逐块膨胀
# p50=1.51、p90=1.57、max=1.72（谚文法律文本的自然篇幅，不是注水），
# 与 ja（p50=1.29、max=1.43）同挂 CJK 档 1.5，一次误报 24 段。
# ko 单列 1.9（留约 10% 余量）；ja 仍走 1.5，真注水（> 母版 1.9 倍）照报。
# th 单列 4.9（A-10 实证 2026-12-02）：th 属 DENSE 档 4.0，但 62 篇存量
# 逐块对齐实测 641 个 >300 字符段 p99.8=4.17、max=4.41，且超 4.0 的 3 段
# （A-10 块7 4.06、O8 4.17/4.41）读稿均为忠实自然翻译（泰语对中文天然膨胀
# 高，非注水）。max×1.1=4.85 取 4.9 留约 11% 余量；真注水（> 母版 4.9 倍）照报。
_RATIO_OVERRIDE = {"ko": 1.9, "th": 4.9}

RATIONALE = {
    RULE: "v1.59 膨胀感知：REG1 实证法律条文中文 100–150 字符、拉丁译文 400–650 "
                    "字符（膨胀 2.9–5.5x，中位 3.86x），按绝对阈值判会 43 语整批误报。"
                    "改为「与母版逐块对齐且成比例即放行」——只放行长度 ≤ 母版段长 × "
                    "系数的段落，超系数且超绝对阈值的仍报；对齐失败（块数不同，P23 另报）"
                    "退回纯绝对阈值，不得整体放宽。v1.71 按实测回填 el 5.02、th 3.56，"
                    "系数上调至 5.1/3.6。报告改为汇总式全量枚举，不再只报首个异常段。"
                    "en 不纳入（2026-11-12 实测裁决）：纳入只新增 1 条假阳性——"
                    "REG11 第5段 559 字符对母版 92 字符（6.08x），该段是含中韩机构"
                    "全称的公告开篇长句，膨胀合法；比值放行在短母版块上分母过小、"
                    "不稳定，重标定需连系数一起改，属独立判据重构。"
                    "v1.72 表块豁免（2026-11-14 R5 实证）：`-` 列表块早已跳过，"
                    "`|` 表块漏列——守恒数字撑大的母版表（502 字符 DZ 对账表）"
                    "在 parity 开启后按母版绝对阈值必报假阳性。表格不是散文，"
                    "膨胀判据不适用；逐格核对由 S12/逐语审计承担。"
                    "v1.73 th 单列 4.9（2026-12-02 A-10 实证）：th 走 DENSE 4.0，"
                    "但 62 篇存量逐块对齐实测 641 个 >300 字符段 p99.8=4.17、"
                    "max=4.41，超 4.0 的 3 段（A-10 块7 4.06、O8 4.17/4.41）"
                    "读稿均为忠实自然翻译——泰语对中文天然膨胀高，非注水。"
                    "判据层单列 4.9（max×1.1 留约 11% 余量，同 ko 1.9 先例）；"
                    "真注水（> 母版 4.9 倍）照报。",
}


def _original_zone_start(body):
    """`<!-- original -->` 标记所在块序号（0 起）；无标记返回 None。

    法规线母版在导语后用该标记声明「以下是官方原文照录」（REG1/REG100
    实证，译语同位保留标记）：原文块 500–750 字符是照录常态，膨胀判据
    不适用（db-write-2 REG401 诉求）。
    """
    for pi, para in enumerate(body.split("\n\n")):
        if "<!-- original -->" in para:
            return pi
    return None


def _master_enumerated(body):
    """母版是否存在「单段多项列举」段（≥5 个顿号/逗号且 ≥120 字符，
    非列表/表格/标题块）。存在即触发本语 W02_LIST_LIMIT 放宽。"""
    for para in body.split("\n\n"):
        t = para.strip()
        if not t or t.startswith(("-", "|", "#", ">")):
            continue
        n = t.count("、") + t.count("，") + t.count(",")
        if n >= 5 and len(t) >= 120:
            return True
    return False


def run(view, emit):
    for art in view.articles:
        if not art.parity_on:
            continue
        ml = art.master_lang
        base = [p for p in art.master_body.split("\n\n") if p.strip()]
        for lg in sorted(art.parsed):
            # en 整段跳过（2026-11-12 裁决，非遗留 TODO）：全库实测把 en 纳入
            # 只新增 1 条——REG11 第 5 段 559 字符 / 母版 92 字符 = 6.08x，而那段
            # 是一句堆了中韩两方机构全称的公告开篇，属合法自然膨胀，不是缺陷。
            # 根因是「比值放行」在短母版块上不稳定（分母 92 太小），不是 en 该免检；
            # 要动就得连系数一起重标定，属判据重构，不在收尾批次里夹带。
            # 盲区范围有限：en 是首个译语、人工过读最重，且篇幅类另有 P23/P24 兜底。
            if lg == "en":
                continue
            body = art.body(lg) or ""
            paras = [p for p in body.split("\n\n") if p.strip()]
            aligned = bool(base) and lg != ml and len(paras) == len(base)
            # v1.74 两路豁免：① 原文区（译语标记优先，未对齐时按母版标记
            # 对齐位兜底）；② 母版含单段多项列举 → 译语上限放宽到 800
            # （只对译语放宽：母版自身超长仍按绝对阈值照报，母版注水由
            # 中文单源流程管，不在膨胀判据里兜底）。
            oz_self = _original_zone_start(body)
            oz_master = _original_zone_start(art.master_body) if aligned else None
            limit_cap = (W02_LIST_LIMIT
                         if lg != ml and _master_enumerated(art.master_body)
                         else None)
            ratio = (W02_EXPANSION_CJK if lg in CJK_LANGS
                     else W02_EXPANSION_DENSE if lg in DENSE_SCRIPT_LANGS
                     else W02_EXPANSION_LATIN)
            ratio = _RATIO_OVERRIDE.get(lg, ratio)
            over = []
            for pi, para in enumerate(paras):
                # 列表块与表格块豁免：长度由守恒的流水号/金额/单号撑大
                # （G1 流水列表 791 字符、R4 状态表 472/481、R5 对账表 502 实证），
                # 不是翻译膨胀；且母版 zh 对齐恒为 False，只能按绝对阈值判，
                # 表块必报假阳性。跳过与 `-` 同性质，`|` 补齐（v1.60）。
                if para.strip().startswith(("-", "|")):
                    continue
                if oz_self is not None and pi >= oz_self:
                    continue
                if oz_master is not None and pi >= oz_master:
                    continue
                if lg in CJK_LANGS:
                    limit = MAX_PARAGRAPH_CHARS_CJK
                elif lg in DENSE_SCRIPT_LANGS:
                    limit = MAX_PARAGRAPH_CHARS_DENSE
                else:
                    limit = MAX_PARAGRAPH_CHARS
                if limit_cap is not None:
                    limit = max(limit, limit_cap)
                if len(para) <= limit:
                    continue
                if aligned and len(para) <= len(base[pi].strip()) * ratio:
                    continue
                over.append((pi + 1, len(para), limit))
            if over:
                detail = "; ".join("第%d段 %d 字符(上限 %d)" % o for o in over[:3])
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "存在超长段落 %d 处: %s%s" % (
                         len(over), detail,
                         "" if aligned else "；未与母版对齐，按绝对阈值判"))


