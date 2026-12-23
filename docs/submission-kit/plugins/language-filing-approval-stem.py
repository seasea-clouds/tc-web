# -*- coding: utf-8 -*-
"""R54 v7：「报送备案」句不得译成批准 / 核准 / 追认词根（句级对齐）

REG390《增值税法》四处「报全国人民代表大会常务委员会备案」是程序性
备查登记，不是请求批准。人工终审实证错误：be 三处「на зацвярджэнне」
（呈请批准）、ru/uk 初稿「на утверждение」、bg「за утвърждаване」、
sr「на усвајање」、ka「დასამტკიცებლად」——把备查登记写成审批程序。
现有 R30 锚「受理」、R50 只查备案块混入注册/归档词根、R29 查注册/
备案两个制度词不塌缩；批准词根这一类在备案块内无人守。

口径（v5 句级对齐，REG355/REG371 回流 2026-12-08）：
  * 母版按句/分句切分（。！？；与换行；冒号不切，冒号后是同一解释句），
    只取含「备案」的母版分句；
  * 译文块按句切分（拉丁句末标点后需空白、CJK 标点零宽切），用
    「句数近似对齐 + 数字/拉丁专名等关键实体定位」找到对应译文句，
    只在该句内判批准/登记词形；同块其它句的批准词（如「经海关同意」
    对应句）不再跨句误伤；
  * 对应句无法可靠定位（句数差过大且无共享锚）时降级 info 交人工，
    不再直接 warning；
  * 对应句命中批准词族、且句内完全没有备查/登记词族 → warning；
  * 批准与备查词族在对应句内并存时放行（「备案并报批」类并列结构）；
  * 母版备案分句另有「批准/核准/追认/审批/同意」锚时，译文批准词形数
    不超过母版锚数即视为合法（v4 同块口径收紧到分句）；
  * 词形表内嵌证据语向词干，未入表语向跳过，留待语料补形。

v5 补形（REG355 hr/sl 第40块、REG371 en/hr/pt 第1块实证）：
  en file/register（register 覆盖 registered/registers；registration
    已由 registr 覆盖）；hr prijav（prijava/prijave/prijavu…）、
    evidentir（evidentiranje/evidentiranja；名词 evidencija 由既有
    evidencij 覆盖）、registar（upis u registar）；pt registo；
    sl prijav、evidenc（evidenca/evidenco…；evidencija 由 evidencij 覆盖）。
  注：glossary judge-forms 的 R29|filing|<lang> 是化妆品两制度专用表
  （NFD 子串匹配、经 _lexicon 注入），与本规则左边界词干 + 纯函数
  evaluate 的结构不同，故 R54 仍沿用插件内词表（v2–v4 同路径）。

v7（REG428 回流 2026-12-13）：he 第 8 块「…ולהגישם לרישום אצל המינהל…」
备案义由 רישום 在位，但希伯来语 ל/ב/ה/ו/מ/כ/ש 前缀与名词连写，旧左边界
把 לרישום 判成「无登记词」→ 假 warning（REG428 15 语终审实测）。现对希伯来
文字系统追加「前缀 + 词根」边界：前一字符属 לבהמוכש、词干首字为希伯来字母、
且再前一字符非字母时视为词首；_hit 与 _count 同口径，批准词族亦享
（האישור/לאישור 等），拉丁语向不受影响。
"""
import re

RULE = "R54"
RULES = [RULE]
PHASE = 40
CATEGORY = "language"
APPLIES_TO = ["regulation"]
NEEDS = ["parsed", "master"]
SEVERITY = "warning"

COVERAGE = {"langs": "all", "zones": ["body"]}

