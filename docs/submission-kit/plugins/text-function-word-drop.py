# -*- coding: utf-8 -*-
"""P167：译语正文出现相邻同词重复（功能词被吞族）

跨篇人工终审实证（REG419/REG427 及其同事台账）：机器翻译或子代理压行时最常见的
「吞词」形态是同一功能词在句中连写两次——原文的「的/of/to」在译语里被保留一次、
又一次抄成两次，读起来像 `die die`、`rule rule`；另一族是撇号连写（`l’ l’`、
`d' '`），即缩合形被切断后残留的撇号。此类缺陷 P36（数字/编号近形）、P107
（近形异写）、P149（分号）都不覆盖：词形完全正确、数字全部对齐，只是多了一个词。

口径（低误伤优先）：
  * 射程：scripted 语向（有空格分词的文字）的 body；zh/ja/ko 与其它无词界文字不判，
    避免把中文叠词（常常/一一）当成吞词；
  * 族 A：两个及以上字母的同一词，中间只隔空白（含 U+00A0），且同形（大小写不敏）；
  * 族 B：两个撇号（U+2019/U+0027）之间只有空白；
  * 白名单：英语的合法重复 `had had` / `that that` 与 `sh sh` 不判；其余语向不设白名单
    （同词紧邻在 46 语里均非正字法常态）；
  * 报 warning：不阻断，只提示人工回读母版对应句是否漏词；
  * 每语最多报 1 条汇总（列前 3 处上下文），避免全库噪音。
"""
import re
import unicodedata

RULE = "P167"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "2026-12-13 REG419/REG427 跨篇人工终审回流：吞词族缺陷此前无判据——"
          "P36 只管数字与编号近形、P107 只管近形异写、P149 只管分号标点，词形正确"
          "但功能词在句中连写两次（原文一次、译文两遍）时全绿。本条按有词界的"
          "scripted 语向检测「相邻同词同形重复」与「撇号连写」两族，报 warning："
          "同词紧邻在拉丁/西里尔/阿拉伯等 46 语里都不是正字法常态，只可能是漏词、"
          "复制粘贴或压行残迹；中文叠词等合法形态因射程排除而不受影响。"
          "低误伤控制：英语白名单 had had / that that / sh sh；每语只报一条汇总；"
          "original 标记块（原文引文）不计。"
          "REG433 回流（2026-12-13）：sw `yale yale`（同样的条件/信息）为合法强调"
          "重复（全库 4/4 合法）、si `සහ සහ` 为连词+සහ 起首词被组合字符切断的"
          "假阳性（全库 153/153 合法），按语白名单豁免；豁免前均以全库语料反证"
          "为准，非单篇裁定。"
          "REG434 回流（2026-12-14）：pt `se se`（连词 se+反身 se，全库 124 处/55 篇）、"
          "sw `hiyo hiyo`（同一，85/53）、`huo huo`（wakati huo huo 同时，169/107）、"
          "tr `ayrı ayrı`（分别，165/90）、bn `পর পর`（之后+以 পর 起首词如 পরিবেশ，36/23）"
          "均为全库语料反证一致合法的跨词同形，按语精确短语豁免；真吞词仍报。"
          "REG425/F-11 回流（2026-12-14，组合标记假词界）：`\\w` 只认字母/数字/"
          "下划线，天城文 virama、阿拉伯文 tanwin、僧伽罗/泰米尔元音符均为组合"
          "标记（Mn/Mc/Me），被当作非词字符，于是「前词的后缀 + 后词的前缀」被"
          "拼成同词：hi `पर परिवर्तन`（on+change）、`कर करीब`（约）、bn `পর পরের`"
          "（之后+下一个）、si `සහ සහාය`（and+支持）、ta `தாவர வரிசை`、ar "
          "`قد قدّم`（already+submitted）、ar 同源宾语 `يُنْضِجُ نَضْجًا` 全被判"
          "吞词。修法：命中点两侧紧邻字符若为组合标记即弃（该标记说明 token 只是"
          "更长词的一部分），与语向无关、不设白名单。全库 23,945 份稿实测："
          "2,445→2,079（剔 366，hi 184/bn 74/si 37/ta 29/ne 19/ar 18/th 4/fa 1），"
          "抽检剔除样本全部为本语跨词合法组合，无一处真重复误删。",
}

