<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg">
  <img alt="CyberNova：名字以丝线浮线织在平纹底布上，上方一排孔位用 8 位 ASCII 编码同一个名字，像提花机的纹板" src="./assets/banner-light.svg" width="100%">
</picture>

<p>
  <a href="https://www.cbnv.me">个人主页与项目索引</a>&emsp;
  <a href="https://docs.cbnv.me/">统一文档站</a>&emsp;
  <a href="https://weftale.cbnv.me">Weftale&nbsp;织叙</a>
</p>

做一些边界清楚的工具与框架：Agent 管控与 LLM 网关、跑在自己 Cloudflare 账户里的服务、浏览器端的图形运行时，以及贴近硬件的系统工具。  
*Tools with clear boundaries, from agent gateways to browser GPUs.*

## 关注方向

- **Agent 与 LLM 基础设施**：工具调用的本机逐参审批、多协议模型转发、内容审查网关。
- **自托管在边缘**：用 Cloudflare Workers、D1、Durable Object 搭单租户服务，数据留在自己的账户里。
- **浏览器里的图形与运行时**：WebGPU / WebGL2 推理，WebAssembly 检索与转译。
- **贴近硬件与系统**：Linux 笔记本控制台、Android 守护进程、无第三方依赖的 Java 下载库。

多数仓库的 README 都会写明“能做到什么”和“明确不做什么”；各项目的文档统一发布在 [docs.cbnv.me](https://docs.cbnv.me/)。

## 精选项目

### [Weftale 织叙](https://github.com/CyberNova2333/weftale)

<sub>TypeScript，AGPL-3.0</sub>  
用 Cordis 管理插件的视觉小说（ADV）框架。同一套前端代码可以直接在浏览器里运行，也可以用 Tauri 2 打包成桌面或移动端应用；外部剧本在隔离的 Worker 与 Rust/WASM 模块中转译为中立的中间表示。  
[在线主页](https://weftale.cbnv.me)&emsp;[契约与架构规范](https://github.com/CyberNova2333/weftale-spec)&emsp;[扩展商店](https://shop.weftale.cbnv.me/)

### [LoomWard](https://github.com/CyberNova2333/loomward)

<sub>JavaScript，AGPL-3.0</sub>  
个人用的 Agent 管控平台，基于 Cordis 4 微内核。工具调用在本机逐个参数人工审批，可放进 Docker 沙箱或宿主原生模式执行；聚合第三方 MCP，带防泄漏护栏和人机决策台账，远程访问走 Cloudflare 上的 OAuth 2.1 中继。  
[只读控制台演示](https://loomward.cbnv.me)

### [CloudForge](https://github.com/CyberNova2333/cloudforge)

<sub>TypeScript，AGPL-3.0</sub>  
跑在自己 Cloudflare 账户里的单租户 Git 托管：Git HTTPS/LFS 仓库、堆叠 PR、容器 CI 和 AI 辅助代码审查。由 [choyiny/gitorange](https://github.com/choyiny/gitorange) 分叉演进而来。  
[项目主页](https://cloudforge.cbnv.me)

### [FrameFlow](https://github.com/CyberNova2333/frameflow)

<sub>JavaScript，AGPL-3.0</sub>  
面向浏览器的帧流工作流套件：GameFI 光流插帧与 GameSR 2× 超分。覆盖用 PyTorch 训练、蒸馏、导出，到零依赖的 WebGPU / WebGL2 双后端运行时。  
[项目主页](https://frameflow.cbnv.me)

### [Anabranch Core](https://github.com/CyberNova2333/anabranch-core)

<sub>Java，Apache-2.0</sub>  
面向 Java 8 与 Android minSdk 21 的多源分块下载库，核心无第三方依赖。支持镜像换源、有界重试、断点续传，调用方提供摘要时逐块校验；aria2 JNI 后端作为独立 artifact 提供。  
[策略回放演示](https://anabranch-core.cbnv.me)

### [mechrevo-linux-control](https://github.com/CyberNova2333/mechrevo-linux-control)

<sub>Rust，Apache-2.0</sub>  
机械革命耀世系列笔记本的 Linux 硬件控制套件：Tauri 2 + Vue 3 桌面控制台、Rust CLI 与系统服务，涵盖灯效、蓝牙水冷、EC 功耗与风扇调校，以及 NVIDIA 休眠修复。

## 技术经纬

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/draft-dark.svg">
  <img alt="项目与技术对照图。weftale：TypeScript、Rust、Cordis、Tauri 2、WebAssembly；loomward：JavaScript、Cordis、Cloudflare Workers；cloudforge：TypeScript、Cloudflare Workers；frameflow：JavaScript、Python、WebGPU / WebGL2；anabranch-core：Java、Android；mechrevo-linux-control：Rust、TypeScript、Tauri 2、Vue；modelbridge：JavaScript、Cloudflare Workers；aegiscore：JavaScript、Python、Cordis；pagehaven：JavaScript、WebAssembly；swipereaper：Rust、Android；astrbot-resource-monitor：Python；mumu-resukisu：C、Python、Android" src="./assets/draft-light.svg" width="640">
</picture>

像一张织物组织图：竖向的经线是编程语言，横向的纬线是框架、平台与运行时。分隔线以上是精选项目，标记只取自各公开仓库的 README、topics 与语言统计。

## 其余公开项目

<details>
<summary>另外 11 个自建公开仓库，按方向分组</summary>

**Agent 与 LLM**

- [modelbridge](https://github.com/CyberNova2333/modelbridge)：统一转发与转换 OpenAI、Anthropic、Gemini 等接口的 LLM 网关，可部署在 Cloudflare、EdgeOne 或 ESA；由 [WorkersAI2API](https://github.com/cmliussss2024/WorkersAI2API) 演进而来。
- [aegiscore](https://github.com/CyberNova2333/aegiscore)：基于 Cordis 的 LLM 内容审查网关，提供独立审查 API、OpenAI 兼容文本代理与流式扣留，规则与模型以进程外 Python 插件接入。

**Weftale 生态**

- [weftale-spec](https://github.com/CyberNova2333/weftale-spec)：独立的契约与架构规范，包含协议、JSON Schema、ADR、属性测试与跨仓黄金测试向量。
- [weftale-extension-shop](https://github.com/CyberNova2333/weftale-extension-shop)：Weftale 在线扩展商店。

**浏览器端阅读与模拟**

- [pagehaven](https://github.com/CyberNova2333/pagehaven)：纯静态部署的漫画书库与阅读器，用 SQLite Wasm 在浏览器里搜索台词并定位页码。
- [ppsspw](https://github.com/CyberNova2333/ppsspw)：基于 PPSSPP WebAssembly 的浏览器 PSP 模拟器，提供有界缓存的按需读取、触控与存档管理。
- [pvsspw](https://github.com/CyberNova2333/pvsspw)：浏览器 PS Vita 模拟器与对测工作台，运行前做浏览器能力探测。

**Android 与系统**

- [swipereaper](https://github.com/CyberNova2333/swipereaper)：面向 Magisk / KernelSU / APatch 的模块，在最近任务里划掉应用后由 Rust 守护进程将其停止，带前台、音频与核心组件保护和本机 WebUI。
- [mumu-resukisu](https://github.com/CyberNova2333/mumu-resukisu)：针对特定版本 MuMu Android 15 x86_64 模拟器的 ReSukiSU 镜像组装与单实例安装脚本，写入前核对原始镜像指纹并保留备份以便回退。

**文档与工具**

- [cybernova-docs](https://github.com/CyberNova2333/cybernova-docs)：按白名单聚合各项目已编译文档快照的静态入口，也就是 docs.cbnv.me 的来源。
- [astrbot-resource-monitor](https://github.com/CyberNova2333/astrbot-resource-monitor)：只读检查资源下载线路的 AstrBot 插件，核对 HTTP Range、MD5 与 TLS，并按确认窗口与去重规则发送通知。

</details>

## 交流

还在学习，请多指教。发现问题、有建议或想合作，欢迎在对应仓库提 Issue。
