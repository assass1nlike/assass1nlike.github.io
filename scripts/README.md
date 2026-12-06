# 留言服务

主页留言使用 `guestbook-config.js` 中的 Supabase 项目。`.github/workflows/supabase-keepalive.yml` 每 3 天读取一次公开留言，避免免费版项目因长期无活动被暂停。

首次初始化时，在新项目的 SQL Editor 中执行根目录 `guestbook-supabase-schema.sql` 全部内容。脚本创建留言表、开放访客读取公开留言和提交留言的权限，并启用行级权限；访客不能读取非公开留言，也不能修改或删除留言。站主可在 Supabase Table Editor 的 `guestbook_messages` 表中查看和管理所有留言。

`authProviders: ['github']` 显示 GitHub 登录入口，`emailAuth: true` 启用邮箱验证码登录。Google 暂不启用。匿名留言无需开启 Supabase Auth 的 Anonymous Sign-Ins。

1. 在 Supabase 的 Authentication → URL Configuration 中，将 Site URL 设为 `https://www.assassinlike.top/`。Redirect URLs 添加 `https://www.assassinlike.top/` 和本地测试地址 `http://localhost:8000/`、`http://127.0.0.1:8000/`；使用其他本地端口时也需登记对应地址。
2. 使用 `assass1nlike` 登录 GitHub，在 Settings → Developer settings → OAuth Apps → New OAuth App 创建应用。名称可用 `assassinlike Homepage`，Homepage URL 填 `https://www.assassinlike.top/`，Authorization callback URL 填 `https://myrhtqbjnkxqaniuivzm.supabase.co/auth/v1/callback`。将应用的 Client ID 和 Client Secret 填入 Supabase 的 Authentication → Sign In / Providers → GitHub，并启用、保存。
3. 在 Supabase 的 Authentication → Sign In / Providers 中启用 Email。邮箱登录使用 `signInWithOtp` 发送验证码、`verifyOtp` 验证并创建会话，不要求密码；首次验证成功会创建用户。

OAuth 的平台回调地址是 Supabase 的 `/auth/v1/callback`，不要填成主页地址；主页和 localhost 地址用于 Supabase 登录完成后的回跳。Client Secret 仅保存在对应平台和 Supabase 后台，不加入仓库。登录后取消“匿名显示”即可展示昵称和头像；邮箱用户可保存公开昵称，未设置时显示“已登录访客”，不会使用邮箱地址作为公开昵称。

邮箱发信使用自定义 SMTP，不能依赖 Supabase 自带发信服务向普通访客发送邮件。以 Resend 为例：

1. 在 Resend → Domains 添加 `auth.assassinlike.top`。按 Resend 显示的实际值，在阿里云 DNS 添加验证和发信所需记录；不修改主页 `www` 的 CNAME。域名验证成功后，以 `login@auth.assassinlike.top` 发信。
2. 在 Resend 创建具有 Sending access 权限的 API Key，并限定为上述域名。
3. 在 Supabase → Authentication → Emails → SMTP Settings 启用 Custom SMTP。Sender email 填 `login@auth.assassinlike.top`，Sender name 填 `assassinlike`，Host 填 `smtp.resend.com`，Port 填 `465`，Username 填 `resend`，Password 填 Resend API Key。密钥不放入前端或仓库。
4. 在 Emails 的 Magic Link 模板中展示 `{{ .Token }}`，不要只保留 `{{ .ConfirmationURL }}` 登录链接；Confirm signup 模板也展示 Token，以覆盖首次注册。邮件正文可用 `<p>你的登录验证码是：</p><p><strong>{{ .Token }}</strong></p><p>请返回网站输入验证码。若非本人操作，请忽略此邮件。</p>`。
5. 在本地页面发送验证码，验证新用户和再次登录、保存昵称、匿名选项与退出登录。实际发信测试使用自己的邮箱，不需要公开留言；未测试前不能认为 SMTP 或整个登录流程已验证成功。

前端只配置 Publishable key。它放在 `apikey` 请求头，`Authorization` 只在用户登录后携带会话 token。数据库密码、Secret key 和 service_role key 不放入网站文件。

验证前端留言逻辑：`node --test scripts/test-guestbook.cjs`。实际数据库的建表、读写及非公开留言权限还需在新项目初始化后验收。

# 内容仓库

网站代码在本仓库（公开），具体内容在私有仓库 `assass1nlike/everlasting`，clone 在本仓库的 `everlasting/` 下，本仓库的 `.gitignore` 忽略整个目录。笔记、科研项目、草稿都在那里正常 commit / push；`everlasting/research/` 是其中的一个目录，原来的独立仓库 `assass1nlike/research` 的历史已合并进来。

