# -*- coding: utf-8 -*-
"""试界教育业务客户端（学生端，纯 HTTP）。

认证：XAUTH#sjsy#USER = JWT（api.shijieu.cn 域 cookie，由 ShiJieSSO.py 换取，
token 文件默认 %LOCALAPPDATA%\\AutoXMYZ\\shijie_token.json）。
两种响应信封并存：多数 {code,message,data}（code!=200 即失败）；
个别端点是 {meta:{code,msg},...} —— 读取时两种都要看。

已实测端点（学生会话，2026-11-17）：
  GET  /sjsy/api/user/detail                 登录判据 + 学生档案
  GET  /sjsy/api/report/summary              全部测评成绩聚合（分数全在这）
  GET  /sjsy/api/school/feature/gets         学校功能开关
  GET  /xeval/api/evaluation/get?code=<code> 问卷结构（sections/questions/options）
  POST /xeval/api/evaluation/result/submit   交卷 → data=报告ID
报告页路由（xs.shijieu.cn 前端）：
  /question/homeTranslation                  孵化首页（全部完成后卡片变"查看报告"）
  /careerReport/home → /careerReport/report{Hld,Mbti,Cv34} 生涯报告详情
  /question/report{SDS,Caas,MCDSS,MBTI,Tomi,Cv34}  需经首页跳转才有状态
  /madsa/{index,success,report}              学业测评（ADSA）
注意：/sjsy/api/report/detail?code=… 是教师端接口，学生 403「非老师用户」。
"""
import json, os, urllib.request, urllib.error

API = "https://api.shijieu.cn"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
TOKEN_FILE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "AutoXMYZ", "shijie_token.json")


def _get(url, cookie, timeout=60):
    req = urllib.request.Request(url, headers={"Cookie": cookie, "User-Agent": UA})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8"))


class SjClient:
    def __init__(self, token=None, token_file=None):
        if token is None:
            token = json.load(open(token_file or TOKEN_FILE, encoding="utf-8"))["jwt"]
        self.jwt = token
        self.cookie = "XAUTH#sjsy#USER=" + token

    def _call(self, path):
        d = _get(API + path, self.cookie)
        code = d.get("code") if isinstance(d, dict) else 0
        if "code" in d and code not in (0, 200) and not (isinstance(d.get("meta"), dict)):
            raise RuntimeError("%s -> code=%s msg=%s" % (path, d.get("code"), d.get("message")))
        return d.get("data", d) if isinstance(d, dict) else d

    def userDetail(self):
        return self._call("/sjsy/api/user/detail")

    def reportSummary(self):
        return self._call("/sjsy/api/report/summary")

    def schoolFeatures(self):
        return self._call("/sjsy/api/school/feature/gets")

    def evaluation(self, code):
        return self._call("/xeval/api/evaluation/get?code=" + code)

    # 便捷取值
    def student(self):
        return self.userDetail().get("student") or {}

    def reportScores(self):
        """summary 里按 *_report 摘出 id + 分数字段。"""
        s = self.reportSummary()
        out = {}
        for k, v in s.items():
            if k.endswith("_report") and isinstance(v, dict):
                out[k[:-7]] = {kk: vv for kk, vv in v.items()
                               if kk in ("id", "status") or kk.startswith("score")}
        return out


if __name__ == "__main__":
    c = SjClient()
    st = c.student()
    print("[sj] user_id=%s school=%s" % (st.get("userId"),
                                         (st.get("school") or {}).get("name")))
    for k, v in sorted(c.reportScores().items()):
        print("[sj]", k, v)