_WORD = re.compile(r"(?<![^\W\d_])([^\W\d_]{2,})([ \t\u00a0]+)\1(?![^\W\d_])", re.IGNORECASE)
_APOS = re.compile(r"[’']\s*[’']")
_SKIP = ("zh", "ja", "ko", "th", "lo", "km", "my", "bo", "dz")
_MARK_CATS = ("Mn", "Mc", "Me")


def _mark(ch):
    """组合标记（virama/tanwin/元音符）——其存在说明 token 是更长词的一部分。"""
    return bool(ch) and unicodedata.category(ch) in _MARK_CATS


def _word_hit(text, m):
    """组合标记邻接剔除：`\\w` 不认 Mn/Mc/Me，词界会被它们假切断。"""
    return not (_mark(text[m.start() - 1] if m.start() else "")
                or _mark(text[m.end()] if m.end() < len(text) else ""))
_OK = {
    "en": ("had had", "that that", "sh sh"),
    # REG433 回流：sw 的 `yale yale`（masharti/maelezo yale yale，同样的条件/信息）
    # 是合法强调重复，全库 476 份 sw 法规中 4 处命中均为合法；si 的 `සහ සහ`
    # 是连词 සහ(and) 紧邻以 සහ 起首的词（සහතික 证书 / සහායක 辅助 / සහභාගී 参与），
    # 因僧伽罗语组合字符破坏 \w 分词而被判重复，全库 474 份中 153 处命中均为假阳性。
    # REG436 回流：跨词边界合法同形，全库语料反证均为语法必需组合：
    # de 关系代词+冠词（die die 404 / der der 5）、sq 属格+të drejtave（331）、
    # sw ile ile「同样」（28）、vi bên bán bán「卖方出售」(2) / hành vi vi phạm
    # 「违法行为」(114)、hi बनाकर कर-योग्य 等词界切断（19）。
    "de": ("die die", "der der"),
    "sq": ("të të",),
    # REG440 回流（2026-12-21）：hu `az az` 是本语强调/定义句式（az az elv
    # 「正是那个原则」、az az idő「正是那个时间」、Az az élelmiszer, amely…
    # 「该食品是…」的定义句），全库 54 处逐条回读全部合法、无一处吞词，
    # 与 REG425 同源。按词形精确豁免；真重复（mindig mindig 类）仍报。
    "hu": ("az az",),
    # F-11 回流（2026-12-14）：vi `chạy song song`（并行运行）是同形名词
    # song 与动词短语的词典化搭配，全篇 3 处（第2/6/16 块）均为合法表达。

    # F-06 回流（2026-12-17）：hi अलग अलग「分别/分开」是本语 distributive
    # reduplication 的词典化词条，全库 39 处 / 17 篇均为合法（如「दोनों बातें
    # अलग अलग जाँचनी होती हैं」两件事要分开核）；vi chung chung「笼统/含糊」
    # 同为词典化重叠，全库 10 处 / 7 篇均为合法（「phấn hoa chung chung」笼统的
    # 花粉制品）。两形均非吞词，按词形精确豁免；真重复仍报。
    # I-09 回流（2026-12-17）：el δίπλα δίπλα「并排/并列」与 sw kando kando
    # 「分别/并列」都是本语词典化的成对副词，全库 el 15 处 / 12 篇、sw 9 处 /
    # 7 篇均为合法（「三项并排显示」「三条并列」），与吞词不同；同一短语已由
    # P10 数据层放行，本条判据此前未同步，故补进判据层白名单。
    "el": ("δίπλα δίπλα",),
    "sw": ("yale yale", "ile ile", "hiyo hiyo", "huo huo", "kando kando"),
    "hi": ("कर कर", "अलग अलग"),
    # J-13 回流（2026-12-20）：vi `năm năm`（五年：năm=年 与 năm=五 同形相邻）是本语
    # 唯一的「五年」写法，改写只能用阿拉伯数字或丢语义；母版「五年」必须落地，
    # 故按词形精确放行，真重复（hàng hàng）仍报。
    "vi": ("bán bán", "vi vi", "song song", "chung chung", "năm năm"),
    "si": ("සහ සහ",),
    # REG434 回流（2026-12-14）：全库语料反证均为合法跨词同形，按语精确短语豁免：
    # pt se se＝连词 se + 反身动词 se（Verifica-se se / Se se entrega，124/55）；
    # sw hiyo hiyo＝「同一」（bidhaa hiyo hiyo，85/53）、huo huo＝wakati huo huo「同时」（169/107）；
    # tr ayrı ayrı＝「分别」（ayrı ayrı yazıyor，165/90）；
    # bn পর পর＝「之后」পর 紧邻以 পর 起首词（পরিবেশ 环境/পরের 下一个，36/23），组合字符假词界。
    # J-13 回流（2026-12-20）：bn ঘন ঘন＝「频繁」（ঘন ঘন দুর্ঘটনা 频繁事故）是本语
    # distributive 重叠副词，词典化词条；删重叠只能改写成 বারবার，属同义替换而非纠错，
    # 故按词形放行，真吞词（বই বই）仍报。
    # D-02 回流（2026-12-15）：tr tek tek＝土耳其语配对重复（distributive
    # reduplication）的词典化词条「逐一」，全库 186 处命中均为合法表达。
    "pt": ("se se",),

    "tr": ("ayrı ayrı", "tek tek"),
    "bn": ("পর পর", "ঘন ঘন"),
    # D-08 回流（2026-12-14）：ur 重叠式是本语标准构词（distributive/reduplicative），
    # 全库 191 处命中仅 8 种词形且全部合法：الگ الگ「分别」114、ساتھ ساتھ「连同」
    # 65、اپنی/اپنا/اپنے اپنے「各自的」7、باری باری「轮流」3、دو دو「各两个」1、
    # پہلے پہلے「首先」1；无一处真吞词，故按词形精确豁免。
    "ur": ("الگ الگ", "ساتھ ساتھ", "اپنی اپنی", "اپنا اپنا", "اپنے اپنے",
           "باری باری", "دو دو", "پہلے پہلے"),
}


