# -*- coding: utf-8 -*-
"""P57：同一语种内小数点与千分位必须统一按本语规范书写

33 语用小数逗号、其余用小数点；千分位按语种取空格 / 点 / 逗号。P04/P19/P55
用 NUM_SEP 同时收两种分隔符，混写全放行——只有逐语一致性判据能抓。

IPv4 掩码（B-14 回流 v1.75）：政府业务系统常用裸 IP 访问（海关总署输华食品
目录系统 43.248.49.223）。IPv4 的四段点分是地址结构，不是「带千分位的数」，
判据却把 `43.248` 当成「千分位应为 ','」，47 语各报一条 warning。掩码按等长
替换为 `X`，偏移与行号不变。
"""
import re

from core.consts import _P57_CLAUSE_RE, P57_DECIMAL_COMMA
from core.textutil import separator_hits, separator_shapes

# 点分四段、每段 1–3 位；前向禁接数字或点；尾向只禁数字——
# 尾向若也禁点，西文句末「…43.248.49.223.」的句点会把整个 IP 从匹配里
# 挤出去（v1.75 实测缺陷：fa/en 等句点=ASCII 的语向 28 语全报，zh 碰巧
# 句末是中文句号才通过）。「IP+句号」的句点保留在匹配之外，掩码等长只
# 覆盖四段数字。「第 8.8 条」不受影响：两段数字不满足四段结构。
IPV4_RE = re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?!\d)")


def _mask_ipv4(text):
    """把 IPv4 等长替换为 X：地址不是数字格式问题，不参与小数/千分位判定。"""
    return IPV4_RE.sub(lambda m: "X" * len(m.group(0)), text)

# 化学名位次记号（2,5-二甲基、1,2,4-三唑、3,4,5-三甲氧基）：逗号是位次分隔符，
# 不是千分位也不是小数点。形状：1–2 位数 + (逗号 + 1–2 位数){1,3} + 连字符
# 紧跟字母或 CJK；尾向必须接连字符，避免把真千分位 `12,500` 掩掉。
_LOCANT_RE = re.compile(
    r"(?<![\d.,])\d{1,2}(?:,\d{1,2}){1,3}-"
    r"(?=[^\W\d_])")


def _mask_locant(text):
    """把化学位次记号等长替换为 X：位次逗号不参与小数/千分位判定。"""
    return _LOCANT_RE.sub(lambda m: "X" * len(m.group(0)), text)


# 行首编号（`1.1　物质名`、`2.13　…`）：附表行锚点，编号里的点是层级分隔符，
# 不是小数点也不是千分位；小数逗号语向照抄母版后每行报一条（22 行）。
# 只吃「行首 1–2 位数(+.1–2 位数){1,3} + U+3000」，真数值不受影响。
_NUMBERING_RE = re.compile(r"(?m)^\d{1,2}(?:\.\d{1,2}){1,3}(?=\u3000)")


def _mask_numbering(text):
    """把行首编号等长替换为 X：编号不是数值，不参与小数/千分位判定。"""
    return _NUMBERING_RE.sub(lambda m: "X" * len(m.group(0)), text)


# 食品类别号（GB 2760 体系：01.03.02、14.01、14.0、13.01~13.04）是法定标识符，
# 点号是层级分隔符。判别式：首段恰 2 位数字（01–16 的类号），且**后面不跟计量单位**
# ——含量值（85.0 g/100 g、98.5 g/100 g）后面必跟单位/百分号，仍照旧参与判定。
# v2.25（REG323 回流）：单位必须整词匹配（右边界 `(?![\w])`）。tr 写
# 「13.05 gıda kategorisi」（gıda＝食品），旧写法把 `g` 当前缀吃掉整词，类别号
# 未被掩而误报 3 处；加右边界后「85.0 g/100 g」仍照判（g 后是 `/`）。
_CATEGORY_CODE_RE = re.compile(
    r"(?<![\d.])\d{2}\.\d{1,2}(?:\.\d{1,2})*(?![\d,])"
    r"(?!\s*(?:mg|kg|kcal|ml|mL|g|l|L|%|℃)(?![\w]))")


