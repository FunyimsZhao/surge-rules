# Apple 服务分流与验证

[日常配置](../Surge.conf)在「Dev & Platforms」下保留三个 Apple 组。选定 Apple 智能的出口后，可以单独调整商店和 iCloud 的线路。无需第三方规则仓库、脚本、HTTPS 解密或证书。

| 策略组 | 处理的请求 | 选择方式 |
| --- | --- | --- |
| `Apple (CN)` | [中国大陆官网及 iCloud](../rules/services/apple-cn.list) | 默认直连，可单独切换 |
| `Apple (Global)` | [`apple.com`、`apple.news` 与全球商店、账户、iCloud、开发者及媒体](../rules/services/apple-global.list)；`updates.cdn-apple.com` 等固件 CDN 仍按 IP 分流 | 默认跟随 `Default Proxy`，可单独切换 |
| `Apple Intelligence` | 下表的六条主机规则 | 首项为 `REJECT`，从当前配置的已有代理中独立手选 |

## 选定海外节点

1. 在设备的本地配置中保留原有节点、订阅和自定义规则。`Apple Intelligence` [自动列出本机 `[Proxy]` 中的所有代理](https://manual.nssurge.com/policy-groups/policy-including.html)，已有节点无需改名，新节点也会自动加入。仅在 `Default Proxy` 订阅里的节点不会自动出现在这里。
2. 打开「Dev & Platforms → Apple Intelligence」，直接选择已核实海外出口且支持 UDP 转发的节点。中文预览中对应「开发与系统 → Apple 智能」。切换 `Default Proxy` 或 `AI (Global)` 不影响这个选择。
3. 使用规则模式。Mac 需开启系统代理与[增强模式](https://manual.nssurge.com/features/enhanced-mode.html)（系统代理无法接管私有云计算和智能扩展的 `UDP 443` 连接），iOS 保持 Surge VPN 连接。检查已启用模块是否有优先级更高的规则。切换线路后发起新请求，避免复用原有连接。

组内首项为 `REJECT`，没有 `DIRECT` 或其他策略组。首次未选、本机 `[Proxy]` 为空或已选节点从列表消失时，[Surge 会回到第一项 `REJECT`](https://manual.nssurge.com/policy-groups/select.html)，避免空组自动回退直连或误用列表首个节点；未选择前 Siri 与聚焦联网建议也会被拒绝。请勿在 `[Proxy]` 中添加直连别名或可能直连的代理链。组内不筛选国家或地区，请确认选中的是海外节点。

## 原来走 Apple 代理时有什么不同

旧版两份 Apple 清单没有覆盖下面的主机，实际出口可能取决于后面的 IP 和兜底规则。新版在 `[Rule]` 开头直接匹配这些主机，早于厂商、进程、手动例外和中国大陆 IP 规则。即使远程清单尚未加载，这六条规则也已写在主配置中。

| 功能 | 匹配的主机 | 传输 |
| --- | --- | --- |
| Siri 和听写 | `guzzoni.apple.com` | TCP 443 |
| Siri、聚焦、Safari 等的搜索 | `*.smoot.apple.com` | TCP 443 |
| 私有云计算 | `apple-relay.cloudflare.com`、`apple-relay.fastly-edge.com`、`cp4.cloudflare.com` | TCP / UDP 443 |
| Apple 智能扩展 | `apple-relay.apple.com` | TCP / UDP 443 |

主机和端口来自 [Apple 企业网络清单](https://support.apple.com/en-us/101555)。规则还会匹配[可见的 TLS SNI 或 HTTP Host](https://manual.nssurge.com/rules/domain.html)。端侧处理没有外部请求，未被接管、隐藏主机名或使用其他端点的连接也无法据此判断。其他 Cloudflare、Fastly 以及 `updates.cdn-apple.com` 等固件 CDN 请求沿用原分流；其余 `apple.com` 与 `apple.news` 子域走 `Apple (Global)`。独立 ChatGPT 客户端和 `chatgpt.com` 仍使用 `OpenAI`。

**从旧版升级时**，将新增的组定义和开头六条规则一起同步到本地。仅刷新清单不会增加组。若此前用过五组试验版，直接以正式版为基础保留个人节点和订阅，重新选择 `Apple Intelligence`。原来的 Siri、搜索、私有云计算和扩展共用这个选择，原媒体网页走 `Apple (Global)`。试验面板未并入正式版。

## 在 Mac 上核对

[Surge CLI](https://manual.nssurge.com/tools/cli.html) 的 `rule explain` 只解释当前启用的配置。下列命令的前五条应指向 `Apple Intelligence`。最后两条分别检查 `Apple (Global)` 和 `Apple (CN)`。

```zsh
/Applications/Surge.app/Contents/Applications/surge-cli rule explain guzzoni.apple.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain api.smoot.apple.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain cp4.cloudflare.com protocol=UDP
/Applications/Surge.app/Contents/Applications/surge-cli rule explain apple-relay.apple.com protocol=UDP
/Applications/Surge.app/Contents/Applications/surge-cli rule explain 223.5.5.5 protocol=HTTPS sni=api.smoot.apple.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain tv.apple.com
/Applications/Surge.app/Contents/Applications/surge-cli rule explain www.icloud.com.cn
```

用一条不含私人信息的 Siri 请求，在 Surge「最近请求」中核对主机、策略、实际节点与协议。Apple 未将上表这些服务标为支持代理，命中规则不能证明功能可用。如果只有 UDP 失败，请检查[节点的 UDP 转发](https://manual.nssurge.com/policies/udp.html)。日常配置保留全局防直连设置，节点不支持 UDP 时该请求会失败。

## 系统版本与扩展

**如果不想使用中国大陆版，请先核对系统实际提供的服务。** macOS 27 可按 [Apple 的设置说明](https://support.apple.com/zh-hans/guide/mac-help/mchlfc5cf131/27/mac/27)查看「系统设置 → Siri → ChatGPT」。如果系统只提供千问，请保持它关闭。分流无法更换设备上的 Apple 智能版本，也无法把千问调用转为 ChatGPT。扩展域名本身不足以判断模型提供方。

### 其他服务的可用性

| 目标 | 值得做的实验 | 判断标准与限制 |
| --- | --- | --- |
| 国际版 Apple 智能 | 核对设备购买地、所在地区、Apple 账户地区、语言与系统实际可用功能 | [Apple 公开说明](https://support.apple.com/zh-cn/127035)区分在中国大陆购买的设备，以及境外购买但设备位置和账户地区都在中国大陆的设备。不能仅凭代理所在地判断 |
| Siri、听写与聚焦搜索 | 在同一网络、同一语言下比较响应成功率和等待时间 | 这些服务会共用部分搜索主机。旧 [Siri](https://nsringo.github.io/guide/Siri/siri.html) 与[聚焦](https://nsringo.github.io/guide/Siri/spotlight.html)改写已标失效。能联网不保证更换知识来源 |
| ChatGPT 系统扩展 | 系统已提供扩展且地区受支持时，单独测试扩展与 ChatGPT App | [Apple 的可用性说明](https://support.apple.com/zh-cn/121115)及 [OpenAI 支持地区](https://help.openai.com/en/articles/7947663-chatgpt-and-openai-api-supported-countries-and-territories)分别适用。中国大陆版的千问入口无法靠分流变成 ChatGPT |
| 天气、降水与空气质量 | 优先做独立天气面板，使用有权访问的数据源 | [苹果天气有地域差异](https://support.apple.com/zh-cn/105038)。[WeatherKit 模块](https://nsringo.github.io/guide/Weather/weather-kit.html)涉及数据替换与协议适配。换出口不会凭空补出预报 |
| 地图、定位与手表 | 用[功能可用性列表](https://www.apple.com.cn/ios/feature-availability/)确认目的地覆盖，单独对比地点搜索与导航 | [MapKit 项目页](https://nsringo.github.io/guide/GeoServices/map-kit.html)标明从 iOS 27.2 起原改写失效。[定位服务](https://nsringo.github.io/guide/GeoServices/location-service.html)有多种判断因素。[手表指南针方案](https://nsringo.github.io/guide/apple-watch.html)依赖地图模块，不建议改主力设备定位 |
| TV、音乐、播客、图书、News | 分开记录网页打开、原生 App 加载和实际播放或阅读 | [TVKit](https://nsringo.github.io/guide/apple-tv.html)主要改入口及卡片。[News](https://nsringo.github.io/guide/apple-news.html)还涉及设备条件。以 [Apple 媒体服务地区表](https://support.apple.com/zh-cn/118205)和有效订阅为准 |
| TestFlight、iCloud 专用代理 | 分别检查有效邀请、构建兼容性以及 iCloud+ 服务可用性 | [TestFlight 旧模块](https://nsringo.github.io/guide/test-flight.html)和[专用代理旧模块](https://nsringo.github.io/guide/private-relay.html)均标失效。参见 [TestFlight 官方要求](https://testflight.apple.com/)及 [iCloud 专用代理说明](https://support.apple.com/zh-cn/102602) |

[iRingo 的 Apple 智能页](https://nsringo.github.io/guide/Siri/apple-intelligence.html)目前只有章节标题，没有可核验的完整启用流程。Apple 智能在中国大陆提供的功能不属于本次接入目标。系统未提供 ChatGPT 扩展时，可在服务支持的地区单独使用 ChatGPT 客户端。

表中“失效”均指维护者对相应旧模块的说明。主配置未引用这些模块。不要为单项实验更改主账户地区，[余额、订阅、付款和 iCloud 数据存储都可能受影响](https://support.apple.com/zh-cn/118283)。

## 可选的系统集成

**天气面板。** 在自己的 [Surge Panel](https://manual.nssurge.com/tools/panel.html) 中，按需查询[和风天气的两小时降水](https://dev.qweather.com/docs/api/minutely/minutely-precipitation/)与[实时空气质量](https://dev.qweather.com/docs/api/air-quality/air-current/)。建议先用城市中心坐标，手动刷新，显示更新时间、降雨摘要和 AQI。接口需要相应权限，数据商会收到查询坐标。凭据和真实位置只留在设备端。正式配置未接入天气接口。

**选中文字交给 Siri 或模型。** 在 Mac 的「快捷指令」中创建“整理选文”，接收共享文本，无输入时询问文字。用系统已提供的「使用模型」动作或已授权 App 的动作，要求输出三条要点，最后快速查看结果。可以从[共享表单或键盘快捷键](https://support.apple.com/zh-cn/guide/shortcuts-mac/apd163eb9f95/mac)运行，也能[用 Siri 呼叫指令名](https://support.apple.com/zh-cn/guide/shortcuts-mac/apd07c25bb38/mac)。[模型动作](https://support.apple.com/zh-cn/125148)受系统和地区限制，发送给外部服务前先确认文本。
