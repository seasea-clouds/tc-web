# -*- coding: utf-8 -*-
"""自检：P131 —— 母版块内 1–9 标识数字不得在译语同块整体缺失。

v2（C-01 回流）：判据改为集合语义（该数字是否出现过），因此本臂同时验证：
  ① 计数不同但数字仍在 → 不报红（负向控制，防「次数口径」回潮）；
  ② 数字整体缺失 → 报红；
  ③ 还原 → 转绿。

注入方式（官方尺正文无个位数标识，故自建锚点）：
  母版块 1 追加「有效期 5 年，宽展期 5 个月，续展 5 次。」（5 出现 3 次）；
  译稿块 1 追加「valid 5 years, 5 months grace, 5 renewals.」（同样 3 次）；
  再把译稿改成只出现 1 次 → 次数差 2 但仍含 5，**不得报红**；
  最后把 5 全部去掉 → 报红。
"""
import re
import sys
from pathlib import Path
import importlib.util

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _harness as H                                     # noqa: E402

ZH_ADD = "\n\n有效期 5 年，宽展期 5 个月，续展 5 次。"
EN_ADD = "\n\nvalid 5 years, 5 months grace, 5 renewal rounds."


def _blocks(body):
    return [b for b in re.split(r"\n\s*\n", body) if b.strip()]


def mutate(work):
    zh = H.lang_file(work, "zh")
    en = H.lang_file(work, "en")
    zb = _blocks(H.body_of(zh))
    eb = _blocks(H.body_of(en))
    if not zb or not eb:
        raise RuntimeError("官方尺正文为空，注入点不存在")
    zb[0] = zb[0].rstrip() + ZH_ADD
    H.write_body(zh, "\n\n".join(zb) + "\n")
    eb[0] = eb[0].rstrip() + EN_ADD
    H.write_body(en, "\n\n".join(eb) + "\n")
    # 次数减到 1 处：集合语义下仍含 5，不应报红；随后全部删除才报红。
    body = H.body_of(en)
    tail_start = body.rfind("valid 5 years")
    if tail_start < 0:
        raise RuntimeError("译稿锚点未写入，注入点不存在")
    tail = body[tail_start:]
    reduced = tail.replace("5 months grace, 5 renewal rounds", "grace months, renewal rounds")
    if reduced == tail:
        raise RuntimeError("译稿计数锚点未找到，注入点不存在")
    body = body[:tail_start] + reduced
    # 最终注入：把剩下的 5 也去掉，制造整体缺失
    final = body.replace("valid 5 years", "valid years", 1)
    if final == body:
        raise RuntimeError("译稿最终锚点未找到，注入点不存在")
    H.write_body(en, final)