def _mask_category_code(text):
    """把食品类别号等长替换为 X：类号不是小数，不参与小数/千分位判定。"""
    return _CATEGORY_CODE_RE.sub(lambda m: "X" * len(m.group(0)), text)


# v2.26（F-04 48 语实证，2026-12-13）：`4.184`/`4,184`（1 千卡≈4.184 千焦）
# 这类**三位小数**，在「分隔符＝本语小数符」的语向被 P57_THOU_RE 读成
# 「千分位写错」——en/zh 等 21 语报「千分位应为 ','」，33 个小数逗号语向
# 报「千分位应为 ' '」，48 语各一条，全部是假阳。三位尾组的小数与千分位
# 在形状上不可区分，只能借母版判读：母版有同形三位小数（`#.###`）且没有
# 同形千分位（`#,###`）时，本地化写成 `4,184` 就是正确小数，不参与千分位判定。
_DEC3_RE = re.compile(r"(?<![\d.,])(\d{1,3})([.,])(\d{3})(?![\d.,])")


def _mask_decimal_sep(text, lg=None, mirror=None):
    """把「分隔符＝本语小数符、母版同形为三位小数」的 token 等长掩为 X。"""
    if not lg or not mirror:
        return text
    dec = "," if lg in P57_DECIMAL_COMMA else "."

    def repl(m):
        if m.group(2) != dec:
            return m.group(0)             # 不是本语小数符，交回千分位判据
        frac = "#" * len(m.group(1))
        if (frac + ".###") in mirror and (frac + ",###") not in mirror:
            return "X" * len(m.group(0))
        return m.group(0)                 # 母版同形是千分位：照旧报

    return _DEC3_RE.sub(repl, text)


def _mask(text, lg=None, mirror=None):
    """P57 统一掩码：IPv4 + 化学位次记号 + 行首编号 + 食品类别号 + 小数符歧义。

    `lg`/`mirror` 只服务 v2.26 的「分隔符＝本语小数符」歧义掩码；不给时
    该层空转（自检臂与历史调用点按旧签名仍可用）。
    """
    return _mask_category_code(
        _mask_numbering(_mask_locant(
            _mask_decimal_sep(_mask_ipv4(text), lg, mirror))))


RULE = "P57"
RULES = [RULE]
PHASE = 50
CATEGORY = "numbers"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "warning"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body', 'frontmatter']}

