# -*- coding: utf-8 -*-
"""P166：解读块（母版前三个块）译文超长 / 单块增写

REG419（2026-12-12）实测：47 语里有 11 语把开篇解读写成初稿长文——
id 1212、ms 1208、sw 1195、az 1138、ka 1305、hy 1245、ne 1088、ja 372、ko 344
（母版中文仅 276 字）。既有判据没人报这个量：机检给出 PASS（0 error），
只有稿子被打包后由人工通读才发现「解读比母版多一倍」。REG397 同类问题
（37 语解读 1300–1670 字符）当时只在 FEEDBACK 里写了建议，没有落成判据，
于是同一坑在下一篇原样复现——本条把它做成常驻判据。

口径：
- 母版（zh）前三个块 = 开篇解读；译文对应前三块合计去空白字符数
  非 CJK 语 ≤1000、ja/ko ≤300（与 REG397/REG419 的 BRIEF 一致）。
- 超限即 error：修法是压缩解读，不是删段（三段结构保留）。
- 单块增写：母版该块 ≥40 字而译文该块 > max(4×母版, 450)，
  说明该块被扩写成小论文，单独报一条（每语最多一条，避免刷屏）。
"""
import re

RULE = "P166"
RULES = [RULE]
PHASE = 20
CATEGORY = "text"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

COVERAGE = {"langs": "all", "zones": ["body"]}

# F-01（2026-12-13）实测：洞察文章开篇是叙事导入，没有「适用范围—做法—要求」
# 三段解读。本判据把文章前三个块当解读段，其中第 3 块是图片块，_vis 会把图片
# URL 路径约 100 字符计入「解读文字」，CJK 预算 1.09×母版（320 字→349）又与
# 叙事译文的自然扩张（ja 354、ko 334）冲突，单篇 9 语误报（P166 error）而正文
# 逐句核对与母版一致。法规解读的三段口径不适用于洞察线，射程收回到 regulation；
# 洞察线开篇长度仍由 W02 段长与人工审计把关，不放宽任何法规线阈值。
RATIONALE = {
    RULE: "REG419（2026-12-12）：11 语开篇解读超长（最高 1305 字符对母版 276 字），"
          "机检给 PASS，人工通读才发现；REG397 只写进 FEEDBACK 未落判据，问题复现。"
          "本条按母版前三个块设字符预算，超限即 error，并单独报单块增写。",
}

BUDGET_CJK = 300          # ja/ko 下限：母版很短时的小题量保护
BUDGET = 1000             # 其余语种下限
CJK = {"ja", "ko"}

# FEEDBACK 2026-12（E-10）：预算原为固定值 1000/300，母版开篇一旦本身超过
# 下限，判据会把「照着母版翻」也判成超长：E-10 母版开篇 323 字 > CJK 预算
# 300，ja/ko 无论怎么压都不可能达标（压到 300 反而比母版短 7%）。
# 改为「预算随母版长度缩放，取固定下限与缩放值的较大者」，倍率由判据自身的
# 校准点反推：原判据在母版 276 字时给 1000（非 CJK）/ 300（ja/ko），
# 即 3.62 / 1.09。等比缩放后，母版更长的篇目不再被判成超长，母版为 276 字
# 的篇目预算与改动前完全一致，判据严厉程度不变。
# 参考：submission/ 全量已发布稿开篇三块 / 母版 的比值分位（2026-12-13 实测）
#   ja p50 1.13 / p95 1.60；ko p50 1.09 / p95 1.43；
#   en p50 3.27 / p95 4.04；de p50 3.49 / p95 4.56；id p50 3.42 / p95 4.20。
RATIO = 3.62
RATIO_CJK = 1.09


def _budget(ztotal, lg):
    if lg in CJK:
        return max(BUDGET_CJK, int(round(RATIO_CJK * ztotal)))
    return max(BUDGET, int(round(RATIO * ztotal)))


def _vis(s):
    return len(re.sub(r"\s+", "", s or ""))


def run(view, emit):
    for art in view.articles:
        try:
            zb = art.blocks("zh")
        except Exception:                                    # noqa: BLE001
            continue
        if not zb:
            continue
        base = zb[:3]
        zlen = [_vis(b) for b in base]
        for lg in art.langs:
            if lg == "zh":
                continue
            try:
                tb = art.blocks(lg)
            except Exception:                                # noqa: BLE001
                continue
            head = tb[:3]
            total = sum(_vis(b) for b in head)
            lim = _budget(sum(zlen), lg)
            if total > lim:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "开篇解读三块合计 %d 字符（去空白），超过本语预算 %d（母版中文 %d 字）："
                     "这是把解读写成初稿长文，不是翻译量不足；请按母版三段的意思压缩，"
                     "保留「适用范围—做法—要求」三段结构，不要删段、不要另加背景：%r"
                     % (total, lim, sum(zlen), head[0][:40] if head else ""))
                continue
            worst = None
            for i in range(min(3, len(head))):
                t = _vis(head[i])
                z = zlen[i] if i < len(zlen) else 0
                if z >= 40 and t > max(int(4.0 * z), 450):
                    if worst is None or t - z > worst[1] - worst[2]:
                        worst = (i, t, z)
            if worst:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "解读第 %d 块单块增写：译文 %d 字符、母版 %d 字（比值 %.1f）："
                     "该块被扩写成说明文；按母版句意逐句对应，删掉母版没有的背景与举例"
                     % (worst[0] + 1, worst[1], worst[2], worst[1] / max(worst[2], 1)))
