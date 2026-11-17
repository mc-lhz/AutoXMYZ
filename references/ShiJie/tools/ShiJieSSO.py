# -*- coding: utf-8 -*-
"""试界教育（shijieu.cn）SSO 换令牌 —— 厦门一中门户 OAuth2 code → JWT，纯 HTTP。

实测链路（2026-11-17，三段全部无浏览器验证通过）：
  1) 门户菜单「生涯规划」= GET https://xmyz.xmedu.cn/oauth2/oauth2!authorize.action
       ?response_type=code&client_id=1003
       &redirect_uri=https%3A%2F%2Fxs.shijieu.cn%2Fthird-login%2Fxiamenyizhong
     带门户 JSESSIONID 访问 → 302 落地
     https://xs.shijieu.cn/third-login/xiamenyizhong?code=<32位小写hex>
     （authorize 是服务器端 302，code 只此一次、即取即用）
  2) POST https://api.shijieu.cn/sjsy/api/student/registerByRemote
       ?code=<code>&redirect=https%3A%2F%2Fxs.shijieu.cn
     （空 body，form 头即可；Referer 用 https://xs.shijieu.cn/ 即可）
     → 200，Set-Cookie：XAUTH#sjsy#USER=<JWT>（api.shijieu.cn）+ xauth_sessionid
  3) 凭 XAUTH#sjsy#USER 调业务接口；GET /sjsy/api/user/detail 即登录判据
     （返回 data.student.userId / realName / school）。

CLI:
  python tools/ShiJieSSO.py sso --jsessionid <门户JSESSIONID>
  python tools/ShiJieSSO.py sso                       # 自动读 CampusNet 会话文件
  python tools/ShiJieSSO.py sso --out <token文件>      # 默认 %LOCALAPPDATA%\AutoXMYZ\shijie_token.json
  python tools/ShiJieSSO.py verify --token-file <文件>  # 校验现有 JWT 是否仍有效
  python tools/ShiJieSSO.py check                      # 无凭据探测链路可达性

输出 token 文件：{"jwt": "...", "account": "yz_...", "saved_at": "..."}
⚠️ token 文件一律写仓库外用户目录；文档/代码不落真实 token。
"""
import base64, json, os, re, sys, time, urllib.request, urllib.error, http.cookiejar

PORTAL = "https://xmyz.xmedu.cn"
AUTHORIZE = (PORTAL + "/oauth2/oauth2!authorize.action?response_type=code"
             "&client_id=1003"
             "&redirect_uri=https%3A%2F%2Fxs.shijieu.cn%2Fthird-login%2Fxiamenyizhong")
API = "https://api.shijieu.cn"
REDIRECT = "https%3A%2F%2Fxs.shijieu.cn"
SESSION_FILE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "AutoXMYZ", "session.json")
TOKEN_FILE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "AutoXMYZ", "shijie_token.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # 手动逐跳，抓 Set-Cookie
        return None


def _open(opener, req, timeout=60):
    try:
        return opener.open(req, timeout=timeout), None
    except urllib.error.HTTPError as e:
        return e, e.code


def load_campus_jsessionid():
    if os.path.exists(SESSION_FILE):
        sess = json.load(open(SESSION_FILE, encoding="utf-8"))
        j = (sess.get("cookies") or {}).get("JSESSIONID") or sess.get("JSESSIONID")
        if j:
            return j, SESSION_FILE
    return None, SESSION_FILE


def step_authorize(jsessionid):
    """1) authorize → 302 → third-login?code=...。返回 (code, 逐跳记录)。"""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj),
                                     _NoRedirect, urllib.request.HTTPRedirectHandler())
    hops, code = [], None
    url, cookie = AUTHORIZE, "JSESSIONID=" + jsessionid
    for i in range(10):
        req = urllib.request.Request(url, headers={"Cookie": cookie, "User-Agent": UA})
        r, err = _open(op, req)
        if r is None:
            raise RuntimeError("authorize HTTP %s: %s" % (err, url[:120]))
        hops.append((r.status, url[:150]))
        setc = r.headers.get_all("Set-Cookie") or []
        for c in setc:
            m = re.match(r"JSESSIONID=([^;]+)", c)
            if m:
                cookie = "JSESSIONID=" + m.group(1)
        loc = r.headers.get("Location")
        if loc:
            m = re.search(r"[?&]code=([0-9a-f]{32})", loc)
            if m:
                code = m.group(1)
            url = loc if loc.startswith("http") else urllib.parse.urljoin(url, loc)
            continue
        m = re.search(r"[?&]code=([0-9a-f]{32})", r.geturl())
        if m:
            code = m.group(1)
        break
    if not code:
        raise RuntimeError("authorize 未取到 code（门户会话可能失效）: %s" % hops)
    return code, hops


