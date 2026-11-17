# ShiJie 全站 API 与前端路由清单（bundle 反编译 + 学生 token 实测）

> 来源：`xs.shijieu.cn/app/js/app-3bbe2a.js` + vendor-93493e.js + 117 个 chunk（全部已下载，
> 缓存 `C:\Users\Administrator\AppData\Local\Temp\opencode\sjbundle\`，命名 `<id>_<name>.js`）。
> ⚠️ API host：`/sjsy|/xeval|/xbag|/quesnair|/career_diary|/accounts` 均为 `https://api.shijieu.cn` 前缀（app.js 的 axios baseURL）。
> `✅`=已用学生 JWT 实测；其余按 bundle 代码标注方法，未实测参数。

## 登录：门户 SSO 两步换 JWT（✅ 2026-11-17 全链路实测，纯 HTTP）

学校入口是门户菜单「生涯规划」，OAuth2 code 模式；`ShiJieSSO.py` 已封装。

| 步骤 | 方法 | 端点 | 说明 |
|---|---|---|---|
| ① | GET | `https://xmyz.xmedu.cn/oauth2/oauth2!authorize.action?response_type=code&client_id=1003&redirect_uri=https%3A%2F%2Fxs.shijieu.cn%2Fthird-login%2Fxiamenyizhong` | 带门户 JSESSIONID（复用 CampusNet 登录态）；服务器端 302 落地 `xs.shijieu.cn/third-login/xiamenyizhong?code=<32位小写hex>`。⚠️ code 一次性、即取即用；门户会话失效时 302 到 `/account/open-api/index.html`（拿不到 code） |
| ② | POST | `https://api.shijieu.cn/sjsy/api/student/registerByRemote?code=<code>&redirect=https%3A%2F%2Fxs.shijieu.cn` | body + form 头即可；`Set-Cookie XAUTH#sjsy#USER=<JWT>`（api.shijieu.cn 域）+ `xauth_sessionid` |
| ③ | GET | `/sjsy/api/user/detail` | 带 JWT cookie → `code:200` + 学生档案 = 登录成功 |

- 备选登录：xauth.shijieu.cn 账号密码（浏览器，无 OCR 验证码）；JWT 过期后重跑 ①② 即可
- 已实测排除：门户 `iqboard!login.action` 任意 service 值均 302 到 index.html（那是 591iq 专用）；
  `/sjsy/api/report/detail?code=…` 是教师端接口，学生 403「非老师用户」——别再试

## 学生档案 / 会话（sjsy）

| 方法 | 端点 | 说明 |
|---|---|---|
| GET | `/sjsy/api/user/detail` | ✅ 登录判据+档案（student.userId/realName/school） |
| GET | `/sjsy/api/user/logout` | 退出 |
| GET | `/sjsy/api/user/refresh` | 刷新会话 |
| POST | `/sjsy/api/user/verifyCode` | 验证码 |
| GET | `/sjsy/api/student/login` | 账号密码登录 |
| POST | `/sjsy/api/student/modify_self` | 学生改个人资料 |
| GET/POST | `/sjsy/api/student/set_parents_mobile` | 设置家长手机 |
| GET | `/sjsy/api/profile/get` | ✅ 个人档案（未填写→404「尚未填写个人档案」） |
| POST | `/sjsy/api/profile/save` | 保存档案 |
| GET | `/sjsy/api/sys/time` | ✅ 服务器毫秒时间戳 |
| GET | `/sjsy/api/sys/token` | 取 token |
| GET | `/sjsy/api/school/feature/gets` | ✅ 学校功能开关 |
| GET | `/sjsy/api/school/feature/evaluations` | ✅ 本校开放的全部问卷目录：7 类心理量表共 60+ code（见「问卷 code 全表」） |
| GET | `/sjsy/api/school/setting/gets?school_id=` | 学校设置（需 school_id 参数） |
| GET | `/sjsy/api/school/setting/commonConfig` | ✅ 全局配置（gradeYears 等） |
| GET | `/sjsy/api/school/setting/weixinLink` | 微信链接 |

