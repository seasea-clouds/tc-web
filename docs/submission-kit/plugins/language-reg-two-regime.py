# -*- coding: utf-8 -*-
"""R29：特殊化妆品注册 vs 普通化妆品备案——两制度词形不得压成同一词

REG284 实测：中文母版区分两项制度——特殊化妆品「注册」（registration）与
普通化妆品「备案」（filing/notification）。四类位置两词须并存且互不相同：
  · 解读段 b02（注册或备案编号电子比对；半成品免予注册或备案验核）——双动作；
  · 第 6 条第二段（特殊化妆品注册或者普通化妆品备案）——双动作；
  · 第 13 条（注册或者备案用样品）——双动作；
  · 第 34 条第二段（免予半成品的注册或者备案验核）——双动作；
  · b01（收货人备案）、b03（生产企业备案）——只应出现备案词。

三条子规则（全部 warning，存量不追溯）：
  A 压词：本语 registration 与 filing 词干相同，或缺任一角色词形 → 提示人工分译；
  B 同句缺一词：母版双动作块对齐到译文后，块内只命中其中一个角色 → 指出块号与缺哪个；
  C 制度错位：母版仅备案块对齐到译文后命中注册词 → 提示「备案位置出现注册词」。

词形表走受控词表 judge-forms（key=`R29|registration|lang` / `R29|filing|lang`），
词干为屈折词形公共前缀，匹配前 NFD 去符号 + casefold 子串包含（R27 教训：必须覆盖变格）。
"""
import re
import unicodedata

from plugins import _lexicon

RULE = "R29"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
# 校准为 warning：存量 47 语先不阻断；新篇据此提示人工复核，待存量清账后再评估升 error。
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-11-25 REG284 47 语审计回流：部分语把「注册」与「备案」两项制度压成"
          "同一个词形（双动作句读成「X 或 X」），或在收货人/生产企业备案位置误用注册词。"
          "母版可定位的双动作块（解读段 b02、第 6 条第二段、第 13 条、第 34 条第二段）"
          "与仅备案块（b01、b03）按母版块索引对齐译文；词形表以 judge-forms 数据驱动，"
          "增补语向/词干不必改判据。存量已交付法规两制度译法尚未逐篇清账，框架层无"
          "「已交付」状态位可供区分，故三条子规则先按 warning 提示人工复核，不按 error "
          "阻断；块数与母版不一致的语向跳过 B/C 对齐，避免错位误报。"
          "v2（REG372 回流 2026-12-04）：旧守卫仅凭「化妆品」字样进入判据，"
          "大冬会通关须知含「进境食品、化妆品、动植物及其产品」且「临时备案登记」"
          "为海关程序词，47 语 × 5 块共 202 条假 C warning；改为「特殊化妆品」与"
          "「普通化妆品」两制度标志并存才触发，单制度/泛化妆品稿一律跳过。",
}


def _norm(text):
    """NFD 剥离组合符号（变音/ tonos）后 casefold；希腊语 ώ/ώ、俄语 ё/е 类可比对。"""
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if not unicodedata.combining(c)).casefold()


# 「注册人、备案人」是两类主体名称的并列，不是「注册」与「备案」两套动作并存。
# 若不在判据前剥掉主体标签，几乎每条含「注册人、备案人」的条文都会被误判为
# 双动作块，REG290 实测一个语向可产生二十余条假 warning。
_ROLE_LABELS = re.compile("注册申请人|备案申请人|注册人|备案人|注册单位|备案单位")


def _strip_roles(block):
    return _ROLE_LABELS.sub("", block or "")


def _is_frontmatter(block):
    head = (block or "").lstrip()
    return head.startswith("---") or "\nslug:" in head[:300]


def _hit(stems, text):
    low = _norm(text)
    return any(_norm(s) in low for s in stems)


# REG442 回流：母版解读段常用「注册备案」连写作复合名词（「注册备案的产品」、
# 「卡住注册备案进度」），并非「注册或者备案」双动作选择；块内两词同现即判 dual
# 会把解读段误当双动作块，译语用一个概括词忠实翻译即报 B（本篇 68 warning）。
# 全库 540 份 zh mdx 探针：30 份含连写、48 份含显式双动作、19 份两者兼有——连写
# 是常见概括法。只有显式连接结构才算 dual；纯连写复合名词按单动作（filing）处理。
_EXPLICIT_DUAL = re.compile(r"注册(?:或者|或|和|及|与|、|或着)备案|备案(?:或者|或|和|及|与|、)注册")