def step_register(code):
    """2) registerByRemote → JWT cookie。返回 (jwt, 逐跳记录)。"""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj),
                                     _NoRedirect, urllib.request.HTTPRedirectHandler())
    url = (API + "/sjsy/api/student/registerByRemote?code=" + code
           + "&redirect=" + REDIRECT)
    req = urllib.request.Request(url, method="POST", data=b"", headers={
        "User-Agent": UA, "Origin": "https://xs.shijieu.cn",
        "Referer": "https://xs.shijieu.cn/", "Content-Type": "application/x-www-form-urlencoded"})
    hops = []
    for i in range(10):
        r, err = _open(op, req)
        if r is None:
            raise RuntimeError("registerByRemote HTTP %s: %s" % (err, url[:120]))
        hops.append((r.status, r.geturl()[:150]))
        loc = r.headers.get("Location")
        if loc and i < 9:
            url = loc if loc.startswith("http") else "https://api.shijieu.cn" + loc
            req = urllib.request.Request(url, method="POST", data=b"", headers={
                "User-Agent": UA, "Referer": "https://xs.shijieu.cn/"})
            continue
        break
    jwt = next((c.value for c in cj if c.name == "XAUTH#sjsy#USER"), None)
    if not jwt:
        raise RuntimeError("registerByRemote 未换取 JWT: %s" % hops)
    return jwt, hops


def user_detail(jwt):
    req = urllib.request.Request(API + "/sjsy/api/user/detail",
                                 headers={"Cookie": "XAUTH#sjsy#USER=" + jwt, "User-Agent": UA})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
    if d.get("code") != 200:
        raise RuntimeError("user/detail code=%s（JWT 可能已失效）" % d.get("code"))
    return d["data"]


def sso(jsessionid=None, out=None):
    j, src = jsessionid, None
    if not j:
        j, src = load_campus_jsessionid()
    if not j:
        raise SystemExit("缺门户 JSESSIONID：--jsessionid 或先跑 CampusNet 登录")
    code, hops1 = step_authorize(j)
    jwt, hops2 = step_register(code)
    data = user_detail(jwt)
    stu = data.get("student") or {}
    token = {"jwt": jwt, "account": stu.get("account") or data.get("account"),
             "user_id": stu.get("userId"), "school_id": (stu.get("school") or {}).get("id"),
             "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    out = out or TOKEN_FILE
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(token, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[sso] code=%s... -> JWT(%d chars) -> user/detail code=200" % (code[:8], len(jwt)))
    print("[sso] 校验 OK: user_id=%s school_id=%s" % (token["user_id"], token["school_id"]))
    print("[sso] token 已写入 %s" % out)
    return token


def verify(token_file=None):
    tf = token_file or TOKEN_FILE
    tok = json.load(open(tf, encoding="utf-8"))
    data = user_detail(tok["jwt"])
    stu = data.get("student") or {}
    print("[verify] OK user_id=%s（token 有效）" % stu.get("userId"))
    return True


def check():
    for name, url in [("authorize", AUTHORIZE), ("api", API + "/sjsy/api/user/detail")]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            r = urllib.request.urlopen(req, timeout=30)
            print("[check] %s -> %s" % (name, r.status))
        except urllib.error.HTTPError as e:
            print("[check] %s -> HTTP %s（可达）" % (name, e.code))
        except Exception as e:
            print("[check] %s -> FAIL %s" % (name, e))


def main():
    argv = sys.argv[1:]
    cmd = argv[0] if argv else "sso"
    jid = out = tf = None
    args = argv[1:]
    for i, a in enumerate(args):
        if a in ("--jsessionid", "-j"):
            jid = args[i + 1]
        elif a == "--out":
            out = args[i + 1]
        elif a == "--token-file":
            tf = args[i + 1]
    if cmd == "sso":
        sso(jid, out)
    elif cmd == "verify":
        verify(tf)
    elif cmd == "check":
        check()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
