# Surge 6 自用分流规则

中国大陆常用网站直连，海外网站使用「默认代理」。可以给 Netflix、Telegram、海外 AI 等服务分别指定节点。原生支持自建 VLESS，节点信息保存在设备上，所有远程规则清单均由本仓库托管。

## 安装

1. 下载 [Surge.conf](https://raw.githubusercontent.com/FunyimsZhao/surge-rules/main/Surge.conf)，以 **本地可编辑配置** 导入 Surge 6。保留原配置以便切换。规则集首次加载时，设备需要能访问 GitHub Raw。
2. 在这份本地配置中添加节点。自建 VLESS 可在 Surge Mac **6.12.0+** 或 iOS **6.0.0+** 的代理编辑器导入 `vless://` 链接；已有节点参数也可以手填。操作步骤及 REALITY、WebSocket、gRPC 示例见[自建 VLESS 接入指南](docs/vless.md)。有 Surge 格式订阅时，可在本地给「默认代理」所在行追加下方参数，同时使用订阅及本地节点。
3. 在策略组「默认代理」中选中一个可用节点，再切换到**规则模式**。首次选择前，「默认代理」指向 `REJECT`，海外请求会被拒绝。

```ini
, policy-path=你的私有订阅地址
```

各分类组均可选择 `DIRECT`（直连）、`REJECT`（拒绝）、「默认代理」或具体节点。把香港、美国等节点加到本机 `[Proxy]`，或通过「默认代理」的 `policy-path` 引入后，分类组会列出这些节点。例如让 Apple 全球跟随「默认代理」，给海外 AI 单独选择美国节点，给 YouTube 单独选择香港节点。之后切换「默认代理」时，单独指定节点的组会继续使用各自的节点。

**从旧版升级**　保留个人的 `[Proxy]`、手动例外、自定义组、本地引用和「默认代理」上的 `policy-path`。合并新版 `[General]`、`[Proxy Group]` 的参数和新增组，按新版 `[Rule]` 同步引用和顺序。只刷新外部资源时，旧配置仍可读取 [AI 合并表](rules/domains/ai-global.list) 和 [海外通用合并表](rules/domains/global.list)，不会自动出现新分组。

**本机预览**　在 Mac 的仓库根目录运行 `python3 scripts/build_local.py`，导入生成的 `Surge-Preview.local.conf`。这份副本把 39 份规则集内嵌为快照，适合发布前检查或无法访问 GitHub Raw 时使用。它不自动下载规则，不含节点，图标使用本机文件 URL，显示取决于客户端的文件访问权限。再次生成可指定新文件名，例如 `python3 scripts/build_local.py Review.local.conf`，不会覆盖已有配置。副本含本机路径，请勿分享。

## 策略组和图标

![34 个策略组按常用、AI 厂商、影音、社交支付、开发与系统分类，每组有独立图标](docs/policy-icons.png)

Surge Mac 6.10+ 在状态栏按 `category` 折叠子菜单，iOS 通过分类切换。分类只影响显示，出口由各组的选择决定。[Surge 策略组参数](https://manual.nssurge.com/policy-groups/parameters.html)

- **常用**集中放置默认代理和国内外 AI、视频、购物、游戏。切换上级组时，只有选择跟随该组的服务会一起切换。
- **开发与系统**中，GitHub 默认跟随「海外开发」，可为仓库、Raw 和 GHCR 单独选节点。Google 共享登录与通用 API 使用「Google」。Gemini、YouTube 和 GitHub Copilot 仍优先走各自专用组。
- **社交支付**中，Telegram 和 PayPal 默认仍走「默认代理」，也可分别选择跟随「海外社交」和「海外购物」。

仅更新菜单和图标时，将 [Surge.conf](Surge.conf) 中同名组的 `category` 和 `icon-url` 参数复制到本机并重新载入。图标由 [icons](icons) 托管。运行 `swift scripts/render_icons.swift` 可在 Mac 上重绘 9 个 AI 厂商和 4 个新增组的图标，再从配置及全部 PNG 生成预览图。

## 安全边界

- 公开模板保留空的 `[Proxy]`。节点、订阅、内网域名和私有 IP 例外应放在设备上的本地配置。`rules/custom/` 下的两个文件会随仓库公开。Git 忽略 `*.local.conf` 和 `*.local.list`，已跟踪的文件仍会被提交。
- 个人设备默认关闭 Wi-Fi 和热点代理共享，保留 DoH 证书校验。Surge 的加密 DNS 上游为阿里和腾讯，系统 DNS 仍可用于连通性检测和解析 DoH 服务器域名。未命中域名规则时，匹配大陆 IP 可能触发本地解析。[Surge 通用选项](https://manual.nssurge.com/profile/general.html)
- 节点不支持 UDP 转发时显式拒绝该 UDP 请求，避免自动直连。手动选中 `DIRECT` 会直接访问目标。`ipv6-vif = auto` 仅在本地网络支持 IPv6 时接管对应地址，不会开启全部域名的 AAAA 查询。
- 远程清单跟随本仓库 `main`，发布会影响自动更新的设备。需要固定审核过的规则时，使用本机快照。导入前请保留原配置。

## 匹配顺序

Surge 从上到下采用第一条命中的规则。下表列出首次使用时的出口。

| 顺序 | 匹配内容 | 默认出口 |
| --- | --- | --- |
| 1 | 手动例外，先读 [proxy.list](rules/custom/proxy.list)，再读 [direct.list](rules/custom/direct.list) | 默认代理 / 直连 |
| 2 | 国内 AI、海外 AI 厂商域名及已知服务 IP | 国内 AI 直连，海外厂商跟随「海外 AI」 |
| 3 | 哔哩哔哩大陆站；YouTube、Netflix、Disney+、TikTok | 前者跟随国内视频，其余分别跟随海外视频 |
| 4 | Spotify、Telegram（含客户端直连数据中心 IP）、PayPal 国际站 | 各有独立策略组，跟随默认代理 |
| 5 | 游戏、Apple、微软的国内和全球服务端点 | 国内组直连，全球组走默认代理 |
| 6 | 其他国内与海外视频，以及国内与海外购物 | 国内直连，海外走默认代理 |
| 7 | [GitHub](rules/services/github.list)、[海外开发](rules/domains/dev-global.list)、[Google](rules/services/google.list)、[海外社交](rules/domains/social-global.list)、[其他海外域名](rules/domains/other-global.list)，然后是[国内通用域名](rules/domains/cn.list)，包括 `.cn` | GitHub 跟随海外开发，海外最终跟随默认代理，国内直连 |
| 8 | Surge 内建 `LAN`（不触发 DNS 解析）、[中国大陆 IPv4/IPv6 地址段](rules/ip/cn.list) | 直连 |
| 9 | 其余目标，或在 IP 匹配阶段本地 DNS 解析失败 | 默认代理 |

例如 `copilot.microsoft.com` 优先进入「Microsoft AI」，`login.partner.microsoftonline.cn` 进入「微软中国」，`login.microsoftonline.com` 进入「微软全球」。地区按域名或地址判断；同一主机下的不同账号或 URL 地区共用出口。跨境 CDN 和实际部署地与注册地址不一致时，可用手动域名例外指定出口。

## 海外 AI 厂商

各厂商组默认跟随「海外 AI」。在「OpenAI」组指定一个节点，Codex、ChatGPT 和 OpenAI API 会一起切换。

| 策略组 | 收录服务 |
| --- | --- |
| [OpenAI](rules/ai/openai.list) | ChatGPT、Sora、Codex 登录、模型连接与桌面更新、实时语音信令、OpenAI API |
| [Google AI](rules/ai/google.list) | Gemini、AI Studio、NotebookLM、Antigravity 网页、编程接口及客户端更新检查 |
| [Anthropic](rules/ai/anthropic.list) | Claude、Claude Code、Claude API |
| [Microsoft AI](rules/ai/microsoft.list) | Microsoft Copilot 和 GitHub Copilot |
| [Meta AI](rules/ai/meta.list) | [Muse 个人智能体](https://muse.ai/) 和 Meta AI 独立站 |
| [Perplexity](rules/ai/perplexity.list) | Perplexity、API、Comet 的 Perplexity 入口 |
| [Mistral AI](rules/ai/mistral.list) | Vibe 和 Mistral API |
| [SpaceX AI](rules/ai/spacex.list) | Grok、Grok Build（Cursor）、编程智能体及云端工作区 |
| [Quora AI](rules/ai/quora.list) | Poe 和平台内的机器人 |

**域名边界**　[Codex 模型流](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) 使用 `chatgpt.com`，由 OpenAI 主域规则覆盖。[Antigravity](https://antigravity.google/docs/enterprise/)、[GitHub Copilot](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference) 和 [Cursor](https://cursor.com/docs/enterprise/network-configuration) 按各自服务端点匹配。Google 通用登录和存储、GitHub 共享 API、WhatsApp 及智能体打开的外部网站继续按目标站点分流。仅凭域名无法区分同一主机上的不同 URL 或识别发起请求的智能体。

**IP 范围**　[ChatGPT Voice](rules/ip/openai-voice.list) 使用 [OpenAI 公布的语音目标 IP](https://openai.com/chatgpt-voice.json)，[Claude API](rules/ip/anthropic.list) 使用 [Anthropic 公布的 IPv4 和 IPv6 入口](https://platform.claude.com/docs/en/api/ip-addresses)。规则设有 `no-resolve`，可匹配直接连接的 IP，不为检查这些地址额外触发 DNS。语音优先使用 UDP 3478，请给 OpenAI 组选择支持 UDP 转发的节点。爬虫、Webhook、云端智能体的出站 IP 和共享 CDN 整段均未纳入。

维护时编辑 [rules/ai](rules/ai) 中对应的厂商域名文件，再运行 `python3 scripts/update_domains.py` 重建两份旧版合并表。AI 部分只读取主配置明确引用的公开厂商文件。运行 `python3 scripts/update_ai_rules.py --refresh-voice` 刷新语音 IP 快照。Anthropic 仅核对官方文档中的入站地址，Telegram 仅采用[官方 CIDR 清单](https://core.telegram.org/resources/cidr.txt)。

## 添加自己的规则

- **给服务分类**。已有独立组的服务，修改 [rules/services](rules/services) 对应文件。其余服务放在 [rules/domains](rules/domains) 对应类别和地区的清单。例如在 `video-global.list` 添加 `DOMAIN-SUFFIX,example.com` 会匹配域名本身及其子域名。只匹配一个主机时用 `DOMAIN,video.example.com`。修改海外通用分类后运行 `python3 scripts/update_domains.py`，避免直接编辑生成的 `global.list` 和 `ai-global.list`。
- **指定特例**。把域名、`IP-CIDR` 或 `IP-CIDR6` 加入 [rules/custom](rules/custom) 的直连或代理表，每行一条，策略由主配置统一指定。手动 IP 例外使用 `no-resolve`，适用于 IP 直连或已知目标地址。需要对域名稳定生效时，直接写域名。
- **刷新大陆 IP 清单**。在仓库根目录运行 `python3 scripts/update_cn_ip.py`，检查 `git diff` 后提交。已有 APNIC 报告时也可运行 `python3 scripts/update_cn_ip.py --input /path/to/delegated-apnic-latest`。这份表包含 APNIC 报告里地区为 CN 且状态为 allocated 或 assigned 的 IPv4/IPv6 段，反映地址登记信息；手动例外请写入 custom 目录。[APNIC 数据使用说明](https://ftp.apnic.net/stats/apnic/README.TXT)
- **同步**。将修改推送到 `main` 后，Surge 会按默认周期（24 小时）更新远程规则集，也可以在 Surge 的外部资源页面手动更新。修改已有列表无需重新导入；新增列表或改变优先级时，同步修改本地配置的 `[Rule]`。[Surge 规则集文档](https://manual.nssurge.com/rules/ruleset.html)

## 在 Mac 上验证

在仓库根目录运行以下离线检查。Python 测试覆盖公开资源、图标、策略引用、域名优先级、IP 重叠和更新异常。Surge CLI 检查配置语法。

```sh
python3 -m unittest discover -s scripts -v
python3 scripts/update_domains.py --check
/Applications/Surge.app/Contents/Applications/surge-cli -c "$PWD/Surge.conf"
```

在线核对上游可运行 `python3 scripts/update_cn_ip.py --check` 和 `python3 scripts/update_ai_rules.py --refresh-voice --check`。脚本拒绝重定向、超大输入、快照日期倒退，以及地址段数量减半以下或超过两倍的变化。APNIC 还会核对分类汇总和总记录数。出现异常时先人工核对来源和差异。

启用对应配置后，再查看当前运行实例的实际命中和出口。预期依次进入 OpenAI、国内购物、Microsoft AI、GitHub。

```sh
/Applications/Surge.app/Contents/Applications/surge-cli rule explain chatgpt.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain www.taobao.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain copilot-proxy.githubusercontent.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain api.github.com
```

分类参考 [Rabbit-Spec Surge-EN](https://raw.githubusercontent.com/Rabbit-Spec/Surge/Master/Conf/Spec/Surge-EN.conf) 和 [Surge-Developer](https://raw.githubusercontent.com/Rabbit-Spec/Surge/Master/Conf/Spec/Surge-Developer.conf)。外部清单采用 [Blankwonder 的 cn.list](https://raw.githubusercontent.com/Blankwonder/surge-list/master/cn.list) 所示的无策略写法。其他资料见 [Surge 策略引入文档](https://manual.nssurge.com/policy-groups/policy-including.html) 和 [Telegram 官方地址段](https://core.telegram.org/resources/cidr.txt)。