## 测评问卷（xeval）

| 方法 | 端点 | 说明 |
|---|---|---|
| GET | `/xeval/api/evaluation/get?code=<code>` | ✅ 问卷结构（sections/questions/options） |
| GET | `/xeval/api/evaluation/result/get?code=<code>` | ✅ 本人答卷原数据（started/finished/sections，同 get 结构+作答态） |
| POST | `/xeval/api/evaluation/result/submit` | ✅ 交卷 → `data=报告ID`（重测覆盖旧报告） |
| GET | `/sjsy/api/report/summary` | ✅ 全部成绩聚合 |
| GET | `/sjsy/api/report/get?code=<code>&result_id=<id>` | ✅ 单份报告全文（explain.overview/维度分/推荐职业；hld 2895B） |

## 生涯报告 / 导师手册（combineReport、handbook）

| 方法 | 端点 | 说明 |
|---|---|---|
| GET/POST | `/sjsy/api/combineReport/` | 综合报告 |
| GET | `/sjsy/api/combineReport/careerReport/generate` | 生成生涯综合报告 |
| GET | `/sjsy/api/combineReport/careerReport/get` | 取综合报告 |
| GET | `/sjsy/api/combineReport/careerReport/history` | 历史版本 |
| POST | `/sjsy/api/combineReport/careerReport/redo` | 重测 |
| POST | `/sjsy/api/combineReport/careerReport/property` | 报告属性 |
| GET | `/sjsy/api/combineReport/xk_coach/history` | 选科导师历史 |
| GET | `/sjsy/api/career/handbook/careerReport/subType?userId=` | 手册子类型 |
| POST/GET | `/sjsy/api/career/handbook/tutor/report`（`/download`、`/sendEmail?email=`） | 导师报告/PDF 下载/邮件发送 |
| GET | `/sjsy/api/recommend/hld/specialty` | 霍兰德推荐专业 |

## 选科教练（xk_coach，学生端写操作）

| 方法 | 端点 |
|---|---|
| GET/POST | `/sjsy/api/xk_coach/basic/get` / `basic/save` |
| GET/POST | `/sjsy/api/xk_coach/intention/provinces/get` / `save` |
| GET/POST | `/sjsy/api/xk_coach/intention/scoreline/get` / `save` |
| GET/POST | `/sjsy/api/xk_coach/intention/subjects/get` / `save` |
| GET | `/sjsy/api/xk_coach/report/pdf/get` |

## 大学库（xbag，选科/志愿数据）

| 方法 | 端点 |
|---|---|
| GET | `/xbag/area/province/gets`、`/withcity`、`/xbag/area/city/` |
| GET/POST | `/xbag/college/purpose/get2`、`/fuzzy/`、`/save/` |
| POST | `/xbag/college/purpose/xk_coach/analysis`、`/analysis/detail?user_id=` |
| GET | `/xbag/college/purpose/xk_coach/province/years?containLatestYear=1` |
| GET | `/xbag/college/qj/2020?province_id=`、`/requirement/province/years`、`/requirement/statistics/`、`/requirement/subjects/get/` |
| GET | `/xbag/college/score/ranking/list`、`/xbag/college/xkMode` |
| POST | `/xbag/college/specialty/gets` |

## 心理预约 / 生涯日记 / 其他（sjsy）