RATIONALE = {
    RULE: "v1.74 A1 审读实测：r1 在 de/nl/es/pt 等语混用 9.1 与 9,1、5,000 与 "
                    "5.000，P04/P55 都放行（NUM_SEP 两者都收），跨语数字判据看不见"
                    "同篇内部的排版分裂。v1.94 做过「豁免镜像母版形」的反证实验："
                    "把 M1 443 处、A8 336 处、M2 46 处按本语规范本地化后官方尺 0 error"
                    "0 warning，说明本地化一条都不撞跨语判据——所以豁免不做，只在文案"
                    "上把「镜像母版形」标出来。v2.20 追加条款编号豁免（「第 8.8 条」"
                    "的 8.8 是标识符不是小数，否则 33 语同形假阳）。档位 warning："
                    "排版债不阻断打包。v1.75（B-14 实证）：zh 母版引政府系统裸 IP"
                    "「43.248.49.223」，判据把 `43.248` 读成千分位、报「应为 ','」；"
                    "IPv4 是地址结构不是数字格式，按等长 `X` 掩码后不再参与判定，"
                    "自检臂补「掩码后 0 命中 + 真千分位缺陷仍报红」双向断言。"
                    "v1.76（B-14 复检实证）：v1.75 的尾向断言 (?![\\d.]) 禁点，"
                    "西文句末「…43.248.49.223.」的 ASCII 句点把整个 IP 挤出"
                    "匹配，fa/en 等 28 语照报、zh 因句末是中文句号碰巧通过——"
                    "单语复查掩盖了缺陷。尾向改为只禁数字 (?!\\d)，句点归正"
                    "文标点；自检臂补「西文句末句点跟随 IP」正反断言。"
                    "v2.21（REG323 实证，2026-12-05）：NHC 2026 年第 7 号公告"
                    "的香料名「4-羟基-2,5-二甲基-3(2H)呋喃酮」里 2,5 是化学位次"
                    "记号，zh 母版被判「小数点应为 '.'」；33 个小数逗号语向照抄"
                    "母版后同样报。补位次记号掩码（1–2 位数 +(,1–2 位数){1,3} + "
                    "连字符 + 字母/CJK），真千分位 `12,500` 不带连字符不受影响。"
                    "v2.22（REG323 47 语实证，2026-12-05）：附表行锚点 `1.1　物质名`"
                    "–`3.4　…` 的编号点在 33 个小数逗号语向各报一条（22 行 × 29 处），"
                    "编号是层级分隔符不是数值。补行首编号掩码（行首 1–2 位数字+"
                    "(.1–2 位数字){1,3}+U+3000），原文编号不改、只是不参与判定。"
                    "v2.23（同批 47 语实证）：位次记号的尾向原只认拉丁/CJK，"
                    "阿文、谚文、天城体、泰文后面接的 `2,5-` 仍被报；尾向放宽为"
                    "任意 Unicode 字母（[^\\W\\d_]），真千分位/小数仍不带连字符不受影响。"
                    "v2.24（同批实证）：GB 2760 食品类别号（01.03.02、14.01、14.0）"
                    "在 vi/id/pl/sv 等小数逗号语向被当成小数点，每语 4–8 处。类号是"
                    "标识符，补掩码：首段恰 2 位数字的层级编号、且后面不跟单位/百分号；"
                    "含量值 85.0 g/100 g 后接单位，不受掩码影响、照旧判。"
                    "v2.26（F-04 48 语实证，2026-12-13）：`1 千卡≈4.184 千焦` 的三位"
                    "小数在「分隔符＝本语小数符」语向被读成千分位——en/zh/ja 等 21 语"
                    "报「千分位应为 ','」、33 个小数逗号语向报「千分位应为 ' '」，"
                    "48 语各 1 条、全是假阳。三位尾组的小数与千分位形状不可区分，"
                    "改按母版判读：母版同形三位小数（`#.###`）在场且同形千分位"
                    "（`#,###`）不在场时，本地化 `4,184` 即正确小数，等长掩码不参与"
                    "判定；母版是千分位（`1,234`）而译语照抄时仍报，自检臂双向断言。",
}


def run(view, emit):
    for art in view.articles:
        zh_body = art.body("zh") or ""
        mirror = separator_shapes(_mask(" ".join(
            [str((art.fm("zh") or {}).get("title") or ""),
             str((art.fm("zh") or {}).get("excerpt") or ""), zh_body])))
        exempt = frozenset(m.group(1) for m in _P57_CLAUSE_RE.finditer(zh_body))
        for lg in sorted(art.parsed):
            fm = art.fm(lg) or {}
            hits = []
            for name, text in (("title", fm.get("title", "")),
                               ("excerpt", fm.get("excerpt", ""))):
                for tok, why in separator_hits(lg, _mask(str(text), lg, mirror),
                                               mirror, exempt=exempt):
                    hits.append((name, tok, why))
            # REG320 回流（2026-12-04 第 1 批）：正文命中带块号——
            # 33 语各 1 条无块号时批量修复脚本按「正文块 N..M」遍历
            # 正好漏掉末块，四轮机检才收敛。逐块扫描与整篇扫描对
            # 千分位/IPv4 token 等价（token 不跨空行块边界）。
            body_blocks = [b for b in re.split(r"\n\s*\n", str(art.body(lg) or ""))
                           if b.strip()]
            for bi, blk in enumerate(body_blocks, 1):
                for tok, why in separator_hits(lg, _mask(blk, lg, mirror),
                                               mirror, exempt=exempt):
                    hits.append(("正文块%d" % bi, tok, why))
            if not hits:
                continue
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "数字格式与语种规范不一致: "
                 + "；".join("%s %r（%s）" % (f, t, w) for f, t, w in hits[:4])
                 + ("；等共 %d 处" % len(hits) if len(hits) > 4 else ""))