公开仓库只保存网站要展示的副本：文章由 `export-articles.py` 复制到 `assets/articles/`，实验记录由 `export-experiments.py` 复制到 `assets/experiments/`。换一台电脑时，先 clone 本仓库，再把 `assass1nlike/everlasting` clone 到 `everlasting/`，导出脚本才能运行。

内容仓库自己的 `.gitignore` 排除超过 GitHub 100 MB 上限的文件、成片和可重新生成的产物（各项目目录下的 `.gitignore` 排除 `build/`、`out/`、`vendor/` 等），以及嵌套的独立仓库（第三方 clone、`azr-3b-repro`）。这些文件只存在本机。

# 一键发布

在仓库根目录运行 `python scripts/publish.py`，依次更新学习积累／AI/ML/CS 之外／技术杂记、开源社区里的 PR 与 issue、论文阅读、录用信息（含 `--deep`），然后自动提交并推送到 `origin/main`。

- 只发布学习积累、AI/ML/CS 之外、技术杂记：`python scripts/publish.py --only articles`
- 只发布论文阅读及录用信息：`python scripts/publish.py --only papers`
- 只刷新开源社区的 PR 与 issue：`python scripts/publish.py --only community`

开源社区页面分两块。PR 与 issue 由 `scripts/export-contributions.py` 用本机 `gh` 登录拉取，只收录别人仓库里的记录，自己的仓库在 `--own` 里排除。按仓库分组，仓库按 star 数排序，数据存到 `assets/community/index.json`。自己的仓库同理由 `scripts/export-projects.py` 从 GitHub 读取 README。`--only community` 两个都刷新，网页不会实时访问 GitHub。

每天自动同步由 `scripts/daily-community.ps1` 完成：Windows 计划任务 `assassinlike-community-sync` 每天 10:17 运行它，刷新 PR 与 issue、贡献日历和仓库 README，提交并推送；日志在 `scripts/.cache/daily-community.log`（不提交）。安装或重装用 `powershell -ExecutionPolicy Bypass -File scripts/install-daily-community.ps1`。

论文库默认是 `D:\papers`，可用 `--source` 指定；`-m "提交说明"` 可自定义提交信息。命令提交 `assets/articles/` 下的文章副本与目录、论文数据／配置等导出结果，不提交 `everlasting/` 里的任何源文件；内容仓库的改动要在 `everlasting/` 里单独提交推送。网站代码改动仍单独提交。请在 `main` 分支、暂存区为空时运行；更新或提交失败会停止，推送失败保留本地提交，不强制覆盖远程。录用来源暂时不可用时保留已有记录，未确认情况记录在检查清单中。

下方的独立更新命令仍用于本地预览，不自动提交或推送。

# 文章列表

全站语言按钮由 `site-i18n.js` 管理，默认中文，并在当前浏览器记住选择。它只翻译明确列出的网站界面区域；文章标题、摘要、正文、章节目录、论文文件夹名及用户留言保持原文。动态插入的界面文字也会更新，切换不会重载页面或重置筛选。新增界面文案时补充该文件的 `phrases` / 数量表达规则；正文旁的独立界面提示可标记 `data-site-ui`，不要给 Markdown 正文添加这个标记。

学习积累、AI/ML/CS 之外、技术杂记使用同一个更新命令。在仓库根目录运行：

```powershell
python scripts/export-articles.py
```

| 栏目 | 发布目录（相对仓库根目录） |
| --- | --- |
| 学习积累 | `everlasting/invisible/learning/math-theoretical/` 中 `files` 列出的文件，以及 `everlasting/invisible/learning/preliminaries.md` |
| 技术杂记 | `everlasting/invisible/tech/` |
| AI/ML/CS 之外（目前只有年终总结） | `everlasting/invisible/others/annual/` |
| 项目经历 | `everlasting/invisible/abstract/` |

写好后把 Markdown 和图片放入对应发布目录，可创建子文件夹，文件名不限。学习积累栏目的 `learning/math-theoretical/` 里还有未公开的笔记，所以只发布 `scripts/articles.json` 中该来源 `files` 列出的文件，新增一篇需要把文件名加进列表；列表中的文件缺失时导出会报错。AI/ML/CS 之外目前只有年终总结。文章首个 `# 一级标题` 用作列表标题；没有一级标题时使用文件名。标题提取跳过 YAML 元数据与代码块。

