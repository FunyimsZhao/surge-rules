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

**从旧版升级**：已有本地节点时，将新版新增的策略组并入本地 `[Proxy Group]`，再用新版 `[Rule]` 同步规则及顺序。保留个人的 `[Proxy]`、手动例外、自定义组和本地文件引用。如果订阅写在「默认代理」行，请保留原有的 `policy-path` 等参数。只刷新远程清单时，旧配置仍将海外 AI 域名归入原来的总组。启用厂商分组和 AI 的 IP 规则需要同步主配置。

**首次加载时无法访问 GitHub Raw**，可以在 Mac 上把整个仓库放进 Surge 的配置目录，保留 `Surge.conf` 与 `rules/` 的相对位置。仅在配置副本的 `[Rule]` 段内，将 `https://raw.githubusercontent.com/FunyimsZhao/surge-rules/main/` 全部替换为空，让它直接读取 `rules/…`。这个离线副本通过更新本地文件同步规则。

## 策略组图标

![21 款策略组图标，国内用定位针、海外用地球，独立服务使用各自的标志](docs/policy-icons.png)

已有本地配置时，只需从 [Surge.conf](Surge.conf) 将各组末尾的 `, icon-url=…` 复制到本地同名组，保存并重新载入配置。图标从本仓库的 [icons 目录](icons) 加载，设备首次获取时需要能访问 GitHub Raw。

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
| 7 | [海外通用域名](rules/domains/global.list)、[国内通用域名](rules/domains/cn.list)，包括 `.cn` | 默认代理 / 直连 |
| 8 | Surge 内建 `LAN`（不触发 DNS 解析）、[中国大陆 IPv4/IPv6 地址段](rules/ip/cn.list) | 直连 |
| 9 | 其余目标，或在 IP 匹配阶段本地 DNS 解析失败 | 默认代理 |

例如 `copilot.microsoft.com` 优先进入「Microsoft AI」，`login.partner.microsoftonline.cn` 进入「微软中国」，`login.microsoftonline.com` 进入「微软全球」。地区按域名或地址判断；同一主机下的不同账号或 URL 地区共用出口。跨境 CDN 和实际部署地与注册地址不一致时，可用手动域名例外指定出口。

## 海外 AI 厂商

各厂商组默认跟随「海外 AI」。想让 Codex 单独使用一个地区的节点，在「OpenAI」组选择该节点即可，同组的 ChatGPT 和 API 也会随之切换。厂商组共用海外 AI 图标。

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

维护时编辑 [rules/ai](rules/ai) 中对应的厂商域名文件，再运行 `python3 scripts/update_ai_rules.py` 重建旧版域名总表。运行 `python3 scripts/update_ai_rules.py --refresh-voice` 可同时刷新语音 IP 快照。Anthropic 入口按上面的官方文档人工复核。两份 IP 表都由本仓库托管，发布后设备按远程规则集的更新周期获取。

## 添加自己的规则

- **给服务分类**。已有独立组的服务，修改 [rules/services](rules/services) 对应文件。其余服务放在 [rules/domains](rules/domains) 对应类别和地区的清单。例如给海外视频增加一个服务，可在 `video-global.list` 添加 `DOMAIN-SUFFIX,example.com`。这会匹配域名本身及其子域名。只匹配一个主机时用 `DOMAIN,video.example.com`。
- **指定特例**。把域名、`IP-CIDR` 或 `IP-CIDR6` 加入 [rules/custom](rules/custom) 的直连或代理表，每行一条，策略由主配置统一指定。手动 IP 例外使用 `no-resolve`，适用于 IP 直连或已知目标地址。需要对域名稳定生效时，直接写域名。
- **刷新大陆 IP 清单**。在仓库根目录运行 `python3 scripts/update_cn_ip.py`，检查 `git diff` 后提交。已有 APNIC 报告时也可运行 `python3 scripts/update_cn_ip.py --input /path/to/delegated-apnic-latest`。这份表包含 APNIC 报告里地区为 CN 且状态为 allocated 或 assigned 的 IPv4/IPv6 段，反映地址登记信息；手动例外请写入 custom 目录。[APNIC 数据使用说明](https://ftp.apnic.net/stats/apnic/README.TXT)
- **同步**。将修改推送到 `main` 后，Surge 会按默认周期（24 小时）更新远程规则集，也可以在 Surge 的外部资源页面手动更新。修改已有列表无需重新导入；新增列表或改变优先级时，同步修改本地配置的 `[Rule]`。[Surge 规则集文档](https://manual.nssurge.com/rules/ruleset.html)

## 在 Mac 上验证

在仓库根目录运行下面的离线检查。启用配置后，可用后两条命令检查实际命中的规则、策略组和出口，也可以在 Surge 请求记录中查看。预期 `chatgpt.com` 命中「OpenAI」，`www.taobao.com` 命中「国内购物」。

```sh
/Applications/Surge.app/Contents/Applications/surge-cli -c "$PWD/Surge.conf"
/Applications/Surge.app/Contents/Applications/surge-cli rule explain chatgpt.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain www.taobao.com
```

分类参考 [Rabbit-Spec Surge-EN](https://raw.githubusercontent.com/Rabbit-Spec/Surge/Master/Conf/Spec/Surge-EN.conf) 和 [Surge-Developer](https://raw.githubusercontent.com/Rabbit-Spec/Surge/Master/Conf/Spec/Surge-Developer.conf)。外部清单采用 [Blankwonder 的 cn.list](https://raw.githubusercontent.com/Blankwonder/surge-list/master/cn.list) 所示的无策略写法。其他资料见 [Surge 策略引入文档](https://manual.nssurge.com/policy-groups/policy-including.html) 和 [Telegram 官方地址段](https://core.telegram.org/resources/cidr.txt)。
