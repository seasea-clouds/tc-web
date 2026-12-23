# -*- coding: utf-8 -*-
"""P77：法规解读段同序块的压缩比与数字锚存活

解读段是「结论 / 全链条走过一遍 / 例外与退路」的分层结构。压缩守 R21 上限时
压掉的必须只是修饰语：某块比中文母版同序块短得明显（低于该语族实测下沿），
或中文块里的数字在该块整个消失，都说明有一层被压没了。

v468（REG91 回流）：日期里的**月份**不参与数字锚。中文「2025 年 12 月 25 日」
在 40 多个语向按本语习惯写成「25 December 2025」/「25 Δεκεμβρίου 2025」，
月份是词形（P62 已明定「月份是词形，不判」），数字 12 必然不出现；此前把
月份算作硬锚，REG91 一篇就报 44 条 warning，全是同一形状的假阳。豁免只去掉
月份：年与日仍是硬锚，整条日期被压掉照样报红。
"""
import re
RULE = "P77"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG89 实测（GACC 公告 101）：ja 首段把「输华名单」压成「許可リスト」，"
                    "R21 压到 298 字符仍全绿；ko 首段同形（허용 목록丢「중국」）；"
                    "bn 把 ISPM 15 写成本语数字后，同块数字面组仍非空，P19/P36 都看不见。"
                    "机检 PASS ≠ 语义终审：本条只筛「压缩过头」与「同块数字锚丢失」两种"
                    "形状，给出待回读清单，不代替逐语直读。阈值取自本篇 47 语实测下沿"
                    "（非 CJK 1.12/1.94/2.49、CJK 0.96/0.89/1.14）再留一成余量。"
                    "v2（REG401 回流）：两处压缩丢层 emit 追加「还差 N 字符」（下沿×母版−当前），"
                    "编写者可一次改到位，不必从百分比反推。判定与档位不变。"
                    "v468（REG91 回流）：`YYYY 年 M 月 D 日` / `YYYY-MM-DD` 的月份"
                    "不参与数字锚，只豁免月份数字（P62 已定「月份是词形，不判」），"
                    "年与日照旧；该形状属忠实翻译，不是压缩丢层。"
                    "v2（REG349 回流）：金额按 P57_THOUSANDS 写本语千分位"
                    "（100,000 / 100.000 / 100 000），原按原始子串比对会把"
                    "「100000」判成缺失，一篇 40 语同形假阳；比对前剥离"
                    "合法分组分隔符，仍要求完整数字面存活。"
                    "v3（REG439 回流）：同段后一个日期常省年写成「11月22日」，"
                    "`YYYY 年 M 月 D 日` 正则匹配不到，月份 11 被当硬锚——40 余语"
                    "照本语写「22 November 2021」必然缺 11，一篇 40 条同形假阳；"
                    "无年的「M 月 D 日」一并只豁免月份。",
}

_MARK = "<!-- original -->"
_VIS_RE = r"[\s\*_`#>\-\[\]()]"
_FLOOR_OTHER = (0.80, 1.30, 1.55)
_FLOOR_CJK = (0.60, 0.65, 0.80)
_DIGIT_RE = r"\d{2,}"
_DATE_CN_RE = r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"
_DATE_MD_RE = r"(\d{1,2})\s*月\s*(\d{1,2})\s*日"
_DATE_ISO_RE = r"(\d{4})-(\d{1,2})-(\d{1,2})"


def _date_month_tokens(block):
    """zh 块里日期写法的月份数字（`YYYY 年 M 月 D 日` / `YYYY-MM-DD`）。

    月份在译语里普遍写作月名词形，数字面消失是忠实翻译而非压缩丢层；
    只豁免月份，年（4 位）与日仍留在 required 集里，日期整条丢失仍报红。
    """
    t = _norm_digits(block)
    out = set()
    for m in re.finditer(_DATE_CN_RE, t):
        out.add(m.group(2))
    # v3（REG439 回流）：同一段里后一个日期常省年写成「11月22日」，
    # `_DATE_CN_RE` 匹配不到就把它当硬锚，40 语照本语写「22 November 2021」
    # 必然缺 11——一篇 40 条同形假阳。无年的「M月D日」同样只豁免月份。
    for m in re.finditer(_DATE_MD_RE, t):
        out.add(m.group(1))
    for m in re.finditer(_DATE_ISO_RE, t):
        out.add(m.group(2))
    return out