**图片放置：** 每篇文章的图片放在文章同级或子目录下（如 `tech/article-name/figures/` 或 `learning/math-theoretical/note-name/images/`），保持文章自包含，方便移动和归档。图片使用相对路径引用，例如 `![说明](./figures/demo.png)` 或 `<img src="figures/demo.png">`。导出时只复制文章实际引用、且位于 `everlasting/` 内的图片。不要使用顶层共享目录。

新增、改名、删除文章或修改标题后运行命令，刷新本地页面即可检查；修改正文或图片后也要重新运行，因为网站读取的是副本。预览可运行 `python -m http.server 8000`，打开 `http://localhost:8000/`。脚本把每篇文章及其图片复制到 `assets/articles/`（`everlasting/invisible/x.md` 对应 `assets/articles/invisible/x.md`），删除已撤下文章的旧副本，并生成 `assets/articles/catalog.js`；它不修改源文件、不暂存、不提交、不推送。文章在目录、链接、阅读数和批注中仍以 `everlasting/...` 路径标识，前端的 `rootAssetPath()` 把它映射到副本，所以副本的位置变化不影响已有链接和批注。

除学习积累栏目外，发布目录中所有 Markdown 都会被收录；草稿请放在这些目录之外。脚本跳过内容仓库 `.gitignore` 排除的文件、隐藏文件与目录、`tmp`、`__pycache__`、`node_modules`、符号链接／目录联接，以及 `AGENTS.md`、`CLAUDE.md`、`README.md`。`sources` 必须位于 `everlasting/` 内，否则导出报错。没有发布的文章只存在于私有仓库，网站上访问不到。

特殊设置在 `scripts/articles.json`：`sources` 指定扫描目录，`overrides` 可指定显示标题、发布日期或旧链接别名。除学习积累笔记外，新增文章通常不需要修改该文件。学习积累、AI/ML/CS 之外和技术杂记按发布日期从晚到早排列，同日文章保留扫描顺序。`preliminaries.md` 显示“补一些非常basic的知识”，日期为 `2026-07-15`，现有阅读链接与年终总结筛选保留。

列表与阅读页显示首次发布日期 `publishedAt`，格式为 `YYYY-MM-DD`，按上海时区记录。日期一旦写入 `catalog.js` 就保留下来，修改正文或重新生成目录都不会变，换电脑后也不会重置。新文章的日期取内容仓库 `everlasting/` 历史中该文件首次提交的日期；还没提交过的新文章用首次生成目录的当天。内容仓库建于 2026-11-22，在此之前发布的文章都已有保存的日期。需要指定日期时，在 `scripts/articles.json` 的 `overrides` 中为对应路径设置 `"publishedAt": "2023-12-31"`，它优先于保存的日期。

页面只显示日期数字。现有三篇年终总结的日期指定为次年正月初二；12 篇导入的学习笔记按原下载文件的日期、编号升序分配在 `2026-08-20` 至 `2026-09-10`，属于人工补定日期，已写入 `overrides`，不会被 Git 日期覆盖。

验证更新脚本：`python -B -m unittest discover -s scripts -p "test_export_articles.py"`。

AI/ML/CS 之外、学习积累、技术杂记和开源社区共用 `article-library.js` 和 `article-library.css`，从 Markdown 提取摘要、搜索正文。独立分类页每页 6 项，首页预览每页 3 项，只有一页时隐藏分页。年终总结属于AI/ML/CS 之外列表，右侧排序下方、分隔线下的“只看子集：各年年终总结”可切换筛选。AI/ML/CS 之外、学习积累、技术杂记不显示主题和状态；子集、搜索、排序及页码保留在分类页 URL 中，阅读页的返回链接会带回原来的列表状态。“技术杂记”沿用 `cat=tech` 和原文章目录。

文章默认按发布日期从晚到早显示；开源社区将可阅读内容放在待补充和加载失败的条目前。列表显示字数（中文字符数加英文单词数，排除公式与网址）。桌面阅读页将目录置于侧栏，移动端默认折叠，目录高亮随当前章节更新。上一篇/下一篇按同栏目目录顺序生成。

# 链接分享

每篇文章有一个链接预览页 `/share/<slug>/`。页面的 Open Graph 标签和 1200×630 卡片图让微信、X、Discord、Telegram 等直接显示成卡片，浏览器打开后自动跳到阅读页。文章的 slug 写在目录的 `share` 字段里，预览页与卡片由 `scripts/export-share.py` 根据目录和实验数据生成：`share/` 放页面，`assets/share/` 放图片，撤下的文章对应文件会被删除。阅读页标题旁的「分享」按钮调起系统分享，手机上等的就是这个地址；没有系统分享时复制链接。

