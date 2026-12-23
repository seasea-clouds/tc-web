# -*- coding: utf-8 -*-
"""F08：references 最多 6 条且每条有 title 与 https 链接

三个红面：条数超限、条目缺 title、url 不是 https。

v1.16（E-02 回流 2026-12：gov.cn 系 http 降 warning）
GB 10136-2015 官方 PDF（jckspj.customs.gov.cn）只有 `http://`，写进
references 直接 error——官方站点合法引用被挡交付。现状：url 以 http://
开头且主机属于 .gov.cn（海关/部委官方）时降为 warning（不阻断交付），
报点附「同路径可试 https」提示；其余非 https 形（http://、裸串、ftp 等）
维持 error（站方按混合内容拦截不渲染的红线不变）。

v1.17（F-08 回流 2026-12-17：同篇同 URL 的 gov.cn http warning 按篇聚合）
44 语同一份 references 的同一官方 http URL 复现 44 条文字完全相同的
warning（48 语篇实测 48 条固定噪声，掩盖真问题）。端口径不变（仍为
warning、不阻断），只在报告层按 (篇, URL) 聚合为一条并标出复用语数；
单语命中的仍按 lg/slug 报点。其余非 gov.cn 的 error 保持 per-lg 逐条。
"""
import re

RULE = "F08"
RULES = [RULE]
PHASE = 20
CATEGORY = "frontmatter"
APPLIES_TO = ["insight", "regulation"]
NEEDS = ["parsed"]
SEVERITY = "error"

# 判据真实射程（自检台架据此校验注入点；写窄了会误报，写宽了等于没校验）
COVERAGE = {"langs": "all", "zones": ['frontmatter']}

RATIONALE = {
    RULE: "v1.15 实测：某语 references 粘了 9 条（把整页参考链接全抄进来），"
                    "文章页参考区长度超过正文；另有多条 url 写成 http://，站方按混合内容"
                    "拦截不渲染。6 条上限来自站方模板的参考区高度约束。"
                    "v1.16（E-02 回流 2026-12）：官方站点 http 降 warning——GB 10136 "
                    "官方 PDF（jckspj.customs.gov.cn）只有 http，写进 references 直接 "
                    "error 挡住合法引用；主机以 .gov.cn 结尾的 http:// 降 warning 并提示"
                    "「同路径可试 https」，其余非 https 形维持 error。"
                    "v1.17（F-08 回流 2026-12-17）：同篇多语共用同一官方 http URL 时，"
                    "逐语各报的 warning 文字完全相同（F-04/F-08 篇 48 语→48 条固定噪声），"
                    "按 (篇, URL) 聚合为一条并列出复用语数；红线不变（仍 warning 不阻断、"
                    "非 gov.cn http 仍 per-lg error）。",
}

# .gov.cn 系主机（含 customs.gov.cn / samr.gov.cn 等部委子域）
_GOV_CN_RE = re.compile(r"^https?://[A-Za-z0-9.-]*\.gov\.cn[/:?#]", re.I)


def run(view, emit):
    for art in view.articles:
        gov_http = {}       # url -> [lg, ...]（保持首次出现顺序）
        for lg in art.langs:
            refs = art.fm(lg).get("references") or []
            if len(refs) > 6:
                emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                     "references 最多 6 条")
            for r in refs:
                if not r.get("title"):
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "references 条目缺 title: %r" % r)
                url = str(r.get("url", ""))
                if re.match(r"^https://", url):
                    continue
                if _GOV_CN_RE.match(url + "#"):
                    gov_http.setdefault(url, []).append(lg)
                else:
                    emit(RULE, SEVERITY, "%s/%s" % (lg, art.slug),
                         "references url 必须 https:// 开头: %r" % url)
        # v1.17：gov.cn http 的 warning 按 (篇, URL) 聚合
        for url, lgs in gov_http.items():
            if len(lgs) > 1:
                emit(RULE, "warning", art.slug,
                     "references 官方站点为 http://（不阻断）：%r——%d 语共用同一 URL"
                     "（%s%s）；同路径可试 https，站方渲染不受影响"
                     % (url, len(lgs), "/".join(lgs[:4]),
                        " 等" if len(lgs) > 4 else ""))
            else:
                emit(RULE, "warning", "%s/%s" % (lgs[0], art.slug),
                     "references 官方站点为 http://（不阻断）：%r——"
                     "同路径可试 https，站方渲染不受影响" % url)