RATIONALE = {
    RULE: "REG390《增值税法》2026-12 人工终审：四处「报全国人大常委会"
          "备案」为程序性备查登记，非审批。实证批准误译：be на зацвярджэнне"
          "（3 处残留）、ru/uk на утверждение、bg за утвърждаване、"
          "sr на усвајање、ka დამტკიცებლად，把备查登记写成呈请批准。"
          "R30 锚定「受理」，R50 仅查备案块混入注册/归档词根，R29 查"
          "注册/备案制度词不塌缩；批准词根入备案块是机检盲区。通用化："
          "母版「备案」锚块对齐译文后，批准词族命中且块内无备查/登记词族"
          "即提示人工复核；两族同块并存放行并列结构。档位 warning："
          "部分法域备查与审批同词（如 register/approval 同形），交人工"
          "裁定。"
          "v2（REG388 回流 2026-12-08）：bn/he/sk/sr/uk 备案块内「食品生产"
          "经营许可」的批准词形被判红，但真正备案义由本语登记/申报词形"
          "（নিবন্ধন/רישום/oznámen/пријав/реєстр）承载，均为全库 400+ 文件"
          "高频词形；补入 _RECORD 后并列结构放行，无备查词的真误译照红。"
          "v3（REG374 回流 2026-12-08）：id 第 22/102 条备案译文实为 dicatat"
          "（已备查），却因「departemen administratif kesehatan」中的"
          "administratif 含子串 ratif 被判红——词干匹配无边界的通病。改为"
          "左边界匹配（前一字符不得为字母），CJK 与格鲁吉亚/阿拉伯词干不受影响。"
          "v4（REG392 回流 2026-12-08）：《仲裁法》第十四条/第八十二条母版同块"
          "并存「经国务院批准……备案」，be/bg/bn/hu/pl/ru 7 条被判红，逐字核对"
          "译文备案义均已在本语登记词形（на учёт/на ўлік/вписват отчетно/"
          "nyilvántartásba bejegyeztetni/zgłoszeniu/রেকর্ড জমা）在位，命中的"
          "批准词形全部来自母版同块合法「经国务院批准」。改为：母版同块含批准"
          "锚时，译文批准词形数 ≤ 母版锚数即放行；同时补 _RECORD 缺形。"
          "v5（REG355/REG371 回流 2026-12-08）：块级模糊匹配在「备案句与批准句"
          "同块不同句」时跨句误伤。REG355 hr/sl 第40块母版单句「…提供植物检疫"
          "证书样本，以便确认和备案」，hr 译「potvrde i evidentiranja」、sl 译"
          "「potrditev in prijavo」，备案义均在位，旧词表漏 evidentir/prijav 且"
          "块级只看到 potvrd/potrdit；REG371 en/hr/pt 第1块母版按分号分两小句，"
          "备案在第一小句（en must file…/hr prijava…registar/pt após o registo），"
          "批准词在第二小句（approval/odobrenje/autorização，对应「经海关同意」），"
          "旧块级判定跨句误报。改为母版分句→译文句级对齐，只在对应句判词形；"
          "无法定位时降级 info。补 en file/register、hr prijav/evidentir/registar、"
          "pt registo、sl prijav/evidenc（evidencija 由既有 evidencij 覆盖）；"
          "母版批准锚补「同意」（经海关同意）。"
          "v6（REG388 回流 2026-12-08）：ro 第39块「食品相关许可或者备案」"
          "译「autorizația sau înregistrarea」，备案义由 înregistrarea 承载；"
          "旧词表仅收 registr，左边界规则被前缀 în- 挡住而判红。补 înregistr"
          "词干后合法并列放行，只有批准词、无登记词的真误译仍报 warning。"
          "v7（REG428 回流 2026-12-13）：he 备案义由 לרישום 在前缀 ל 后承载，"
          "旧左边界只认「前一字符非字母」，把前缀连写误判为无登记词；现对"
          "希伯来文追加 לבהמוכש 前缀边界，拉丁词干不受影响，真误译照红。",
}

# 批准 / 核准 / 追认词族。
_APPROVAL = [
    "approv", "approval", "authoriz", "authoris", "ratif", "endorse",
    "genehmig", "zulass", "befürwort", "aprobad", "aproba", "autoriz",
    "goedkeur", "schval", "schvál", "odobrit", "potrdit", "jóváhagy",
    "aprobat", "zatwierdz", "autoryz", "ratyfik", "odobren", "potvrd",
    "утвержд", "затверд", "ратиф", "утвържд", "усваја", "зацвярдж",
    "одобрит", "дозвол", "დამტკიცებ", "تصویب", "تأیید", "تصويب", "تأييد",
    "अनुमोदन", "स्वीकृति", "অনুমোদন", "স্বীকৃতি", "אישור",
]