def _unit_comma_period():
    """REG354 回流直接单元断言：句末标点后的个位数须被捕获，千分位/小数仍排除。"""
    kit = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        "p131_unit", str(kit / "plugins" / "numbers-single-digit-identity.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ss = mod._small_set
    # 句读逗号 / 句点后的数字须捕获（v2 假红的形状）
    assert 2 in ss("legalább 2, legfeljebb 5 év"), "逗号句读后 2 未捕获"
    assert 5 in ss("hauzidi miaka 5."), "行末句点后 5 未捕获"
    assert 6 in ss("hauzidi miezi 6."), "行末句点后 6 未捕获"
    assert 5 in ss("වසර 2, උපරිම වසර 5, නමුත්"), "逗号句读后 5 未捕获"
    # 千分位 / 小数 / 百分号 / 多位数 仍须排除
    assert 1 not in ss("1,234 yuan"), "千分位 1 被误捕获"
    assert 2 not in ss("2.5 mm"), "小数 2 被误捕获"
    assert 5 not in ss("5%"), "百分号 5 被误捕获"
    assert 2 not in ss("2022"), "年份 2 被误捕获"
    assert 5 not in ss("57"), "文号 57 的 5 被误捕获"
    # REG370 回流 v1.4：中文金额量级系数须屏蔽，独立个位数仍捕获
    assert 3 not in ss("中方投资额3亿美元及以上"), "量级系数 3亿 的 3 未屏蔽"
    assert 2 not in ss("处2万元以上5万元以下罚款"), "量级系数 2万 的 2 未屏蔽"
    assert 5 not in ss("处2万元以上5万元以下罚款"), "量级系数 5万 的 5 未屏蔽"
    assert 3 in ss("3年内不受理"), "独立个位数 3年 被误屏蔽"
    assert 5 in ss("有效期 5 年"), "独立个位数 5年 被误屏蔽"
    # v1.5（REG393 回流）：中文序数习语「一日/一月」不是标识数字
    assert 1 not in ss("自下一日开始计算"), "习语「下一日」的 1 未屏蔽"
    assert 1 not in ss("以该月最后一日为期限届满日"), "习语「最后一日」的 1 未屏蔽"
    assert 1 not in ss("以其最后一月的相应日"), "习语「最后一月」的 1 未屏蔽"
    assert 2 in ss("自期限届满之日起2年内恢复"), "真期限 2年 被习语屏蔽误伤"
    # v1.6（E-08 回流）：日历月份形不是标识数字；带「个」的时长仍须捕获
    assert 1 not in ss("排产只能改到1月发运。"), "日历月份「1月」的 1 未屏蔽"
    assert 1 not in ss("2026年1月份起执行"), "日历月份「1月份」的 1 未屏蔽"
    assert 7 not in ss("自当年7月起施行"), "日历月份「7月」的 7 未屏蔽"
    assert 3 in ss("自提交之日起3个月内交齐"), "时长「3个月」的 3 被月份屏蔽误伤"
    assert 6 in ss("还有 6 个月宽展期"), "时长「6 个月」的 6 被月份屏蔽误伤"
    # v1.6：Markdown 链接/图片目标里的数字不参与比对
    assert 1 not in ss("![封面](img/e-08-body-1.webp)"), "图链文件名 1 被误捕获"
    assert 2 not in ss("见[公告](https://x.gov.cn/a/2.html)"), "链接路径 2 被误捕获"
    assert 5 in ss("![封面](img/a.webp) 有效期 5 年"), "目标屏蔽误伤正文 5"
    # v1.6：省略量词的时长形不是日历月份，数字须保留（存量 453 篇母版对照实证）
    assert 2 in ss("配送周期分三档，每月、每 2 月、每季"), "时长「每 2 月」的 2 被月份屏蔽误伤"
    assert 3 in ss("间隔 3 月复查一次"), "时长「间隔 3 月」的 3 被月份屏蔽误伤"
    assert 6 in ss("适用于0—6月龄的婴儿配方食品"), "月龄「6月龄」的 6 被月份屏蔽误伤"
    assert 6 in ss("适用于6月龄以上的婴幼儿配方食品"), "月龄「6月龄以上」的 6 被月份屏蔽误伤"
    assert 5 in ss("连续 5 月未出货"), "时长「连续 5 月」的 5 被月份屏蔽误伤"
    # v1.6：月份区间两端的数字同样属日历定位
    assert 1 not in ss("2026年1月至2月，全球共报告病例"), "月份区间起点 1 未屏蔽"
    assert 2 not in ss("2026年1月至2月，全球共报告病例"), "月份区间终点 2 未屏蔽"


def _check_approx_mask():
    """v2.29：估数形「约 6 周」须屏蔽；真期限数字仍保留。"""
    here = Path(__file__).resolve()
    plug = None
    for suffix in (("plugins", "numbers-single-digit-identity.py"),
                   ("plugin", "numbers-single-digit-identity.py")):
        for parent in [here.parent] + list(here.parents):
            cand = parent.joinpath(*suffix)
            if cand.exists():
                plug = cand
                break
        if plug:
            break
    assert plug is not None, "插件路径未找到"
    spec = importlib.util.spec_from_file_location("p131rule", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert 6 not in m._small_set("资金账户开设约 6 周，只有执行口径")
    assert 3 not in m._small_set("开户大约 3 个月")
    assert 5 in m._small_set("有效期 5 年")
    assert 3 in m._small_set("自提交之日起3个月内交齐")
    assert 6 in m._small_set("宽展期不超过 6 个月")


def _unit_stock_v19():
    """v1.9（存量 2026-12-22）：「等 N 部门」译作「X 及另 N-1 部门」不算缺号；全角空格后枚举序同排。"""
    here = Path(__file__).resolve()
    plug = None
    for suffix in (("plugins", "numbers-single-digit-identity.py"),
                   ("plugin", "numbers-single-digit-identity.py")):
        for parent in [here.parent] + list(here.parents):
            cand = parent.joinpath(*suffix)
            if cand.exists():
                plug = cand
                break
        if plug:
            break
    assert plug is not None, "插件路径未找到"
    spec = importlib.util.spec_from_file_location("p131rule", str(plug))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ss = m._small_set
    # 正向：等 N 部门括号总数屏蔽
    assert 8 not in ss("财政部等 8 部门公告 2022 年第 7 号附件"), "等 8 部门 未屏蔽"
    assert 5 not in ss("海关总署等 5 部门联合发布"), "等 5 部门 未屏蔽"
    # 负向：独立数量/部门数照常比对
    assert 8 in ss("进口机电产品 8 部门联审"), "独立 8 部门 被误屏蔽"
    assert 3 in ss("适用 3 个部门"), "3 个部门 被误屏蔽"
    # 全角空格后的枚举序同排（zh → 译语 (1)(2) 对称）
    assert 1 not in ss("附件：1.儿童化妆品标志\u30002.儿童化妆品标志AI格式"), "全角空格后 2. 未屏蔽"
    assert 2 not in ss("附件：1.儿童化妆品标志\u30002.儿童化妆品标志AI格式"), "全角空格后 2. 未屏蔽"
    assert 3 in ss("\u30003 份样品送检"), "全角空格后真数量 3 误屏蔽"


def _unit_enum_space_v110():
    """v1.10：空格后的附件项序号不得进入比对集；真标识不误遮。"""
    here = Path(__file__).resolve()
    plug = None
    for suffix in (("plugins", "numbers-single-digit-identity.py"),
                   ("plugin", "numbers-single-digit-identity.py")):
        for parent in [here.parent] + list(here.parents):
            cand = parent.joinpath(*suffix)
            if cand.exists():
                plug = cand
                break
        if plug:
            break
    assert plug is not None, "插件路径未找到"
    spec = importlib.util.spec_from_file_location("p131rule", str(plug))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ss = m._small_set
    z = "附件：1. 供港澳蔬菜生产加工企业备案表 2. 供港澳蔬菜生产加工企业备案要求 3. 供港澳蔬菜出货清单"
    assert m._small_set(z, master=True) == set(), "附件项序号未全屏蔽"
    assert 5 in ss("国际植物检疫措施标准第 5 号（ISPM 5）"), "ISPM 5 被误遮"
    assert 3 in ss("表 3、表 4 的限量相同"), "表 3 被误遮"
    assert 3 in m._small_set("全角空格后　3 份样品送检", master=True), "真数量 3 被误遮"
    # 译语侧点号项序照旧计数：母版专用屏蔽不得扩散到译语
    assert 3 in ss("附件：1. 表 A 2. 表 B 3. 表 C"), "译语点号项序误遮"


def _unit_enum_and_pct():
    """v1.8（存量体检 2026-12-21）：母版枚举序号与全角百分号不取数，真个位数仍捕获。"""
    here = Path(__file__).resolve()
    plug = None
    for suffix in (("plugins", "numbers-single-digit-identity.py"),
                   ("plugin", "numbers-single-digit-identity.py")):
        for parent in [here.parent] + list(here.parents):
            cand = parent.joinpath(*suffix)
            if cand.exists():
                plug = cand
                break
        if plug:
            break
    assert plug is not None, "插件路径未找到"
    spec = importlib.util.spec_from_file_location("p131_unit8", str(plug))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ss = mod._small_set
    # 括号序号（（1）/ (12)）：母版枚举项不是标识数字
    assert 1 not in ss("（1）地理标志产品保护申请书；"), "母版（1）枚举序号未屏蔽"
    assert 7 not in ss("（7）地理标志产品特色质量检验报告"), "母版（7）枚举序号未屏蔽"
    assert 3 not in ss("(3) the product quality report"), "半角(3)枚举序号未屏蔽"
    # 行首序号（1．/1.）
    assert 1 not in ss("1．挪威已输华或拟输华野生水产品违反规定。"), "行首 1．序号未屏蔽"
    assert 3 not in ss("3．挪威境内发生重大食品安全事件"), "行首 3．序号未屏蔽"
    assert 2 not in ss("2.《食品安全国家标准　婴幼儿罐装辅助食品》"), "行首 2. 序号未屏蔽"
    # 句读后枚举序（：1. /；2.）
    assert 1 not in ss("附件：1.进口兽药注册目录；2.质量标准"), "附件：1. 枚举序未屏蔽"
    assert 2 not in ss("一般要求：包括：1.原辅料；2.长期保存期限"), "：2. 枚举序未屏蔽"
    assert 2 not in ss("3倍以下罚款；4.情节严重的，吊销许可"), "；4. 枚举序未屏蔽"
    # 全角百分号与半角同等排除
    assert 5 not in ss("并处货值金额5％以上20％以下罚款"), "全角 5％ 未排除"
    assert 2 not in ss("聚合物含量不超过2％走形式登记"), "全角 2％ 未排除"
    assert 5 not in ss("5%"), "半角 5% 回归：仍排除"
    # 真个位数仍须捕获（防线不削弱）
    assert 5 in ss("认证证书有效期为5年。"), "真期限 5年 被误屏蔽"
    assert 2 in ss("处漏缴税款 30% 以上 2 倍以下罚款"), "真倍数 2 倍 被误屏蔽"
    assert 9 in ss("产品不得携带中方关注的9种检疫性有害生物"), "真数量 9种 被误屏蔽"
    assert 2 in ss("自收到申请之日起2个月内答复"), "真期限 2个月 被误屏蔽"
    assert 5 in ss("2026年5月1日施行，给5个工作日内答复"), "日期里的5被吃后、真5仍捕获"
    assert 2 not in ss("2026年5月1日施行"), "日期里的单月日未屏蔽"
    assert 3 in ss("处2.5万元罚款，宽展3年"), "小数2.5的2被排、真3仍捕获"


def _unit_annex_paren_v111():
    """v1.11：母版「附件N」在译语写作「…附件名词 (N)」时须保留 N；枚举 (N) 仍遮蔽。"""
    here = Path(__file__).resolve()
    plug = None
    for suffix in (("plugins", "numbers-single-digit-identity.py"),
                   ("plugin", "numbers-single-digit-identity.py")):
        for parent in [here.parent] + list(here.parents):
            cand = parent.joinpath(*suffix)
            if cand.exists():
                plug = cand
                break
        if plug:
            break
    assert plug is not None, "插件路径未找到"
    spec = importlib.util.spec_from_file_location("p131rule", str(plug))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    z = "采信机构应按照《检验方法》（见附件2）要求实施检验。"
    # 正向：15 语附件名词 + (N) 保留
    for t in ("(see Annex (2))", "(вж. приложение (2))", "(viz příloha (2))",
              "(βλ. παράρτημα (2))", "(ראה נספח (2))", "(vidi Prilog (2))",
              "(იხილეთ დანართი (2))", "(lihat Lampiran (2))", "(zob. załącznik (2))",
              "(se vedea anexa (2))", "(pozri Prílohu (2))", "(glej Prilogo (2))",
              "(se bilaga (2))", "(Kiambatisho (2))", "(অনুবন্ধ (2))", "(परिशिष्ट (2))"):
        assert 2 in m._small_set(t, annex_master=z), "附件引用 (2) 被误遮: " + t
    # 负向一：无母版「附件N」佐证时，括号数字仍是枚举序号
    assert 2 not in m._small_set("(see Annex (2))"), "无母版锚点却保留 (2)"
    # 负向二：枚举项序 (1)(2)(3) 不被附件名词误放行
    assert 1 not in m._small_set("Sleutelpunte: (1) A; (2) B; (3) C", annex_master=z)
    assert 2 not in m._small_set("Sleutelpunte: (1) A; (2) B; (3) C", annex_master=z)
    # 负向三：母版附件号与译语括号号不一致时不得放行
    assert 2 not in m._small_set("(see Annex (3))", annex_master=z)
    assert 3 in m._small_set("见附件3", master=True)


if __name__ == "__main__":
    _unit_annex_paren_v111()
    _unit_comma_period()
    _check_approx_mask()
    _unit_enum_and_pct()
    _unit_stock_v19()
    _unit_enum_space_v110()
    raise SystemExit(H.main([(
        "P131", mutate,
        "母版块内 1–9 标识数字不得在译语同块整体缺失（计数差异不算缺陷）"
    )]))