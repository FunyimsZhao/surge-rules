# 用自建 VLESS 节点接入 Surge

Surge Mac **6.12.0 起**、Surge iOS **6.0.0 起**可以直接使用 VLESS。先在 Surge 的「关于」中查看版本，再准备你已有的 VLESS 分享链接或客户端参数。[Mac 发行说明](https://www.nssurge.com/support/mac/release-notes/) · [iOS 6 发行说明](https://www.nssurge.com/surge-ios-6/release-notes)

## 在自己的设备上添加节点

1. 将仓库的 [Surge.conf](../Surge.conf) 导入为**本地可编辑配置**。节点信息只填在这个本地副本。完整分享链接中的用户 ID 是连接凭据。
2. 打开本地配置的代理编辑器，新建代理。Mac 在 Share Link 旁点 **Import…**，iOS 点 **Import from Share Link**，粘贴完整的 `vless://` 链接并保存。没有分享链接时，按下一节在本地配置已有的 `[Proxy]` 下添加一行。[Surge 节点导入说明](https://manual.nssurge.com/policies/overview.html)
3. 在「Default Proxy」和「AI (Global)」分别选中可信节点。在「Dev & Platforms → Apple Intelligence」直接从已有代理中选择支持 UDP 的海外节点，再启用**规则模式**。这三组未选择节点时均为 `REJECT`，详见 [Apple 分流说明](apple-services-lab.md)。
4. 单独使用 [AI 严格配置](../Surge-AI-Strict.conf) 时只需设置「AI (Global)」，所有被接管的应用请求共用该组或被拒绝。

若要在以后更新主配置时保留节点，可在同目录新建 `Nodes.local.conf`。文件第一行为 `[Proxy]`，下方放自己的节点定义；在本地主配置的 `[Proxy]` 中启用 `#!include Nodes.local.conf`。仓库已忽略这个文件名。每台使用此方式的设备都需要能读取该文件。

## 按服务端参数手填

下面的三行分别演示三种常见部署。选择与你的服务端匹配的一行，替换地址、端口、用户 ID 和相应的传输参数。节点名可以自定。示例中的文档专用 IP、域名、ID 和公钥仅用于离线语法检查。

```ini
自建-REALITY = vless, 192.0.2.10, 443, username=00000000-0000-4000-8000-000000000001, flow=xtls-rprx-vision, sni=site.example.org, reality-public-key=AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8, reality-short-id=0123456789abcdef
自建-WS = vless, gateway.example.org, 443, username=00000000-0000-4000-8000-000000000002, tls=true, ws=true, ws-path=/node, sni=gateway.example.org
自建-gRPC = vless, gateway.example.org, 443, username=00000000-0000-4000-8000-000000000003, tls=true, grpc=true, grpc-service-name=example, sni=gateway.example.org
```

| 服务端或分享链接提供的值 | Surge 中的写法 |
| --- | --- |
| 节点地址、端口、用户 `id` | 前两个位置填地址和端口，`username` 填用户 ID |
| `type=tcp` 或 `raw`，`security=reality` | RAW 为默认传输。将 `pbk` 填为 `reality-public-key` 即启用 REALITY |
| REALITY 的 `sni`、`sid` | `sni` 选服务端允许的 `serverNames` 之一，`reality-short-id` 填对应 `shortIds` 中的一项，保留前导零。服务端允许空值时可省略 short ID |
| 用户配置的 `flow` | 服务端为该用户启用 Vision 时按原值填写。RAW + REALITY 支持 Vision，gRPC 不支持 Vision |
| `type=ws`、`path`、`host` | `ws=true` 与 `ws-path`；需要独立的 Host 头时增加 `ws-headers=Host:实际域名` |
| `type=grpc`、`serviceName` | `grpc=true` 与 `grpc-service-name` |
| `security=tls` | `tls=true`，让 `sni` 与服务端证书名称匹配 |

REALITY 客户端只需要服务端**公钥**。私钥保留在服务端。对于 HTTPUpgrade、XHTTP 或启用了 VLESS Encryption 的部署，优先导入完整分享链接以保留额外参数。Surge 手册列出了各传输允许的 TLS、REALITY 与 Vision 组合。[VLESS 参数与支持矩阵](https://manual.nssurge.com/policies/vless.html)

## 在 Mac 上验证

在终端运行第一条命令，将路径替换为实际的本地配置文件。语法检查通过后，在 Surge 启用该配置，再运行后两条。第二条测试指定节点的连通性，请使用实际节点名。第三条查看 ChatGPT 的规则命中情况和最终出口。[Surge CLI](https://manual.nssurge.com/tools/cli.html)

```sh
/Applications/Surge.app/Contents/Applications/surge-cli -c "/本地配置目录/我的配置.conf"
/Applications/Surge.app/Contents/Applications/surge-cli test-policy "自建-REALITY"
/Applications/Surge.app/Contents/Applications/surge-cli rule explain chatgpt.com
```

如果语法通过而节点测试失败，先核对入口地址、端口和用户 ID，再核对所选传输的专用参数。对于 REALITY，逐项检查 SNI、公钥、short ID 以及该用户的 flow。节点测试成功但 AI 请求仍被拒绝时，检查「AI (Global)」以及对应厂商组的当前选项。
