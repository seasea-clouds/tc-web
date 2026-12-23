# -*- coding: utf-8 -*-
"""P10：正文不得出现相邻重复单词（the the / и и / los los）

站方回执口径是「相邻重复词一律改写，即使语法成立」。部分语言的重叠副词
（tr ayrı ayrı、ur باری باری）是固定搭配，逐词组放行；德语逗号引出的关系
从句同形（…, das das …）只放行逗号紧跟的形状。

白名单分层：词形载荷进策略库 lexicons（L1，另一路维护）；本插件文件内
`_PLUGIN_REPEAT_OK` 是判据层临时放行层——只收「结构同形、语法必需」的成对
词形，条目须带实证；不进 core、不进 `_lexicon` 访问层（A9 守卫）。
"""
import re

from core.consts import REDUPLICATION_REWRITE_HINT, _MD_PH
from core.textutil import _line_of
from plugins._health import repeat_pair_hits
from plugins._fmt import fmt_hits

RULE = "P10"
RULES = [RULE]
PHASE = 40
CATEGORY = "text"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["body"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['body']}

RATIONALE = {
    RULE: "v1.14 站方回执口径「相邻重复词一律改写」；v1.58 升 error 前先两头修平："
                    "一边消掉结合字母切词的假阳性（词内被 \\b 切开），一边补上元音符"
                    "结尾词的盲区（进不了 \\w{2,}），否则升档要么判红正确稿件、要么根本"
                    "抓不全。存量按新口径改了 F2 7 处、F3 24 处、F4 26 处，六包＋sample "
                    "归零后才升档。报错附本域实证改写词形（REDUPLICATION_REWRITE_HINT），"
                    "做到「报错即给改法」。"
                    "REG89 阶段 5-a 回流：审计曾报 sw「动词词尾 + 介词」类形状（kutamkwa "
                    "kwa njia ya …）被判重复词。全库探针 6868 份 mdx 实测：sw 语向 P10 命中"
                    "为 0（bn/si/tr/ur 的命中都是既有重叠副词族，已在 consts 白名单口径内），"
                    "该假阳性形状在当前成稿语料不可复现。为防同形回潮，插件内置白名单过滤层"
                    "（`_PLUGIN_REPEAT_OK`，lang→成对词形集合）：命中后先过 consts 既有"
                    "白名单，再过本层；机制落在判据插件内，不进 core/consts 与词表访问层。"
                    "REG317 回流：vi《地理标志产品保护办法》第 7 条 `lịch sử sử dụng`"
                    "（使用历史）被相邻同形切词误报 `sử sử`；`sử` 分别为“历史”尾字与"
                    "“使用”首字，语义不同，按实证只放行该成对词形，真重复仍报红。"
                    "REG319 回流：sw 指示代词重叠强调式（ule ule / yule yule / ile ile）"
                    "在《专利法》译本 11 处被判红——斯瓦希里语「同一个」的唯一说法，"
                    "整对放行四个词形。"
                    "A-09 阶段 5 回流（2026-12-03）：bn「শব্দে শব্দে」（逐字/逐词地）、"
                    "el「βήμα βήμα」（一步一步地）、tr「harf harf」（逐字）与"
                    "「adım adım」（一步一步）是目标语词典化/能产重叠惯用，非复制"
                    "粘贴；只放行这些成对词形，真重复仍报红。"
                    "REG370 回流（2026-12-03）：vi 法规译文「hành vi vi phạm」"
                    "（违法行为）被判相邻重复词——前 `vi` 属 `hành vi`（行为）、"
                    "后 `vi` 属 `vi phạm`（违反），跨词同形但语义不同，《对外投资"
                    "管理办法》5 处全为该形状；只放行 `vi vi` 成对词形，真重复"
                    "（`không không`）仍报红。"
                    "REG370 回流第二批（2026-12-03）：hu「az az intézkedés」"
                    "（该措施）前 `az` 为指示代词、后 `az` 为元音开头定冠词，"
                    "该结构同形且语法必需；只放行 `az az` 成对词形，真重复"
                    "（`ház ház`）仍报红。"
                    "REG370 回流第四批（2026-12-04）：he「משקיע משקיע」"
                    "（投资者进行投资）前 `משקיע` 是主语名词「投资者」、"
                    "后 `משקיע` 是动词「投资」第三人称单数，希伯来语主语+谓语"
                    "同形且语法必需，与 vi/hu/ca 同类；只放行该成对词形，"
                    "真重复（如 `סעיף סעיף`）仍报红。"
                    "REG370 回流第三批（2026-12-04）：ca「presentar-la la part」"
                    "前 `la` 为附着代词、后 `la` 为定冠词，语法必需；只放行 "
                    "`la la` 成对词形，真重复（`casa casa`）仍报红。"
                    "F-04 阶段 5 回流（2026-12-13）：蜂蜜标签篇 tr「satır satır」"
                    "（逐行）与 sw「siku hiyo hiyo」（同一天）被判红——前者与"
                    "harf harf/adım adım 同为能产重叠副词，后者是 huyo huyo/"
                    "hayo hayo 同一指示代词重叠强调范式；各只放行该成对词形，"
                    "真重复（hane hane / na na）仍报红。",
}

