# Surge 6 自用分流规则

日常分流保留国内常用网站直连，海外 AI 单独选择代理。需要覆盖未知地址、浏览器或共享服务时，可以使用严格配置。节点信息保存在设备上，所有远程规则清单均由本仓库托管。

## 海外 AI 防直连

| 配置 | 保护范围 | 代价与限制 |
| --- | --- | --- |
| [Surge-AI-Strict.conf](Surge-AI-Strict.conf) | 严格模式。所有进入规则引擎的应用连接只能交给选定节点或被拒绝，无需域名或 IP 清单。已知 LAN 目标拒绝，其余统一走「AI (Global)」 | 其他网站也走该节点，失效时一并不可用。局域网和部分设备互联功能可能受影响 |
| [Surge.conf](Surge.conf) | 日常模式。匹配海外 AI 的域名、可见 SNI / HTTP Host、已知 IP 和指定 Mac 进程优先于自定义直连和国内规则 | 保留国内直连。未命中、资源未就绪、共享服务或隐藏域名可能走其他规则 |

**严格模式使用方法**　将严格配置单独导入本地，在 `[Proxy]` 添加已核实出口的可信远程代理。启用规则模式，在「AI (Global)」指定该节点。Mac 开启增强模式和系统代理，iOS 保持 VPN 连接。首次未选择时会拒绝连接，请先保留原配置。不要添加直连别名、可直连的代理链或改写分流的模块。切换配置后重启现有 AI 客户端或浏览器，避免复用旧连接。