首页的卡片是 `assets/share/home.png`，用的两张紫色三角来自 `figs/piece.png`，标签写在 `index.html` 里，不随导出变化。卡片改了样式要重新运行 `python scripts/export-share.py`，`publish.py` 会自动执行。

# 论文阅读

在仓库根目录运行：

```powershell
python scripts/export-paper-tree.py --source D:\papers
```

它会递归导出目录结构，以及同名 `.md` 的讲解到 `assets/papers/`。网站直接读取这些静态 JSON；浏览器不会访问本地磁盘。更新论文库后重新运行，并随网站一起部署导出文件即可。

首次使用安装 PDF 文本读取依赖：`python -m pip install PyMuPDF`。同步时只读取 PDF 首页的 arXiv 编号，生成对应的 `/abs/` 原文链接；不把讲解或参考文献中引用的论文误当作原文。没有首页编号的论文，可将人工核对后的地址写入 `scripts/paper-links.json`，键为相对论文库根目录的路径（不含扩展名）。无法确认时页面显示“暂无已确认的 arXiv 链接”。

- PDF 只登记条目，不复制、上传或提供在线阅读；本地原文件不会被改动。
- 同一目录中同名的 PDF / Markdown 合并为一个条目；只有其中一种也会收录。
- 最后一个独占一行的 `---` 后的非空正文作为概述，前面作为详细讲解。忽略 YAML 元数据和代码块内的分隔符；无分隔段时仅提供详细讲解。该规则按约定拆分，不做语义判断。
- 忽略 `tmp`、`__pycache__`、隐藏文件、符号链接及 `AGENTS.md` / `CLAUDE.md` / 各目录的 `index.md` 导读；保留空分类。
- `scripts/paper-exclude.json` 列出不上网站的路径（相对论文库根目录，大小写不敏感，`*` 可跨目录）：目前是 `_archive/`、`inbox/` 和所有 `*_review.md` 审稿意见。
- 再次导出会移除已经撤下条目对应的旧 JSON 讲解，仅操作本工具先前登记的文件。
- 当前导出的是全部收录条目的讲解，部署前可在本地检查。页面没有嵌入原 PDF；Markdown 中的本地图片附件暂不导出。

用现有的静态服务打开 `/category.html?cat=papers`；主页的论文阅读预览使用同一份目录。

会议与期刊标签在导出目录后单独更新：

```powershell
python scripts/update-paper-publications.py
# 对剩余条目主动检索正式论文集目录
python scripts/update-paper-publications.py --deep
```

脚本优先按 arXiv 编号关联论文。没有编号时读取本地 PDF 的结构化标题、作者和 DOI；缺少这些字段的公开论文，可在 `scripts/paper-identities.json` 按“相对论文库路径（不含扩展名）”填写核对后的 `title`、`authors` 和可选的 `year`。这类结果以 `paper:<目录中的论文 ID>` 保存，网页同样显示标签；匿名稿件或只有简称的条目不会凭名字猜录用结果。PDF 不会上传，`--source` 可指定本机论文库位置。

标题会去除 HTML／LaTeX 的字体修饰，保留实际文字与数学变量；标题一致时核对作者，作者顺序变化需要至少两位作者一致且集合重合不低于 80%。改题版本须完整作者集合一致且摘要高度相似（至少 300 个规范化字符，相似度不低于 90%）。人工核实的改题关系也可在 `paper-identities.json` 用 arXiv 编号为键设置 `titleAliases`。查询来源包括：

- OpenReview 新旧两版 API 的已录用 venue 记录，以及其中 DBLP 的会议／期刊书目记录（排除 CoRR）。支持 COLM 等多层组织路径与 TMLR；标题搜索每次取前 100 条。多条录用记录保存在 `alternatives` 中，页面优先主会／期刊，再按年份选择较新的记录；Workshop 不会压过主会。
- 从匹配的书目记录或 arXiv Comments／Journal reference 中发现正式论文链接，读取 ACL Anthology、PMLR、CVF、NeurIPS 页面的引用元数据。`--deep` 还会主动检索 PMLR 的 ICML/AISTATS/COLT/UAI 目录，以及 ACL/EMNLP/NAACL/EACL/COLING、CVPR/ICCV/WACV、NeurIPS 的年会目录。默认覆盖论文年份前一年至后三年、且不晚于当前年份；候选标题或作者匹配只用于发现链接，仍需打开正式论文页核验。
- Crossref：先查正式 DOI；没有确认结果时按标题检索，并用 arXiv 的 Journal reference 辅助查找。原文明确给出的 DOI 与正式记录一致、且作者得到核对时，也支持正式标题和团体作者列表发生变化的情况；仅由标题搜索得到的 DOI 不启用这条规则。
- Semantic Scholar：提供 DOI 和结构化的会议／期刊信息，可用环境变量 `SEMANTIC_SCHOLAR_API_KEY` 鉴权。其论文年份可能是预印本年份，因此不用于补会议年份。
- arXiv Comments：仅采用明确的 `Accepted at/to/in/by ...` 声明，要求含支持的会议简称及四位年份，保留 Workshop 等限定语。该渠道属于作者声明，来源链接指向 arXiv；普通会议提及、投稿声明不算录用。

