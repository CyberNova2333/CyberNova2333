# CyberNova2333 个人主页工作约定

> 本仓库是 GitHub 个人主页 `CyberNova2333/CyberNova2333` 的公开展示源：README、手工 SVG 资源、动态项目卡片与贡献蛇工作流。所有内容均为公开信息。

## 命令与产物

- `python3 scripts/update_cards.py`：读取公开 GitHub API，重写 `assets/cards/<repo>-{light,dark}.svg`；可用 `GITHUB_TOKEN` 提高额度，脚本不写入令牌。
- `python3 scripts/build_assets.py --preview-out <path>`：生成 `assets/banner-*.svg`、`assets/draft-*.svg` 与本地预览页。
- `.github/workflows/update-cards.yml`：每 6 小时或手动刷新项目卡片，文件有变化才提交。
- `.github/workflows/snake.yml`：每日或手动把贡献蛇 SVG 发布到 `output` 分支；`output` 为生成产物分支。
- `workers/profile-cron/`：Cloudflare Worker Cron 定时器（UTC 每 6 小时与每日），通过 `workflow_dispatch` 触发上述两个工作流；本地运行 `npm test` / `npm run deploy:dry`，`GITHUB_TOKEN` 仅通过 `wrangler secret put` 配置。
- `assets/cards/` 与 `output` 分支不手工修改；版式或数据口径变化改脚本后重新生成。
- `README.md` 为简体中文主页，`README.en.md` 为英文主页；调整版式、链接或数据卡片时同步两份，并保留语言切换行。英文卡片由 `scripts/update_cards.py` 生成 `-en-` 资源。

## 设计约束

- 配色与字体以 docs.cbnv.me 各 VitePress 文档站的共享 `--adv-docs-*` 令牌为准，浅色与深色各自取色。
- 不引入会跟踪访客或读取非公开数据的第三方图片服务；仅允许公开只读的 GitHub 数据与样式参数。
- 对外内容只使用公开信息：不写私有仓库名、真实身份信息、内部端点、凭据或超出公开范围的表述；项目入口只链接公开 GitHub 或已上线站点。

## 提交、署名与签名

- 直接提交到 `main`；一个主题一条提交，使用 Conventional Commits：`type(scope): 中文描述`，类型限 `feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert` `data`，标题不超过 100 字符。
- 提交正文写清“原因与影响”“实际验证”“文档”三项；实际验证只写真实运行的命令与结果。
- 作者为仓库主本人并使用 GitHub noreply 身份；每次提交必须 SSH 签名，禁止未签名提交，禁止改动既有提交作者。
- Agent 仅在实际参与时以尾注署名，使用登记通用名 `Co-authored-by: Claude <noreply@anthropic.com>`（新 Agent 首次贡献时登记），不写模型档位或版本。
- 不绕过仓库钩子（禁止 `--no-verify` 或修改 `core.hooksPath`）；`[skip-hooks]` 仅限自动生成且经人工核对的维护提交。
- 新克隆接入守卫：`python3 tools/repo_maintenance_guard.py install`，再用 `python3 tools/repo_maintenance_guard.py status` 核对；提交模板为 `.gitmessage.txt`。
