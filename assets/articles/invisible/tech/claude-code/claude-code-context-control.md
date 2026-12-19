Claude Code 的上下文有两处可以主动控制：压缩在什么时候发生，以及 MCP 工具的描述占多少。下面分别记录怎么调，以及怎么先看清是哪一部分在吃 token。

## 先看清上下文被谁吃了

会话里执行 `/context`（桌面端也可以用 `get_usage` 这类接口）会按类别给出 token 占用：Messages、MCP tools、System tools、System prompt、Skills、Memory files，以及当前的 auto-compact 触发百分比。

上一次排查的实测数据：两个 MCP server，MCP tools 就占了 51k tokens，约占总窗口的 13%，比 System tools（26k）还多一倍。这个比例说明问题不在"带了多少个 MCP server"，而在某个 server 暴露了多少个工具。

## autocompact 触发点

默认情况下，1M 窗口的模型（Fable、Opus 4.7+、Sonnet 5+、Haiku 5.5）用的是 `auto` 窗口，约 400K tokens 处触发压缩，不是等窗口满。如果观察到的是接近满窗才压，先显式设一个值确定触发点。

在会话里直接执行：

```
/autocompact 300k
```

立即对当前会话生效，并写入用户 settings 的 `modelSettings`，之后同模型的会话沿用。最小值 100k，上限被截断在该模型的窗口内。不带参数查看当前值，`/autocompact auto` 恢复默认。

等价的配置文件写法是 `~/.claude/settings.json`：

```json
{
  "autoCompactWindow": 200000
}
```

按模型设置时放进 `modelSettings`，优先级高于顶层键：

```json
{
  "modelSettings": {
    "claude-opus-5-5": {
      "autoCompactWindow": 300000
    }
  }
}
```

环境变量 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` 优先级最高，一次性覆盖 settings 和命令行。注意裸数字按 token 计，写 `200` 是 200 tokens 而不是 200k，要写 `200k`。一次性操作可以用 `claude --autocompact 500k`，不改动保存的设置。

数值形式：纯 token 数（`200000`）、带 `k` / `M` 后缀（`500k`、`1M`），或 100 到 1000 的裸数字表示千（`200` 等于 200,000）。

## MCP 工具 schema 的占用

MCP 的每个工具都要把名字、描述、完整 JSON schema 注入上下文，且是常驻的，跟用不用无关。playwright MCP 是最典型的反面例子：0.0.86 版本默认暴露 83 个 `browser_*` 工具，按 capability 分布为

- core 24 个
- storage 17 个
- devtools 13 个
- vision 6 个
- testing 5 个
- network 4 个
- pdf、config 各 1 个

其中 tracing、video 录制、localStorage / sessionStorage / cookie 的逐个读写、坐标系鼠标操作、WebMCP 这些东西，日常浏览网页一次都用不到。

查证办法是直接读包里的定义：`<npx 缓存>/node_modules/playwright-core/lib/coreBundle.js` 里，每个工具用 `defineTool({ capability: ..., schema: {...} })` 声明，按 `capability:` 计数就能知道各分组的工具量。

### 只在源头加载需要的 capability

playwright MCP 支持 `--config` 指向配置文件，配置里的 `capabilities` 数组决定加载哪些组。新建 `~/.claude/playwright-mcp-config.json`：

```json
{
  "capabilities": ["core"],
  "webmcp": false
}
```

然后把 `~/.claude.json` 里 playwright 的启动参数指向它（Windows 上注意用正斜杠，JSON 里的反斜杠容易在脚本生成时被转义吃掉）：

```json
"playwright": {
  "type": "stdio",
  "command": "cmd",
  "args": [
    "/c",
    "npx",
    "@playwright/mcp@latest",
    "--config",
    "C:/Users/15951/.claude/playwright-mcp-config.json"
  ],
  "env": {}
}
```

只留 core 后工具从 83 个降到 24 个。需要额外能力时往 `capabilities` 里加 `storage`、`network` 等即可，不用改别处。

配置改变后要重启会话才生效，重启后用 `/context` 对比 MCP tools 那一项的数值。

### 补充说明

Claude Code 侧的 `~/.claude.json` 里，MCP server 条目还支持 `disabledTools` 数组，可以按工具名精确屏蔽。它适合从几十个工具里再去掉零星几个（比如 `browser_run_code_unsafe`），但不适合替代 capability 级别的裁剪——手写一长串工具名既容易漏，也看不到源头还有哪些没列。

判断某个 MCP server 值不值得留，可以按"工具数 × 平均 schema 长度"估一下：wechat 这类只有 3 个工具的自建 server 基本不构成开销，而任何默认全量暴露能力的通用 server（playwright、各类浏览器 / 云服务 MCP）都值得先去 config 里裁一刀。