def _mask(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", lambda m: " " * len(m.group(0)), text)
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), text)
    return text


def _ctx(blk, m):
    a, b = max(0, m.start() - 20), min(len(blk), m.end() + 20)
    return blk[a:b].replace("\n", " ").strip()


def run(view, emit):
    for art in view.articles:
        for lg in getattr(art, "langs", ()):
            if lg in _SKIP:
                continue
            hits = []
            for bi, blk in enumerate(art.blocks(lg), 1):
                if "<!-- original -->" in blk:
                    continue
                mb = _mask(blk)
                for m in _WORD.finditer(mb):
                    if not _word_hit(mb, m):
                        continue
                    key = " ".join(m.group(0).lower().split())
                    if key in _OK.get(lg, ()):
                        continue
                    hits.append((bi, "同词重复『%s』" % m.group(1), _ctx(blk, m)))
                for m in _APOS.finditer(mb):
                    hits.append((bi, "撇号连写", _ctx(blk, m)))
            if not hits:
                continue
            parts = ["第%d块 %s：…%s…" % (b, k, x) for b, k, x in hits[:3]]
            more = "；等共 %d 处" % len(hits) if len(hits) > 3 else ""
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                 "%s 正文疑似吞词 %d 处（相邻同词重复/撇号连写，母版对应句通常只有一处）"
                 "—— %s%s" % (lg, len(hits), "；".join(parts), more))