# 判据层临时放行：{语向: {成对词形（空格分隔）}}；入表条目必须附语料实证，
# 与 consts.REDUPLICATION_OK 同一口径——只收词典化/语法必需形状，不做整类豁免。
# REG317 vi 实证：`lịch sử sử dụng`（使用历史）中 `sử` 是“历史”尾字 +
# “使用”首字，语义不同，不是复制粘贴半句；只放行这一成对词形。
_PLUGIN_REPEAT_OK = {"vi": {"sử sử",
                            # A-10 阶段 3 实证（2026-12-02）：vi「nói chung chung」
                            # （笼统地说）中 `chung chung` 是越南语重叠词（từ láy，
                            # =「一般/笼统」，同 song song 已在 consts 白名单口径，
                            # 属词典化重叠副词；只放行该成对词形，真重复仍报红。
                            "chung chung",
                            # REG354 回流（2026-12-03）：vi「cơ quan quản lý vô tuyến
                            # điện quốc gia gia hạn」中前 `gia` 是复合词 `quốc gia`
                            # （国家）尾字、后 `gia` 是 `gia hạn`（延期）首字，跨词
                            # 同形、语义不同，与 sử sử 同类；只放行该成对词形，
                            # 真重复（如 `nhà nhà`）仍报红。
                            "gia gia",
                            # REG370 回流（2026-12-03）：vi「hành vi vi phạm」
                            # （违法行为）里前 `vi` 是复合词 `hành vi`（行为）的
                            # 尾字、后 `vi` 是 `vi phạm`（违反）的首字，属跨词
                            # 同形、语义不同，与 sử sử / gia gia 同类；《对外投资
                            # 管理办法》一篇 5 处全部是这一形状，无一处真重复。
                            # 只放行该成对词形，真重复（如 `không không`）仍报红。
                            "vi vi",
                            # D-10 回流（2026-12-10）：vi「năm năm」= 五(năm)+年(năm)
                            # 跨词同形，非重复；全库 5 文件 15 处。
                            "năm năm"},
                     # REG319 sw 实证：《专利法》58 块斯瓦希里语译文里，
                     # `ubunifu ule ule`（同一创造）、`mwombaji yule yule`
                     # （同一申请人）、`matumizi hayo hayo`、`ile ile` 是斯瓦希里语
                     # 指示代词的重叠强调式（=「同一个」），属语法必需，不是复制粘贴；
                     # 四个成对词形全部只放行该形状，真重复（如 `na na`）仍报红。
                     "sw": {"ule ule", "yule yule", "ile ile",
                            "huyo huyo", "hayo hayo", "lile lile", "yale yale",
                            # F-04 阶段 5 回流（2026-12-13）：`siku hiyo hiyo`
                            # （同一天）是同一指示代词重叠强调范式（hiyo = 那个），
                            # 与 huyo huyo / hayo hayo 同族；只放行该成对词形，
                            # 真重复（如 `na na`）仍报红。
                            "hiyo hiyo"},
                     # A-10 阶段 3 实证（2026-12-02）：fr「Asie du Sud-Est est」中
                     # `Est`（方位「东」，地名组成部分）与 `est`（系动词 être）跨词
                     # 同形——法语中「(以 Est 结尾的)名词 + est(系动词)」是语法必需
                     # 结构，改写会破坏地名正字法；只放行该成对词形，真重复仍报红。
                     "fr": {"est est",
                            # REG377 回流（2026-12-05）：「en en indiquant」
                            # 前 en 为介词、后 en 为法语副代词，语法必需；
                            # 只放行该对，真重复（fait fait）仍报红。
                            "en en"},
                     # A-10 阶段 3 实证（2026-12-02）：de「gehen Sie sie gemeinsam
                     # durch」中 `Sie`（尊称您）与 `sie`（代词她/它/他们）跨词同形，
                     # 德语尊称句是语法必需结构；同 de das das / fr nous nous 口径
                     # 整对放行，真重复（如 `sie sie` 两个代词）仍报红。
                     # REG354 回流（2026-12-03）：de「无线电发射设备管理规定」第 11 条
                     # `die Funksendeanlage, für die die Typzulassung beantragt wird`
                     # 与 `Antragsteller, die die Bedingungen erfüllen` 中 `die` 分别为
                     # 关系代词（指代阴性先行词）与定冠词/关系代词，跨词同形、语法必需，
                     # 与 sie sie 同类；只放行该成对词形，真重复（如 `und und`）仍报红。
                     "de": {"sie sie", "die die",
                            # REG377 回流（2026-12-05）：「bei der der Antragsteller」
                            # 前 der 为介词 bei 的第三格冠词、后 der 为关系代词，
                            # 跨词同形语法必需；真重复（Haus Haus）仍报红。
                            "der der"},
                     # REG377 回流（2026-12-05）：「innovation in in vitro」
                     # 前 in 为介词、后 in 属固定术语 in vitro；只放行该对。
                     "en": {"in in"},
                     # REG377 回流（2026-12-05）：「bewijs dat dat land」
                     # 「stelt het het inspectiecentrum」前 dat/het 为连词/
                     # 主语代词、后 dat/het 为指示代词/定冠词；只放行这两对。
                     "nl": {"dat dat", "het het",
                            # D-14 回流（2026-12-10）：「een een-op-een-overeenkomst」
                            # 前 een 为不定冠词、后 een 为复合词 een-op-een（一对一）
                            # 的首元素，跨词同形语法必需；真重复（huis huis）仍报红。
                            "een een"},
                     # D-14 回流（2026-12-10）：da/no/sv「en en-til-en-…」/
                     # 「en en-till-en-…」前 en 为不定冠词、后 en 为复合词
                     # en-til-en / en-till-en（一对一）的首元素，跨词同形语法必需，
                     # 与 nl een een 同族；只放行该成对词形，真重复仍报红。
                     "da": {"en en"},
                     "sv": {"en en"},
                     # D-10 回流（2026-12-10）：no「det det kunne gjøre」＝关系代词
                     # det + 主语 det，语法必需跨词同形；全库 3 文件 4 处。
                     "no": {"det det",
                            # D-14 回流（2026-12-10）：no「en en-til-en-samsvar」
                            # 前 en 为不定冠词、后 en 为复合词 en-til-en（一对一）
                            # 的首元素，语法必需跨词同形；真重复仍报红。
                            "en en"},
                     # A-07 阶段 5 回流（2026-12-02）：bn「ধাপে ধাপে」（逐步地）、
                     # ur「الگ الگ」（分别地）和「اپنی اپنی」（各自的）是孟加拉语/
                     # 乌尔都语标准重叠（reduplication）惯用，语法必需，改写丢
                     # 「逐步/分别/各自」语义；只放行该成对词形，真重复仍报红
                     # （bn「খাবার খাবার」、ur「ایک ایک」）。
                     # B-04 阶段 5 回流（2026-12-03）：bn 重叠式是能产的语法手段，
                     # B-02「এক এক করে」「অর্ধেক অর্ধেক」「কিছু কিছু」与 B-04
                     # 「দেখে দেখে」「ধরে ধরে」两轮共 5 次判红，回读 zh 母版均为本语
                     # 惯用（逐个／各半／有些／边看边／挨个），非直译叠词；只放行这
                     # 五个成对词形，真重复（খাবার খাবার）仍报红。
                     "bn": {"ধাপে ধাপে", "এক এক করে", "অর্ধেক অর্ধেক",
                            "কিছু কিছু", "দেখে দেখে", "ধরে ধরে",
                            # A-10 阶段 3 回流（2026-12-03）：bn「দিনে দিনে」
                            # （逐日）与「ঘন ঘন」（频繁）是词典化重叠副词/能产
                            # 重叠式，非复制粘贴；只放行该成对词形，真重复
                            # （খাবার খাবার）仍报红。
                            "দিনে দিনে", "ঘন ঘন",
                            # B-05 回流：「এক এক」（一个一个）同族放行
                            "এক এক",
                            # A-09 阶段 5 回流（2026-12-03）：bn「শব্দে শব্দে」
                            # （逐字/逐词地）是孟加拉语标准重叠惯用，非复制粘贴；
                            # 只放行该成对词形，真重复（খাবার খাবার）仍报红。
                            "শব্দে শব্দে"},
                     # B-04 阶段 5 回流（2026-12-03）：tr「sık sık」（常常）是词典化
                     # 重叠副词，非复制粘贴；只放行该成对词形，真重复仍报红。
                     # 注：sw「hilo hilo」虽属指示代词重叠范式，但既有自检臂把它
                     # 作为负向控制（仍判红），故不扩表，出稿侧改写为单形即可。
                     # B-05 阶段 5 回流（2026-12-03）：hi「अलग अलग」（各自的）
                     # 是印地语分配式重叠，一次判红 4 处；si「එක් එක්」（每个）
                     # 是限定词重叠，P10 提示文本自身已注明「限定词用法合法」，
                     # 但豁免未落在判据里。两者均为本语语法必需形状，只放行
                     # 这些成对词形，真重复仍报红。
                     "hi": {"अलग अलग"},
                     # D-10 回流（2026-12-10）：si「එක එක」＝一+一眼（එක බැල්මකින්
                     # 「一眼看明白」跨词同形，与「එක් එක්」同族；全库 5 文件 11 处。
                     "si": {"එක් එක්", "එක එක"},
                     # A-09 阶段 5 回流（2026-12-03）：tr「harf harf」（逐字）与
                     # 「adım adım」（一步一步）是土耳其语重叠惯用，非复制粘贴；
                     # 只放行这些成对词形，真重复（如 `hane hane`）仍报红。
                     # F-04 阶段 5 回流（2026-12-13）：tr「satır satır」
                     # （逐行地）与 harf harf / adım adım 同族，是土耳其语
                     # 能产重叠副词，蜂蜜标签篇一次判红；只放行该成对词形，
                     # 真重复（如 `hane hane`）仍报红。
                     "tr": {"sık sık", "harf harf", "adım adım",
                            "satır satır"},
                     "ur": {"الگ الگ", "اپنی اپنی"},
                     # A-09 阶段 5 回流（2026-12-03）：el「βήμα βήμα」（一步一步地）
                     # 是希腊语重叠惯用，非复制粘贴；只放行该成对词形，真重复
                     # （如 `σπίτι σπίτι`）仍报红。
                     "el": {"βήμα βήμα"},
                     # REG370 回流（2026-12-03）：hu「az az intézkedés」
                     # （该措施）里前 `az` 是指示代词、后 `az` 是元音开头的
                     # 定冠词；匈牙利语「指示代词 + 定冠词」同形且语法必需，
                     # 与 de「das das」/ fr「est est」同类。只放行该成对词形，
                     # 真重复（如 `ház ház`）仍报红。
                     "hu": {"az az"},
                     # REG370 回流（2026-12-04）：ca「ha de presentar-la la part
                     # que…」（须由出资最多的一方提交）里前 `la` 是附着在动词
                     # 后的代词（presentar-la），后 `la` 是定冠词（la part），
                     # 加泰罗尼亚语该结构同形且语法必需；只放行该成对词形，
                     # 真重复（如 `casa casa`）仍报红。
                     "ca": {"la la"},
                     # REG370 回流第四批（2026-12-04）：he「אם משקיע משקיע"
                     # בהשקעה」（若投资者投资于该境外投资）里前 `משקיע` 是
                     # 主语名词「投资者」、后 `משקיע` 是动词「投资」第三人称
                     # 单数现在时，语法必需；只放行该成对词形，真重复
                     # （如 `סעיף סעיף`）仍报红。
                     "he": {"משקיע משקיע"}}


