# Profile Cron Worker

用 Cloudflare Workers Cron Triggers 定时调用 GitHub Actions 的 `workflow_dispatch` 接口，替代精度不稳定的 Actions `schedule` 定时器。

## 触发计划（UTC）

| Cron | 触发的工作流 |
| :--- | :--- |
| `0 */6 * * *` | `.github/workflows/update-cards.yml` |
| `0 3 * * *` | `.github/workflows/snake.yml` |

## 配置

- Worker：`cybernova-profile-cron`，仅包含 `scheduled` 处理器，无 HTTP 路由（`workers_dev: false`）。
- 必需 Secret：`GITHUB_TOKEN`。
  - 推荐创建 **fine-grained PAT**，仅授权 `CyberNova2333/CyberNova2333` 仓库并授予仓库权限 **Actions: Read and write**（`Metadata: Read` 由 GitHub 自动附带，无需 Contents 等其他权限）。
  - 使用 `wrangler secret put GITHUB_TOKEN` 写入，令牌不会保存到仓库或配置文件中。
- 非密配置位于 `wrangler.toml` 的 `vars`：`GITHUB_REPOSITORY`、`GITHUB_REF`。

## 本地验证

```bash
cd workers/profile-cron
npm test              # Node 内置测试，覆盖 Cron 映射、请求格式与错误处理
npm run check         # node --check 语法检查
npm run deploy:dry    # Wrangler dry-run 打包检查
```

如需在本地用真实请求调试：

```bash
cp .dev.vars.example .dev.vars   # 填入本地测试用 GITHUB_TOKEN，勿提交
npm run dev                      # wrangler dev --test-scheduled
curl "http://127.0.0.1:8787/cdn-cgi/local/scheduled?cron=0+*/6+*+*+*"
```

## 部署与更新 Secret

```bash
cd workers/profile-cron
wrangler deploy
wrangler secret put GITHUB_TOKEN
```

部署后可在 Cloudflare 控制台或 `wrangler deployments list` 查看 Cron 触发器；运行日志可通过 `wrangler tail` 查看。修改触发时间表时同步更新 `wrangler.toml` 的 `crons` 与 `src/index.js` 的 `WORKFLOWS_BY_CRON`。
