---
name: ShiJie
description: 试界教育生涯测评平台（xs.shijieu.cn，厦门一中专版）工具集。Use when the user mentions 试界、试界云、shijieu、生涯测评、生涯规划菜单、孵化蛋、小界界、霍兰德、RIASEC、MBTI 测评、多元智能、TOMI、职业价值观、生涯适应力、CAAS、生涯发展状态、MCDSS、ADSA、学业发展状态测评、测评报告、registerByRemote、xauth_ticket，或要通过厦门一中门户 SSO 免密进入该平台、查询/下载本人测评报告。
---

# ShiJie — 试界教育生涯测评平台（xs.shijieu.cn）

> **路径基准**：本文件位于 `references/ShiJie/`，下文 `tools/...` 相对本目录；
> 从技能根执行写完整前缀 `references/ShiJie/tools/...`。
> 共同纪律：含未成年人个人信息——凭据、token 文件不入库、不外传，
> token 一律写仓库外用户目录；文档不落真实姓名/token。

## 认证（✅ 2026-11-17 全链路实测，纯 HTTP 免浏览器）

学校入口是门户菜单「生涯规划」，OAuth2 code 模式，两步换 JWT：

```
① GET  https://xmyz.xmedu.cn/oauth2/oauth2!authorize.action
        ?response_type=code&client_id=1003
        &redirect_uri=https%3A%2F%2Fxs.shijieu.cn%2Fthird-login%2Fxiamenyizhong
   带门户 JSESSIONID（复用 CampusNet 登录态）→ 服务器端 302 落地
   https://xs.shijieu.cn/third-login/xiamenyizhong?code=<32位小写hex>
   ⚠️ code 一次性、即取即用；门户会话失效则 302 → /account/open-api/index.html（拿不到 code）
② POST https://api.shijieu.cn/sjsy/api/student/registerByRemote
        ?code=<code>&redirect=https%3A%2F%2Fxs.shijieu.cn
   空 body + form 头即可 → Set-Cookie XAUTH#sjsy#USER=<JWT>（api.shijieu.cn）+ xauth_sessionid
③ GET  /sjsy/api/user/detail（带 JWT cookie）→ code:200 + 学生档案 = 登录成功
```

```bash
python tools/ShiJieSSO.py check                              # 无凭据可达性
python tools/ShiJieSSO.py sso                                # 自动读 CampusNet 会话换 JWT
python tools/ShiJieSSO.py sso --jsessionid <门户JSESSIONID>
python tools/ShiJieSSO.py verify                             # 校验现有 token
```

- token 文件：`%LOCALAPPDATA%\AutoXMYZ\shijie_token.json`（`{"jwt","account","user_id","school_id","saved_at"}`）
- 备选登录：xauth.shijieu.cn 账号密码（浏览器，无 OCR 验证码）；JWT 过期后重跑 `sso` 即可
- 已实测排除：门户 `iqboard!login.action` 各 service 值均 302 到 index.html（那是 591iq 专用）；
  `/sjsy/api/report/detail?code=…` 是教师端接口，学生 403「非老师用户」——别再试

## 使用

```python
from SjClient import SjClient
c = SjClient()               # 自动读用户目录 token
c.student()                  # userId / realName / school
c.reportSummary()            # 全部测评成绩聚合（分数全在这）
c.reportScores()             # 每份报告的 id + score* 字段
c.evaluation("hld")          # 问卷结构（sections/questions/options）
```

## 业务地图（实测）

| 模块 | 端点/路由 |
|---|---|
| 成绩聚合 | GET `/sjsy/api/report/summary`（mcdss/mbti/hld/caas/tomi/cv-34/madsa 各 `*_report` + 孵化宠物 pet_*） |
| 问卷结构 | GET `/xeval/api/evaluation/get?code=<hld|caas|mcdss|mbti|tomi|cv-34|madsa|yizhong-club>` |
| 交卷 | POST `/xeval/api/evaluation/result/submit` → `data=报告ID` |
| 报告页 | `/careerReport/home` → `/careerReport/report{Hld,Mbti,Cv34}`（学生可看、含详细解读） |
| 报告页 | `/question/report{SDS,Caas,MCDSS,MBTI,Tomi,Cv34}` 直达空白，须经 `/question/homeTranslation` 卡片跳转 |
| 学业测评 | `/madsa/{index,success,report}`（ADSA，3 部分×36 题 7 级） |
| 孵化 | 完成 1 个测评孵化进度 +1，六格满级（首页「查看测评报告」） |

- 题型组件四类：`.detail-item>.answer-item`（hld/caas/mcdss/mbti/ADSA）、
  `.single-vertical>.option`（yizhong 总问卷）、`.single-horizontal-6>.circle`（tomi/cv-34）、
  type 40 排序题（`.hld-sort-six`，按视觉纵坐标交换）
- 答案不在前端持久化，须**单会话内答完并递交**；递交谈 `result/submit`
- 自动化作答需 Playwright 持久化会话（问卷 DOM 交互），SSO/API 链路纯 HTTP 即可

## 注意事项

- api 域两种信封：`{code,message,data}` 为主；读数据先看 `code==200`
- **全站 API/路由总表**：`reference/api.md`（142 条前端路由 + 80+ 端点，bundle 反编译，关键端点已实测）
- 问卷 code 全表见 `reference/api.md`（心理/情绪/适应/人格/关系/家庭 6 类量表 + 其他 20 个，如 mssmhs、scl-90、epq、ssrs…）
- 重要实测端点：`/xeval/api/evaluation/result/get?code=` 取本人答卷原数据；
  `/sjsy/api/report/get?code=<code>&result_id=<id>` 取单份报告全文（explain.overview/推荐职业）；
  `/sjsy/api/school/feature/evaluations` 列本校开放问卷
- 报告维度名：平台报告 UI 用中文名（如霍兰德六型、价值观 10 维度）；
  summary 的 `scoreM*/scoreC*/scoreT*` 数字键**没有公开映射表**，写报告时以报告页 UI 文案为准
- 写纪律：`result/submit`、`profile/save`、`xk_coach/*/save`、`diary/create`、`appointment/*/create`
  为个人数据写操作（部分覆盖旧数据），执行前确认
- 会考/选科等其他模块在 CampusNet，不在本平台