| 方法 | 端点 |
|---|---|
| GET | `/sjsy/api/appointment/teachers`、`/schedule/available`、`/record/query` |
| POST | `/sjsy/api/appointment/record/create`、`/cancel` |
| GET/POST | `/sjsy/api/diary/get`、`/query`、`/create`、`/remove` |
| GET | `/career_diary/get_lib_url/` |
| GET/POST | `/sjsy/api/guide/query`（✅ 专业指南全表：type20 category=法学 等）、`/guide/get` |
| GET/POST | `/sjsy/api/mind/plan/cases`、`/mind/report/get` |
| POST | `/sjsy/api/feedback/feedback` |
| GET/POST | `/sjsy/api/qj/info/book`、`/info/save`（前恰=情假/请假登记） |
| GET/POST | `/quesnair/get_quesnair/`、`/submit_quesnair/` |
| GET/POST | `/accounts/register/`、`/send_sms_code/`、`/mobile_check/`、`/verify_school_shara_code/`、`/get_user_notifications_qs/`（旧注册体系，未实测） |
| POST | `/sjsy/api/parents/register`、`/bind`、`/bindStudent`（家长端，未实测） |

## 本校开放问卷 code 全表（`feature/evaluations` 实测）

- 生涯测评(type9)：`cv-34 tomi madsa hld caas mcdss mbti`
- 心理健康：`mssmhs scl-90 conners3 conners3-teacher k10`
- 情绪管理：`tas sas sds phq-9 bdi who-5 sass-cs`
- 适应能力：`qsa iat hkra aslec dsq`
- 人格个性：`ses epq pf16 cv-22`
- 他人关系：`its sccs casss ssrs fps`
- 家庭教养：`embu fad zxsfmjzg facesii-cv fes-cv`
- 其他：`yizhong-club(-haicang) ycd qwqn-* qwzx-* qzwz-* gkd_* psci-m s-embu` 等 20 个

## 前端路由（142 条，app.js react-router）

- 测评作答/报告：`/question/home|homeTranslation|detail|map|middleware|success|shareSuccess`、
  `/question/report{SDS,Caas,MCDSS,MBTI,Tomi,Cv34}`、`/question/detail/part1..part10`
- 生涯报告：`/careerReport/{home,report,reportHld,reportMbti,reportCv34,reGenReport}`
- 学业 ADSA：`/madsa/{index,report,success}`
- 选科教练：`/xkCoach/{home,report,reportPrint(+cover/backCover),report{Hld,Mbti,Tomi,Cv34,Xkcp},subjectAnalyze{,/catalog,/detail},wishListAnalyze{,/overview,/detail,/guide},reGenReport}`
- 选课：`/chooseCourse/{stageOne,stageTwo,stageThree,courseRisk}`、`/subjectchoice/close`
- 心理：`/mentality/{index,appoint,appoint/record,appoint/success,articleDetail,questionExplanation,redo,studentRecord,success,summary}`
- 家长端：`/parents/*`（register/bind/code/forget/index/info/report/reportPreview/question/*,videoCourse…）
- 其他：`/personal` `/userInfo(/historyReports)` `/notification(_detail)` `/log/addLog` `/prediction` `/academicGoalAnalysis` `/videoCourse(/video/catalog)` `/qj/{getbook,guide,report}` `/professional_guide` `/subject/{catalog,guide}` `/feedback(/success)` `/reportPreview` `/resetSchoolNum` `/third-login/:provider`
- 多校区品牌：`/{catalog,guide,thanks}/{jinjiang,shijie,tomoroe}`（晋江/石狮/托莫罗校区样式）

## Chunk 命名反查

`app/js/<chunkName>.<hash>.chunk.js`；id→name 映射与 hash 映射在 vendor-93493e.js 的 webpack runtime
（`58:"madsaSuccess"` 与 `{58:"6894b83b"}[e]+".chunk.js"`），共 117 chunk（0-116）。
chunk 名即功能名：`careerReportReportHld`、`xkCoachReportXkcp`、`parentsMap`、`mentalityAppointRecord` 等。

## 写纪律

`xk_coach/*/save`、`diary/create`、`appointment/record/create`、`profile/save`、`evaluation/result/submit`
为学生数据写操作（部分覆盖旧数据），执行前须用户确认。