def _whitelisted(lang, shape, J=None):
    if shape.casefold() in _PLUGIN_REPEAT_OK.get(lang, ()):
        return True
    # FEEDBACK 2026-12 回流：数据层白名单 judge-forms P10|dup-allow|<lang>。
    # 4c 去全局：run() 以 bind_judge 绑定后传入；自检臂直调 _whitelisted
    # 不传 J，只按 _PLUGIN_REPEAT_OK 判（与旧「未绑定 judge() 返回 {}」
    # 语义逐字等价）。
    if J is None:
        return False
    return shape.casefold() in J.judge("dup-allow").get(lang, ())


def run(view, emit):
    from plugins import _lexicon as _lx_local
    J = _lx_local.bind_judge(view, "P10")
    for art in view.articles:
        for lg in sorted(art.parsed):
            body = art.body(lg) or ""
            bare = re.sub(r"!\[[^\]]*\]\([^)]*\)", _MD_PH, body)
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)", _MD_PH, bare)
            hits = []
            for a, b, shape in repeat_pair_hits(bare, lg):
                if _whitelisted(lg, shape, J):
                    continue
                hits.append((_line_of(bare, a), "%r" % shape))
            if not hits:
                continue
            msg = "出现重复单词: " + fmt_hits(hits)
            hint = REDUPLICATION_REWRITE_HINT.get(lg)
            if hint:
                # B-07 ar 回流（2026-12-04 第 1 批）：照抄建议词曾引入
                # 「包装厂负责逐个地」语义错位；建议词只是去重示例。
                msg += ("（本域「逐一/分步」重叠习语实证改写: %s；"
                        "改写词按高频习语统计，未必适配本句——落笔前请"
                        "核对上下文动宾搭配，勿直接照抄）" % hint)
            emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug), msg)


