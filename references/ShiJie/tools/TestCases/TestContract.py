#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ShiJie 子树契约审计（离线，无网络无凭据）。

检查：
  ① 结构必备：SUBSKILL.md / reference/api.md / tools/ShiJieSSO.py / tools/SjClient.py
  ② 工具可编译：内存 compile，不落 __pycache__
  ③ 无 token/JWT/凭据痕迹：子树内 .py/.md 不得出现真实 JWT（eyJ…）、
     XAUTH cookie 带值、password= 赋值、32 位 hex 真值
     —— 模板占位（`code=<32位小写hex>`）不算命中，正则刻意只匹配真值形态
  ④ SUBSKILL frontmatter：name 正确、description 含域名
  ⑤ api.md 关键锚点：api.shijieu.cn / xs.shijieu.cn / registerByRemote
  ⑥ token 纪律声明 + reference 体积 ≤150KB
"""
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = []


def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, "异常: %s" % e
    RESULTS.append((name, ok, detail))
    return ok


def structure():
    need = ["SUBSKILL.md", "reference/api.md",
            "tools/ShiJieSSO.py", "tools/SjClient.py"]
    miss = [p for p in need if not os.path.exists(os.path.join(ROOT, p))]
    return (not miss), ("结构齐备" if not miss else "缺失 %s" % miss)


def compilable():
    bad = []
    for fn in ("ShiJieSSO.py", "SjClient.py"):
        p = os.path.join(ROOT, "tools", fn)
        try:
            compile(open(p, encoding="utf-8").read(), fn, "exec")
        except SyntaxError as e:
            bad.append("%s L%s %s" % (fn, e.lineno, e.msg))
    return (not bad), ("2 个工具内存编译通过" if not bad else "；".join(bad))


def no_leak():
    """子树内不得有真实凭据痕迹。模板占位不匹配：正则只认真值形态。"""
    pats = [("JWT", re.compile(r"eyJ[A-Za-z0-9_\-]{20,}")),
            ("XAUTH带值", re.compile(r"XAUTH#sjsy#USER\s*[=:]\s*eyJ")),
            ("password赋值", re.compile(r"password\s*=\s*[^\s\"'<>]{6,}", re.I)),
            ("32hex真值", re.compile(r"\b[0-9a-f]{32}\b"))]
    hits = []
    for dp, dns, fs in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in ("__pycache__", ".git")]
        for f in fs:
            if not f.endswith((".py", ".md", ".json")):
                continue
            p = os.path.join(dp, f)
            t = open(p, encoding="utf-8", errors="replace").read()
            for name, rx in pats:
                if rx.search(t):
                    hits.append("%s[%s]" % (os.path.relpath(p, ROOT), name))
    return (not hits), ("无凭据痕迹" if not hits else "泄漏 %s" % hits[:5])


def frontmatter():
    t = open(os.path.join(ROOT, "SUBSKILL.md"), encoding="utf-8").read()
    m = re.match(r"^---\s*\nname:\s*(\S+)", t)
    ok_name = bool(m and m.group(1) == "ShiJie")
    ok_desc = "xs.shijieu.cn" in t[:2000]
    return (ok_name and ok_desc), (
        "frontmatter 正确" if (ok_name and ok_desc)
        else "name=%r / description 含域名=%s" % (m.group(1) if m else None, ok_desc))


def api_md():
    t = open(os.path.join(ROOT, "reference", "api.md"), encoding="utf-8").read()
    must = ["api.shijieu.cn", "xs.shijieu.cn", "registerByRemote",
            "/sjsy/api/user/detail"]
    miss = [k for k in must if k not in t]
    return (not miss), ("api.md 锚点齐备" if not miss else "缺 %s" % miss)


def token_discipline():
    t = open(os.path.join(ROOT, "SUBSKILL.md"), encoding="utf-8").read()
    ok_doc = ("不入库" in t and "仓库外" in t)
    d = os.path.join(ROOT, "reference")
    kb = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)
             if os.path.isfile(os.path.join(d, f))
             and f not in (".session.json",)) / 1024.0
    ok_size = kb <= 150
    return (ok_doc and ok_size), (
        "token 纪律有声明；reference %.0fKB" % kb if (ok_doc and ok_size)
        else "声明=%s / %.0fKB>150" % (ok_doc, kb))


def main():
    print("ShiJie 契约审计（离线，无网络无凭据）")
    print("=" * 56)
    for name, fn in [("结构必备文件", structure),
                     ("工具可编译", compilable),
                     ("无凭据痕迹", no_leak),
                     ("SUBSKILL frontmatter", frontmatter),
                     ("api.md 关键锚点", api_md),
                     ("token 纪律+体积", token_discipline)]:
        check(name, fn)
    npass = 0
    for name, ok, detail in RESULTS:
        print("  [%s] %-20s %s" % ("PASS" if ok else "FAIL", name, detail))
        npass += ok
    print("=" * 56)
    print("%d/%d 通过" % (npass, len(RESULTS)))
    return 0 if npass == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