不会按本地简称模糊配对，也不会把 arXiv/CoRR 书目记录标为录用。OpenReview 主会与 Workshop 分开标注；其它书目或论文集来源无法可靠区分主会与 Workshop 时保留完整名称。缺乏身份关联证据或上述渠道尚未收录的论文仍可能遗漏。

`scripts/paper-publications-cache.json` 保存查询结果，`assets/papers/publications.json` 是网站读取的静态数据。已确认条目默认跳过，未确认条目每隔七天可重查；查询渠道版本更新或上次查询失败时可立即重查。遇到 403/429 或 JSON 接口返回 HTML 验证页时停止向相应接口继续请求，本轮仍可使用其它来源；Semantic Scholar 的批量错误也记入各篇查询记录。查询失败或未找到不会清空已有确认结果。`--refresh` 强制重查，`--limit 10` 限制本轮查询数量，`--offline` 仅应用缓存和人工更正。

成功的网络响应在 `.cache/paper-publications/` 缓存七天，该目录不提交；`--refresh` 会绕过该缓存。查询优先未确认且最久未检查的条目，便于用 `--limit` 分批处理。深度检索也会检查仅有 Workshop 的记录是否已有主会版本。`scripts/paper-publications-report.json` 列出未确认条目、候选记录和各来源的查询情况，区分 `unconfirmed`、`query_failed`、`missing_identity`；未确认不等于未录用。

核实改题关系或修正身份后，可只重查指定条目，不影响其它结果：`python scripts/update-paper-publications.py --paper 2410.05192 --paper 2502.09990`。`--paper` 可重复使用，也接受 `paper:<目录中的论文 ID>`；默认复用响应缓存，需要重新访问来源时再加 `--refresh`。已核对的改题关系在 `paper-identities.json` 的 `identitySources` 中保留来源链接。

人工更正在 `scripts/paper-publications.json` 中填写，以不带版本号的 arXiv 编号为键。格式示例（不是待录用状态）：

```json
{
  "2410.10762": {
    "label": "ICLR 2025 Oral",
    "kind": "conference",
    "url": "https://openreview.net/forum?id=z5uVAKwmjf"
  }
}
```

`kind` 支持 `conference`、`workshop`、`journal`、`proceedings`。`label` 写完整会议／期刊名称与年份，`url` 指向确认来源。把某个编号的值设为 `null` 可隐藏错误标签；人工设置优先于自动结果，`--refresh` 也不会覆盖它。编辑后运行 `python scripts/update-paper-publications.py --offline` 即可生效。改名或移动论文文件不影响已关联的信息。

没有可靠来源的论文不显示标签；这不代表未被录用。需要指定主显示记录或更正无法自动确认的关联时，仍可使用人工设置。

验证导出逻辑：`python -B -m unittest discover -s scripts -p "test_*.py"`

# 开源社区

```powershell
python scripts/export-projects.py
```

项目名单在 `scripts/projects.json`，目前是 `AnotherMe`、`best-osu-cheater`、`MarkdownBridge`。脚本默认通过 `gh` 从 GitHub 读取每个仓库的 README、描述、star 数和默认分支，导出到 `assets/projects/index.json`，所以主页显示的内容跟仓库一致，不依赖本地的 clone；GitHub 访问失败时才回退到同级的本地 clone（`--offline` 强制走本地）。`python scripts/publish.py --only community` 会同时刷新这里和 PR/issue。

开源社区和论文阅读不添加日期。

首页预览、开源社区分类和项目阅读页共用这份导出内容。列表提供摘要、README 全文搜索、排序和分页，点击项目进入带侧栏目录的完整 README；GitHub 链接独立显示。更新 README 后重新执行命令，随网站部署 JSON 即可；换电脑只需保持项目与本站仓库为同级目录。项目缺失时命令报错，保留上一份导出。

GitHub 地址从项目的 origin 读取，README 中的相对文档链接指向对应 GitHub 文件，相对图片使用 raw 地址（默认分支来自 origin/HEAD，缺省为 main）；原文保留不变。本地尚未发布的图片或链接目标需要在对应项目发布后才能在线访问。