# 母版侧「批准」锚：同分句另有合法批准义时，译文批准词形不再是备案错译。
# v5 补「同意」：REG371「经海关同意可用纸质报关单」是合法许可/批准锚。
_ANCHOR_APPROVAL = ["批准", "核准", "追认", "审批", "同意"]

# 备查 / 登记词族：对应句内出现即说明备案义在位，放行。
_RECORD = [
    "record", "registr", "evidenci", "evidence", "evidență", "evidenca",
    "enregistr", "aufzeich", "registrac", "ჩანაწ", "ჩაწერ", "რეგისტრ",
    "сведени", "знање", "евиденц", "ثبت", "سجل", "பதிவு", "සටහන",
    "기록", "備案", "비안", "hồ sơ", "rekod", "rekaman", "अभिलेख",
    "নথিভুক্ত", "აღრიცხვ", "հաշվառ", "სარეგისტრ", "deposit", "knjižen",
    # REG388 回流：备案块内「许可/批准」词形来自同块的「食品生产经营许可」，
    # 真正备案义由下列本语登记/申报词形承载；全库语料各 400+ 文件高频实证。
    "নিবন্ধন",  # bn 登记/注册 4695/402
    "רישום",    # he 登记 4835/402
    "oznámen",  # sk 申报/备案 2339/404
    "пријав",   # sr 申报/备案 3687/404
    "реєстр",   # uk 注册/登记 6187/404
    # REG392 回流：仲裁法备案义的本语登记词形（人工逐字核对在位）
    "на учет",      # ru 备案/登记
    "на ўлік",      # be 备案/登记
    "на облік",     # uk
    "вписв",        # bg вписват отчетно（备查登记）
    "nyilvántartás",  # hu 备案/登记
    "bejegyz",      # hu 登记（bejegyeztetni）
    "zgłosze",      # pl 申报/备案
    "রেকর্ড",       # bn 备案/记录
    "evidencij",    # hr/sl 登记（evidencija）
    # REG355/REG371 v5 回流（2026-12-08，逐字核对）：
    "file",         # en file/filed/filing（REG371「must file with customs」）
    "register",     # en register/registered（registration 已由 registr 覆盖）
    "prijav",       # hr/sl prijava/prijave/prijavu/prijavo…（REG355 sl prijavo、REG371 hr prijave）
    "evidentir",    # hr evidentiranje/evidentiranja（REG355 hr「evidentiranja」）
    "evidenc",      # sl evidenca/evidenco…（REG355 词形族；evidencija 另由 evidencij 覆盖）
    "registar",     # hr/sr/bs registar（REG371 hr「upis u registar」）
    "registo",      # pt registo/registos（REG371 pt「após o registo」）
    # REG388 回流：ro înregistrarea（备案/登记）。registr 词干被 în- 前缀挡住，
    # 旧左边界规则漏检，补 înregistr 后放行；无登记词的真误译仍报 warning。
    "înregistr",    # ro înregistrare/înregistrarea/înregistrările
    # REG430 回流（2026-12-13）：es inscrib（inscribir/inscripción 备案）、
    # ro notific（notificarea/notificare 申报备案）、sq paraqit/paraqes
    # （paraqitjen/paraqesin 提交备案）三语备案正形——同句「授权机构」
    # autoriz/organismul autorizat 的批准词形此前被误判无登记词。
    # 语料探针：es inscrib 45 / ro notific 1670 / sq paraqit 908（全库 340+ 文件）。
    "inscrib",
    "notific",
    "paraqit",
    "paraqes",
]