def _vis(s):
    import re
    return len(re.sub(_VIS_RE, "", s))


def _blocks(text):
    # F-01（2026-12-13）：图片块的 _vis 会把 /images/... 的 URL 路径（约 100 字符）
    # 当解读文字计入，与中文图片块同序比较时必然报「压缩丢层」——单篇 24 语误报。
    # 图片说明（alt）与 URL 都不是解读层，逐块比较前剔除图片块。
    out = []
    for b in text.split("\n\n"):
        s = b.strip()
        if not s:
            continue
        if s.lstrip().startswith("!["):
            continue
        out.append(s)
    return out


def _norm_digits(s):
    out = []
    for ch in s:
        if ch.isdigit() and not ("0" <= ch <= "9"):
            try:
                import unicodedata
                out.append(str(unicodedata.digit(ch)))
                continue
            except (TypeError, ValueError):
                pass
        out.append(ch)
    return "".join(out)


# P57_THOUSANDS 真值：空格组/点组/逗号组；分隔符只在「数字 + 分隔符 + 恰好 3 位」
# 的分组形状上剥离，小数（1.5）与日期（25 December）不受影响。
_THOUSANDS = (",", ".", "\u00a0", " ", "'")


def _canon_digits(s):
    for sep in _THOUSANDS:
        s = re.sub(r"(?<=\d)" + re.escape(sep) + r"(?=\d{3}(?:\D|$))", "", s)
    return s


def _missing_anchors(zh_block, t_block):
    """中文块 required 数字锚在该译块缺失的清单（日期月份 / 千分位豁免）。

    单独成函数，供 `selftest/_interpret_date_anchor.py` 直接断言：
    月份豁免必须是「只减月份」，不能顺手把年/日或非日期数字一起放掉；
    千分位只还原分组，不许把数字面缩短（10000 仍缺 100000）。
    """
    z_digits = set(re.findall(_DIGIT_RE, _canon_digits(_norm_digits(zh_block))))
    if not z_digits:
        return []
    exempt = _date_month_tokens(zh_block)
    t_norm = _canon_digits(_norm_digits(t_block))
    return sorted(d for d in (z_digits - exempt) if d not in t_norm)


def run(view, emit):
    import re
    for art in view.articles:
        zh_body = art.body("zh") or ""
        if not zh_body:
            continue
        zh_head = (zh_body.split(_MARK, 1)[0] if _MARK in zh_body else zh_body)
        zh_blocks = _blocks(zh_head)
        zh_total = _vis(zh_head)
        if not zh_blocks or zh_total < 15:
            continue
        for lg in sorted(art.parsed):
            if lg == "zh":
                continue
            body = art.body(lg) or ""
            if not body:
                continue
            head = (body.split(_MARK, 1)[0] if _MARK in body else body)
            blocks = _blocks(head)
            t_total = _vis(head)
            cjk = lg in ("ja", "ko")
            # ① 整段压缩：整段只有中文的六成（CJK 四成）以下
            total_floor = 0.40 if cjk else 0.60
            if t_total < zh_total * total_floor:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "解读段整段疑似压缩丢层：译段 %d 字符，只有中文段的 %.0f%%"
                         "（下沿 %.0f%%，还差 %d 字符）——压缩只删修饰语，限定层与处置层必须留"
                         % (t_total, 100.0 * t_total / zh_total,
                            100.0 * total_floor,
                            int(zh_total * total_floor) - t_total))
            fl = _FLOOR_CJK if cjk else _FLOOR_OTHER
            for i in range(min(3, len(zh_blocks), len(blocks))):
                z_len = _vis(zh_blocks[i])
                if z_len < 60:
                    continue
                t_len = _vis(blocks[i])
                if t_len and t_len < z_len * fl[i]:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "解读第 %d 块疑似压缩丢层：译块 %d 字符，只有中文同序块的"
                         " %.0f%%（该语族下沿 %.0f%%，还差 %d 字符）"
                         % (i + 1, t_len, 100.0 * t_len / z_len, 100.0 * fl[i],
                            int(z_len * fl[i]) - t_len))
                if t_len:
                    missing = _missing_anchors(zh_blocks[i], blocks[i])
                    if missing:
                        emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                             "解读第 %d 块数字锚丢失：中文块有 %s，译块同序块没有"
                             "（数字锚逐块存活，换算成本语数词也会丢）"
                             % (i + 1, "、".join(missing[:4])))