def classify(master_blocks):
    """母版块索引 → dual（显式注册/备案双动作）/ filing（仅备案）/ other。"""
    out = {}
    for i, block in enumerate(master_blocks):
        if _is_frontmatter(block):
            out[i] = "other"
            continue
        body = _strip_roles(block)
        reg = "注册" in body
        fil = "备案" in body
        if reg and fil:
            # 「注册备案」连写复合名词不算双动作；先剥离连写再判显式结构
            residual = body.replace("注册备案", "")
            if _EXPLICIT_DUAL.search(residual) or ("注册" in residual and "备案" in residual):
                out[i] = "dual"
            else:
                # 纯连写（或连写+角色词已剥离）→ 泛指两者的概括词，既非双动作块
                # 也非单备案块；规则 B/C 都不适用（译语用一个概括词或分别写双词
                # 都忠实），判 other 跳过 B/C。
                out[i] = "other"
        elif fil:
            out[i] = "filing"
        else:
            out[i] = "other"
    return out


def applies(mblocks):
    """是否属于化妆品两制度篇：必须「特殊化妆品」与「普通化妆品」并存。

    REG372 回流：仅凭「化妆品」字样会把海关通关须知里「进境食品、化妆品、
    动植物产品」的临时备案登记误判为化妆品两制度，47 语 × 5 块假红。
    """
    joined = "\n".join(mblocks or [])
    return "特殊化妆品" in joined and "普通化妆品" in joined


def evaluate(lang, tblocks, mblocks, regs, fils):
    """纯函数：返回 [(子规则, 块号, 明细)]；供自检臂直测。"""
    findings = []
    # 规则 A：两制度压词 / 词形缺失（语向级）
    if not regs or not fils:
        missing = "备案(filing)" if not fils else "注册(registration)"
        findings.append(("A", -1, "本语 %s 词形缺失，两制度未分译，需人工补词" % missing))
    else:
        overlap = {_norm(s) for s in regs} & {_norm(s) for s in fils}
        if overlap:
            findings.append(("A", -1,
                             "两制度压为同一词干 %s，需人工分译注册/备案"
                             % sorted(overlap)))
    # 规则 B/C：按母版块索引对齐；块数不一致则跳过，避免错位误报
    if len(tblocks) != len(mblocks):
        return findings
    classes = classify(mblocks)
    for i, kind in classes.items():
        if kind == "other" or i >= len(tblocks):
            continue
        block = tblocks[i]
        reg_hit = _hit(regs, block)
        fil_hit = _hit(fils, block)
        if kind == "dual":
            if not reg_hit or not fil_hit:
                missing = "注册(registration)" if not reg_hit else "备案(filing)"
                findings.append(("B", i,
                                 "双动作块第%d块只命中 %s，缺 %s"
                                 % (i + 1,
                                    "注册" if reg_hit else "备案", missing)))
        elif reg_hit:
            findings.append(("C", i,
                             "备案位置（第%d块）出现注册词，制度错位" % (i + 1)))
    return findings


def run(view, emit):
    reg_map = _lexicon.judge_map(view, RULE, "registration")
    fil_map = _lexicon.judge_map(view, RULE, "filing")
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        mblocks = art.blocks(ml)
        # 本规则只判化妆品两制度（特殊化妆品注册 / 普通化妆品备案）。
        # 医疗器械等其它法规的「注册/备案」是通用程序词，不是两套制度；
        # 无此守卫时 REG286 47 语被误报 299 条（2026-11-25 实测）。
        # v2（REG372 回流 2026-12-04）：旧守卫只看「化妆品」字样，
        # 长春大冬会通关须知含「进境食品、化妆品、动植物及其产品」，
        # 其中「临时备案登记」是海关程序词，译语用 registrasie/registro 等
        # 通用「登记」词形被误判制度错位，47 语 × 5 块共 202 条假 warning。
        # 收紧为两制度标志**并存**才进入判据；仅出现「化妆品」不触发。
        if not applies(mblocks):
            continue
        for lg in sorted(art.parsed):
            regs = reg_map.get(lg, [])
            fils = fil_map.get(lg, [])
            tblocks = art.blocks(lg)
            for sub, idx, detail in evaluate(lg, tblocks, mblocks, regs, fils):
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "[%s] %s" % (sub, detail))