# 中文母版分句：句末标点（。！？；）后零宽切，换行也切；冒号不切。
_CN_CLAUSE_RE = re.compile(r"(?<=[。！？；])|\n+")
# 译文分句：CJK 句末标点零宽切；拉丁句末标点后需空白（避免缩写/小数误切）；换行切。
_TGT_SENT_RE = re.compile(r"(?<=[。！？；])|(?<=[.!?;])\s+|\n+")
# 语言中性锚：阿拉伯数字（含小数/千分位）与长度≥4 的拉丁字母串（取前 5 字符做屈折前缀）。
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
_LAT_RE = re.compile(r"[A-Za-z][A-Za-z0-9\-]{3,}")
# 中文机构/对象/动作短语（仅用于无法跨语匹配时的人工复核提示，不参与拉丁译文打分）。
_CN_ORG_RE = re.compile(
    r"[一-鿿]{2,10}?(?:海关总署|海关|国务院|主管部门|出口国官方|出口国机构|"
    r"官方机构|主管机关|行政部门|委员会|人民政府|企业|公司|协会|法院|检察院|"
    r"中方|外方|进口国|出口国)")
_CN_OBJ_RE = re.compile(
    r"[一-鿿]{2,10}?(?:植物检疫证书|检疫证书|证书样本|样本|样品|货物|商品|"
    r"报关单|申报单|备案|登记|注册|名单|报告|证明|单据|文件)")


# 希伯来语附着前缀（v7）：ל/ב/ה/ו/מ/כ/ש 与名词连写，前缀即词首。
_HE_PREFIX = "לבהמוכש"


def _left_ok(low, pos, stem):
    """词干左边界：词首、标点后，或希伯来语附着前缀之后（v7）。

    希伯来语 ל/ב/ה/ו/מ/כ/ש 与名词连写（לרישום＝「向登记」、האישור＝「该批准」），
    前缀本身是词首字符；旧口径要求前一字符非字母，导致前缀形永远不算命中。
    仅当词干首字属希伯来文区间时才启用，拉丁/西里尔/阿拉伯词干不受影响。
    """
    if pos == 0:
        return True
    prev = low[pos - 1]
    if not prev.isalpha():
        return True
    if (prev in _HE_PREFIX and stem and "\u0590" <= stem[0] <= "\u05FF"
            and (pos == 1 or not low[pos - 2].isalpha())):
        return True
    return False


def _hit(stems, text):
    """词族命中，要求左边界（前一字不是字母）：v3 修 id「administratif」
    被「ratif」子串误命中的假红（REG374 实证）；v7 放行希伯来语前缀形。"""
    low = (text or "").casefold()
    for s in stems:
        cs = s.casefold()
        pos = low.find(cs)
        while pos != -1:
            if _left_ok(low, pos, cs):
                return s
            pos = low.find(cs, pos + 1)
    return None


def _count(stems, text):
    """词族在该文本中的命中次数（左边界、同一起点只计一次）。"""
    low = (text or "").casefold()
    n = 0
    i = 0
    while i < len(low):
        if i == 0 or not low[i - 1].isalpha():
            for s in stems:
                if low.startswith(s.casefold(), i):
                    n += 1
                    i += len(s)
                    break
            else:
                i += 1
        else:
            i += 1
    return n


def _split_cn(text):
    return [p.strip() for p in _CN_CLAUSE_RE.split(text or "") if p and p.strip()]


def _split_tgt(text):
    return [p.strip() for p in _TGT_SENT_RE.split(text or "") if p and p.strip()]


def _anchors(text):
    """跨语可比对的关键实体：数字（归一去千分位）+ 拉丁专名前缀。"""
    nums = set()
    for m in _NUM_RE.finditer(text or ""):
        nums.add(m.group(0).replace(",", ""))
    lats = set()
    for m in _LAT_RE.finditer(text or ""):
        lats.add(m.group(0).casefold()[:5])
    return nums, lats


def _cn_entities(clause):
    """母版备案分句里的机构名/对象短语（去重），供 info 人工复核展示。"""
    out = []
    for rx in (_CN_ORG_RE, _CN_OBJ_RE):
        for m in rx.finditer(clause or ""):
            v = m.group(0)
            if v not in out:
                out.append(v)
    return out