两份模板的「AI (Global)」都使用手动选择，首项为 `REJECT`，只引入本机 `[Proxy]` 的节点。选中节点在列表中消失时回到第一项，节点仍在但不可用时请求失败。日常版厂商组的第一项是「AI (Global)」，厂商单独选择的节点消失时会回到该组。需要停用某个厂商时直接将该组改为 `REJECT`。单独指定的厂商节点不会随总组切换。[手动选择规则](https://manual.nssurge.com/policy-groups/select.html) · [节点引入方式](https://manual.nssurge.com/policy-groups/policy-including.html)

严格版使用 Cloudflare DoH，启用随规则出站、接管 53 端口 DNS 和 iOS 的 `include-all-networks`。代理服务器优先用 IP 并保留正确的 TLS SNI 和证书校验。若服务器填域名，请在本地 `[Host]` 映射其 IP，否则解析代理自身可能使 DoH 回退直连。系统连通性检测等流量与应用连接不同。[加密 DNS 的循环解析限制](https://manual.nssurge.com/dns/encrypted-dns.html)

**保护边界**　Surge 关闭、切成直连模式、应用绕过接管或节点本身从中国大陆出网时，配置无法保障出口。代理也无法隐藏账号历史、时区、定位权限或用户主动提供的地区信息。[OpenAI 隐私政策](https://openai.com/policies/privacy-policy/)

## 安装日常分流配置

1. 下载 [Surge.conf](https://raw.githubusercontent.com/FunyimsZhao/surge-rules/main/Surge.conf)，以 **本地可编辑配置** 导入 Surge 6。保留原配置以便切换。规则集首次加载时，设备需要能访问 GitHub Raw。
2. 在这份本地配置中添加节点。自建 VLESS 可在 Surge Mac **6.12.0+** 或 iOS **6.0.0+** 的代理编辑器导入 `vless://` 链接；已有节点参数也可以手填。操作步骤及 REALITY、WebSocket、gRPC 示例见[自建 VLESS 接入指南](docs/vless.md)。有 Surge 格式订阅时，可在本地给「Default Proxy」所在行追加下方参数，同时使用订阅及本地节点。
3. 在「Default Proxy」和「AI (Global)」分别选节点。只给「Default Proxy」添加的订阅不会进入「AI (Global)」或「Apple Intelligence」。
4. 在「Dev & Platforms → Apple Intelligence」直接从已有节点中选择一个支持 UDP 的海外节点，再启用规则模式。这三组首次选择前均为 `REJECT`，节点沿用原名。

```ini
, policy-path=你的私有订阅地址
```

除「Apple Intelligence」、「AI (Global)」和各海外 AI 厂商外，其他分类组可选择 `DIRECT`（直连）、`REJECT`（拒绝）、「Default Proxy」或具体节点。例如让「Apple (Global)」跟随「Default Proxy」，给 YouTube 单独指定节点。之后切换「Default Proxy」时，单独指定节点的组会继续使用各自的节点。

**从旧配置升级**　保留个人的 `[Proxy]`、本地引用、自定义组和订阅参数。同步 `[Proxy Group]` 和 `[Rule]`，包括最前面的六条 Apple 智能规则，手动例外放在海外 AI 保护规则之后。原来的「默认代理」和「海外 AI」分别对应 `Default Proxy` 和 `AI (Global)`，请同步自定义规则和 `include-other-group` 中的组名。仅刷新远程清单无法新增组或更新内联规则。

**本机预览**　在 Mac 的仓库根目录选择下列命令生成日常版快照。导入对应文件即可切换组名语言。两种语言共用 39 份内嵌规则集，不自动下载规则，不含节点。图标使用本机文件 URL，显示取决于客户端的文件访问权限。再次生成可指定新文件名，例如 `python3 scripts/build_local.py Review.local.conf`，不会覆盖已有配置。副本含本机路径，请勿分享。

| 组名语言 | 生成命令 | 本地文件 |
| --- | --- | --- |
| 英文（默认） | `python3 scripts/build_local.py` | `Surge-Preview.local.conf` |
| 中文 | `python3 scripts/build_local.py --lang zh` | `Surge-Preview-ZH.local.conf` |

## Apple 分流

| 策略组 | 匹配范围 | 默认选择 |
| --- | --- | --- |
| Apple (CN) | [中国大陆官网和 iCloud](rules/services/apple-cn.list) | 直连 |
| Apple (Global) | [`apple.com`、`apple.news` 及全球商店、账户、iCloud、媒体等](rules/services/apple-global.list) | Default Proxy |
| Apple Intelligence | Siri、听写、搜索、私有云计算和智能扩展的[六条主机规则](docs/apple-services-lab.md) | `REJECT`，需从本机 `[Proxy]` 独立手选 |

「Apple Intelligence」首项为 `REJECT`，并[自动列出本机 `[Proxy]` 的代理](https://manual.nssurge.com/policy-groups/policy-including.html)，不按节点名称或地区筛选，也不提供直连或其他策略组。首次未选、本机 `[Proxy]` 为空或原节点从列表消失时，Surge [会回到 `REJECT`](https://manual.nssurge.com/policy-groups/select.html)，避免空组自动回退直连或误走列表首项；未选节点前 Siri 与聚焦联网建议也会被拒绝。分流无法改变系统提供的 Apple 智能版本。详见[升级与验证方法](docs/apple-services-lab.md)。

## 策略组和图标

![35 个策略组的英文名称与图标，按 General、AI Providers、Media、Social & Payments 和 Dev & Platforms 分类](docs/policy-icons.png)

Surge Mac 6.10+ 在状态栏按 `category` 折叠子菜单，iOS 通过分类切换。分类只影响显示，出口由各组的选择决定。[Surge 策略组参数](https://manual.nssurge.com/policy-groups/parameters.html)

组名中的 `(CN)` 表示中国大陆服务，`(Global)` 表示海外或国际版服务。后缀描述匹配范围，实际出口取决于所选节点。

- **General** 收录 `Default Proxy` 以及 AI、视频、购物、游戏的地区组。
- **AI Providers** 收录 9 个海外 AI 厂商组，默认跟随 `AI (Global)`。
- **Media** 收录 `Bilibili (CN)`、YouTube、Netflix、Disney+、TikTok、Spotify。
- **Dev & Platforms** 中，GitHub 默认跟随 `Dev Tools (Global)`，可为仓库、Raw 和 GHCR 单独选节点。Google 共享登录与通用 API 使用 Google 组。Gemini、YouTube 和 GitHub Copilot 仍优先走各自专用组。
- **Social & Payments** 中，Telegram 和 PayPal 默认走 `Default Proxy`，也可分别选择跟随 `Social (Global)` 和 `Shopping (Global)`。

仅更新菜单和图标时，将 [Surge.conf](Surge.conf) 中同名组的 `category` 和 `icon-url` 参数复制到本机并重新载入。图标由 [icons](icons) 托管。运行 `swift scripts/render_icons.swift` 可在 Mac 上重绘 9 个 AI 厂商和另外 5 个组的图标，再从配置及全部 PNG 生成预览图。

## 安全边界

- 公开模板保留空的 `[Proxy]`。节点、订阅、内网域名和私有 IP 例外应放在设备上的本地配置。`rules/custom/` 下的两个文件会随仓库公开。Git 忽略 `*.local.conf` 和 `*.local.list`，已跟踪的文件仍会被提交。
- 个人设备默认关闭 Wi-Fi 和热点代理共享，保留 DoH 证书校验。两份配置都关闭增强模式的 ICMP 直转，可能影响 ping。日常版的加密 DNS 上游为阿里和腾讯，系统 DNS 仍可用于连通性检测和解析 DoH 服务器域名。未命中域名规则时，匹配大陆 IP 可能触发本地解析。[Surge 通用选项](https://manual.nssurge.com/profile/general.html)
- 节点不支持 UDP 转发时显式拒绝该 UDP 请求，避免自动直连。手动选中 `DIRECT` 会直接访问目标。`ipv6-vif = auto` 仅在本地网络支持 IPv6 时接管对应地址，不会开启全部域名的 AAAA 查询。
- 远程清单跟随本仓库 `main`，发布会影响自动更新的设备。需要固定审核过的规则时，使用本机快照。导入前请保留原配置。

## 匹配顺序

Surge 从上到下采用第一条命中的规则。下表列出首次使用时的出口。

| 顺序 | 匹配内容 | 默认出口 |
| --- | --- | --- |
| 1a | Apple 智能的六条内联域名规则 | Apple Intelligence 单独选定的海外节点，未选节点时拒绝 |
| 1b | 海外 AI 厂商域名、已知 IP、指定 Mac 应用及 CLI | 厂商组跟随「AI (Global)」，未选节点时拒绝 |
| 2 | 手动例外，先读 [proxy.list](rules/custom/proxy.list)，再读 [direct.list](rules/custom/direct.list)，然后匹配 AI (CN) | Default Proxy / 直连，AI (CN) 默认直连 |
| 3 | Bilibili (CN)、YouTube、Netflix、Disney+、TikTok | 前者跟随 Video (CN)，其余跟随 Video (Global) |
| 4 | Spotify、Telegram（含客户端直接连接的数据中心 IP）、PayPal 国际站 | 各有独立策略组，跟随 Default Proxy |
| 5 | 游戏、Apple、微软的国内和全球服务端点 | 国内组直连，全球组走 Default Proxy |
| 6 | 其他国内与海外视频，以及国内与海外购物 | 国内直连，海外走 Default Proxy |
| 7 | [GitHub](rules/services/github.list)、[Dev Tools (Global)](rules/domains/dev-global.list)、[Google](rules/services/google.list)、[Social (Global)](rules/domains/social-global.list)、[其他海外域名](rules/domains/other-global.list)，然后是[国内通用域名](rules/domains/cn.list)，包括 `.cn` | GitHub 跟随 Dev Tools (Global)，海外最终跟随 Default Proxy，国内直连 |
| 8 | Surge 内建 `LAN`（不触发 DNS 解析）、[中国大陆 IPv4/IPv6 地址段](rules/ip/cn.list) | 直连 |
| 9 | 其余目标，或在 IP 匹配阶段本地 DNS 解析失败 | Default Proxy |

例如 `copilot.microsoft.com` 优先进入「Microsoft AI」，`login.partner.microsoftonline.cn` 进入「Microsoft (CN)」，`login.microsoftonline.com` 进入「Microsoft (Global)」。地区按域名或地址判断；同一主机下的不同账号或 URL 地区共用出口。跨境 CDN 和实际部署地与注册地址不一致时，可用手动域名例外指定出口。

## 海外 AI 厂商

各厂商组默认跟随「AI (Global)」。在「OpenAI」组指定一个节点，Codex、ChatGPT 和 OpenAI API 会一起切换。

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

**按域名匹配**　[Codex 模型流](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) 使用 `chatgpt.com`。[Microsoft Copilot](https://learn.microsoft.com/en-us/copilot/plan/microsoft-copilot-requirements) 的 `copilot.cloud.microsoft` 和 [GitHub Copilot 的 WebSocket 主机](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference) 走 Microsoft AI。[Antigravity 企业版](https://antigravity.google/docs/enterprise/) 使用的六个 Discovery Engine 主机走 Google AI，其他应用访问相同主机也会命中。[Grok Build](https://docs.grok.com/build/agents-window/enterprise/network-configuration) 的文件同步和远程开发组件按具体主机匹配，其他 S3 和 Azure 存储主机沿用原分流。

**按进程匹配**　Mac 还按 [Surge.conf](Surge.conf) 中的应用包路径或独立 CLI 文件名匹配，命中时共享登录、外部站点等请求也会走相应组。若应用安装在其他目录，请相应调整路径。iOS、普通浏览器、由系统代发的请求及以通用解释器运行的工具无法依靠这些进程规则兜底。[Surge 进程规则](https://manual.nssurge.com/rules/process.html)

**IP 范围**　[ChatGPT Voice](rules/ip/openai-voice.list) 使用 [OpenAI 公布的语音目标 IP](https://openai.com/chatgpt-voice.json)，[Claude API](rules/ip/anthropic.list) 使用 [Anthropic 公布的 IPv4 和 IPv6 入口](https://platform.claude.com/docs/en/api/ip-addresses)。规则设有 `no-resolve`，可匹配直接连接的 IP，不为检查这些地址额外触发 DNS。语音优先使用 UDP 3478，请给 OpenAI 组选择支持 UDP 转发的节点。爬虫、Webhook、云端智能体的出站 IP 和共享 CDN 整段均未纳入。

维护时编辑 [rules/ai](rules/ai) 中对应的厂商域名文件，再运行 `python3 scripts/update_domains.py` 重建两份旧版合并表。AI 部分只读取主配置明确引用的公开厂商文件。运行 `python3 scripts/update_ai_rules.py --refresh-voice` 刷新语音 IP 快照。Anthropic 仅核对官方文档中的入站地址，Telegram 仅采用[官方 CIDR 清单](https://core.telegram.org/resources/cidr.txt)。

## 添加自己的规则

仓库清单支持 `DOMAIN`、`DOMAIN-SUFFIX`、`DOMAIN-WILDCARD`、`IP-CIDR` 和 `IP-CIDR6`。域名用小写，通配符只用于 `DOMAIN-WILDCARD`。本机预览和旧版合并脚本会拒绝嵌套清单、配置指令和带策略的条目。预览只内嵌本仓库的公开清单，保留内建的 `LAN`。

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
/Applications/Surge.app/Contents/Applications/surge-cli -c "$PWD/Surge-AI-Strict.conf"
```

在线核对上游可运行 `python3 scripts/update_cn_ip.py --check` 和 `python3 scripts/update_ai_rules.py --refresh-voice --check`。检查包含快照日期，即使地址段不变，报告日期更新也会提示差异。

脚本拒绝重定向、超大输入和快照日期倒退。对已有的 IPv4、IPv6 分别比较地址段数量和覆盖的地址总数，任一指标低于原值的一半或超过两倍就停止写入。APNIC 还会核对分类汇总、总记录数和 CN 地址段重叠情况。语音清单先去重再检查重叠。出现异常时先人工核对来源和差异。

启用日常版后，再查看当前运行实例的实际命中和出口。前四条预期依次进入 OpenAI、Shopping (CN)、Microsoft AI、GitHub。最后两条用一个国内 IP 模拟可见 SNI 和指定应用，预期分别命中 OpenAI 和 Anthropic。严格版下所有这些请求应进入「AI (Global)」或被拒绝。`rule explain` 只解释规则，无法证明节点真实出口地区。

```sh
/Applications/Surge.app/Contents/Applications/surge-cli rule explain chatgpt.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain www.taobao.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain copilot-proxy.githubusercontent.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain api.github.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain 223.5.5.5 protocol=HTTPS sni=chatgpt.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain 223.5.5.5 process-path=/Applications/Claude.app/Contents/MacOS/Claude
```

分类参考 [Rabbit-Spec Surge-EN](https://raw.githubusercontent.com/Rabbit-Spec/Surge/Master/Conf/Spec/Surge-EN.conf) 和 [Surge-Developer](https://raw.githubusercontent.com/Rabbit-Spec/Surge/Master/Conf/Spec/Surge-Developer.conf)。外部清单采用 [Blankwonder 的 cn.list](https://raw.githubusercontent.com/Blankwonder/surge-list/master/cn.list) 所示的无策略写法。其他资料见 [Surge 策略引入文档](https://manual.nssurge.com/policy-groups/policy-including.html) 和 [Telegram 官方地址段](https://core.telegram.org/resources/cidr.txt)。
