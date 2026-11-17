ShiJie 子树契约审计（离线，无网络无凭据），共 6 项：

1. **结构必备** —— SUBSKILL.md / reference/api.md / tools/ShiJieSSO.py / tools/SjClient.py
2. **工具可编译** —— 内存 `compile()`，不落 `__pycache__`（编译产物会把常量还原成明文，见聚合 AGENTS）
3. **无凭据痕迹** —— 子树内 .py/.md 不得有真实 JWT（`eyJ…`）、XAUTH cookie 带值、
   `password=` 赋值、32 位 hex 真值。
   模板占位（`code=<32位小写hex>`、`XAUTH#sjsy#USER=<JWT>`）**不算命中**——
   正则刻意只匹配真值形态，这是写测试前先扫全子树校准过的。
4. **SUBSKILL frontmatter** —— `name: ShiJie` 且 description 含 `xs.shijieu.cn`
5. **api.md 关键锚点** —— `api.shijieu.cn` / `xs.shijieu.cn` / `registerByRemote` / `/sjsy/api/user/detail`
6. **token 纪律 + 体积** —— SUBSKILL.md 有「不入库」「仓库外」声明；reference ≤150KB

```bash
python references/ShiJie/tools/TestCases/TestContract.py
```

聚合审计（tools/TestCases/TestAggregate.py）以 `(\d+)/\1 通过` 解析本输出，
并把期望通过数写死在 `SUBS["ShiJie"]` —— 改检查项数量时两处必须同步。