def _align_sentence(clause, k, m_n, t_sents):
    """把第 k 个母版分句对齐到译文块内的对应句。

    返回译文句字符串；无法可靠定位返回 None（调用方降级 info）。
    策略：
      1. 母版分句数 == 译文句数：同位对齐（法规平行文本句序稳定）；
      2. 否则按比例位置取候选，并用数字/拉丁专名锚打分：
         - 有强实体命中（数字或≥2 个拉丁前缀）且最佳句与比例位偏差≤1，
           或实体得分明显高于比例位句时，采用实体最佳句；
      3. 无实体锚且句数差≤1：采用比例位（近似句数对齐）；
      4. 其余（句数差大、无锚、单母版句对多译文句且无实体）：None。
    """
    if not t_sents:
        return None
    if m_n == len(t_sents):
        return t_sents[k] if 0 <= k < len(t_sents) else None

    if m_n <= 1:
        prop = 0
    else:
        prop = int(round(k * (len(t_sents) - 1) / float(m_n - 1)))
    prop = max(0, min(prop, len(t_sents) - 1))

    cn, cl = _anchors(clause)
    scores = []
    for s in t_sents:
        tn, tl = _anchors(s)
        score = 3 * len(cn & tn) + len(cl & tl)
        scores.append(score)
    best = max(range(len(t_sents)), key=lambda j: scores[j])
    best_score = scores[best]

    if best_score >= 3:  # 至少一个共享数字（权重3）
        return t_sents[best]
    if best_score >= 2 and abs(best - prop) <= 1:
        return t_sents[best]
    if best_score >= 2 and scores[prop] == 0 and best != prop:
        # 比例位完全无实体、另一句有≥2 锚：实体定位优先
        return t_sents[best]

    # 无强实体：句数近似（差≤1）才敢用比例位
    if abs(m_n - len(t_sents)) <= 1:
        return t_sents[prop]
    return None


def evaluate(mblocks, tblocks):
    """纯函数：返回 [(块号, 明细, 档位)]；供自检臂直测。

    档位：warning=对应句内批准词且无登记词（真误译）；
          info=备案分句无法句级定位，降级人工复核。
    """
    findings = []
    if len(tblocks) != len(mblocks):
        return findings
    for i, mb in enumerate(mblocks):
        if "备案" not in mb:
            continue
        tb = tblocks[i] or ""
        clauses = _split_cn(mb)
        t_sents = _split_tgt(tb)
        for k, clause in enumerate(clauses):
            if "备案" not in clause:
                continue
            target = _align_sentence(clause, k, len(clauses), t_sents)
            if target is None:
                # 定位失败：仅当整块疑似「批准顶替备案」时降级 info，
                # 避免在本来就没有批准词的块上制造噪声。
                if _hit(_APPROVAL, tb) and not _hit(_RECORD, tb):
                    ents = _cn_entities(clause)
                    ent_hint = ("；锚实体：%s" % "、".join(ents[:6])) if ents else ""
                    findings.append((
                        i,
                        "第%d块含备案分句但无法在译文块内可靠句级定位"
                        "（母版%d分句/译文%d句、无共享数字或专名锚%s），"
                        "降级人工复核，不按批准词形判缺登记：%s"
                        % (i + 1, len(clauses), len(t_sents), ent_hint,
                           tb.strip()[:90]),
                        "info"))
                continue

            approval = _hit(_APPROVAL, target)
            if not approval:
                continue
            if _hit(_RECORD, target):
                continue
            anchors = _count(_ANCHOR_APPROVAL, clause)
            if anchors and _count(_APPROVAL, target) <= anchors:
                continue
            findings.append((
                i,
                "第%d块备案句译文只见批准/核准词形「%s」、无备查/登记词形；"
                "备案是备查登记，不得译成呈请批准（句级对齐）：%s"
                % (i + 1, approval, target.strip()[:110]),
                "warning"))
    return findings


def run(view, emit):
    for art in view.articles:
        if not art.is_reg:
            continue
        ml = art.master_lang
        if not ml:
            continue
        mblocks = art.blocks(ml)
        for lg in sorted(art.parsed):
            if lg == ml:
                continue
            for idx, detail, sev in evaluate(mblocks, art.blocks(lg)):
                emit(RULE, sev, "%s/%s" % (lg, art.slug), detail)
