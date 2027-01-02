# Shadowrocket 配置

个人的代理规则、模块与脚本集合。Shadowrocket / Stash / Clash 三份配置共用一套规则数据。

## 订阅地址

复制对应客户端的地址即可。唯一例外是 Clash 那份 —— 它是模板，必须先填入你自己的订阅地址，见下。

### Shadowrocket

配置 → 添加配置 → 粘贴地址

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/config/default.conf
```

去广告模块（纯 URL 重写，无脚本）——Config → 右上角 + → 粘贴地址：

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/module/adblock-rewrite.sgmodule
```

### Stash

覆写文件，需与你的机场订阅一起启用：

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/config/stash.stoverride
```

要合并第二个机场，另取这份模板改本地地址（见「合并多个订阅」）：

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/config/stash-providers.example.stoverride
```

### Clash for Apple / Clash Verge

> **这份不能直接订阅。** 它是完整 mihomo 配置，`proxy-providers` 的 url 是占位符，
> 直接填进 App 会得到 `DNS lookup failed / Provider "airport"` —— 占位域名本就解析不了。

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/config/clash.yaml
```

字段按 [clash.md](https://clash.md/guide/config/) 的说明取舍（Clash Core v1.19.35-clash.2，
基于 mihomo 1.19.35）：在 Clash for Apple 上不生效、或会替用户对局域网开服务的字段都不写——
本地代理端口、`dns.listen`、外部控制器、`find-process-mode`。`check-config.py` 会拦
`dns.listen` 绑非回环地址与 `allow-lan: true`。

**Clash for Apple（iPhone / iPad / Mac）**：

1. 下载 `clash.yaml`，在配置库的「添加配置」里选「导入文件」
2. 点这份配置的 ⓘ（Mac 单击配置），打开 **代理集合 › `airport` › 链接**，粘贴你自己的
   Clash 格式订阅地址并保存（不受配置大小限制）
3. 只有要启用多机场或自建 CF（取消 `airport-b` / `cf` 的注释）时，才需用「编辑源码」
   或先在电脑上改好再导入（配置大到不能编辑时那里会变成「查看源码」）
4. 选中这份配置，回首页连接

导入的文件不会跟着仓库更新。想保留自动更新就把改好的文件放进**私有**仓库再订阅那个
raw 地址 —— 文件里带着你的订阅地址，绝不能放公开仓库。**注意**：Clash for Apple 通过 URL
添加配置时**默认套用内置「默认规则」（`rules=default`），会丢弃配置里的 `dns`、`proxy-groups`
和 `rules`**——须在配置详情把 **规则方案** 改为 **原始配置**（Apple TV 为 **规则 › 配置自带规则**），
或在 iPhone / iPad / Mac 上用一键导入链接打开（`url` 需先做 URL 编码）：

```
hako://install-config?rules=original&url=<URL编码后的私有raw地址>
```

**为什么大中型规则集用 MRS**：clash.md 写明，iOS 上 Clash Core 跑在 Network Extension 里，
可用内存约 50 MiB（社区反馈与官方真机测试的估计，不是 Apple 公布的数字），大型 text
规则集在设备上解析建表可能把它挤爆——表现是启动失败、断线、代理被系统结束。
`tools/build-mrs.py` 用钉死版本的 mihomo 把 `stash/` 的 domain / ipcidr 规则集
转成 `mrs/*.mrs`。Stash 不认 MRS，继续用 `stash/*.txt`。

**classical 与核心 / 微型规则集内嵌**：`classical` 没有 MRS 格式，局域网 `direct`
（`direct-domain` / `direct-ipcidr`）与本仓库手写维护、不随每周上游同步变动的国内核心域名表
`ChinaDomains`（141 条）绝不能依赖远程代理拉取（冷启动、节点全挂或 tvOS 清缓存时仍能零依赖直连），
其余 `<= 50` 条的微型 `domain` / `ipcidr` 集也不必各开一个远程请求。这几类全部直接写进
`clash.yaml`（`type: inline`），只有大中型 `domain` / `ipcidr` 集（`> 50` 条）保留远程 `MRS`——
远程规则集从 83 个降到 20 个，启动与每天更新各少发几十个请求，也不存在「拉取失败后局域网、国内主流域名
或小集静默失效」。内嵌 classical 时剔掉 mihomo 不认的 `USER-AGENT`（Stash 认，所以共用的
`stash/*-classical.txt` 里还留着）；`apple-media` / `bahamut` / `disney` / `hbo` 四份只有
`USER-AGENT`，Clash 不再引用。
代价：内嵌规则只随配置文件更新，不再每天自己刷新。`check_clash` 逐条比对内嵌内容与源文件。

**Clash 这份与另外两份不同的地方**都在 `tools/build-clash.py`，`check-config.py` 逐项守着
（部分未在设备上实测，见「已知不确定项」）：

| 项 | 写法 | 原因 |
|---|---|---|
| IPv6 | 顶层 `ipv6: true`，`dns.ipv6: false` | clash.md「TUN 与网络接入」：`ipv6` 为 false 时**隧道不接管 IPv6**，在有 IPv6 的网络上，直接用 IPv6 地址的连接整个绕过 Clash。不让 App 用 IPv6 靠的是不回 AAAA，不是这个开关 |
| QUIC | 第一条规则 `SUB-RULE,…,QUIC`，加 `sub-rules` 里的镜像 | Clash for Apple 没有 `block-quic`，见下文「QUIC」 |
| 国内域名兜底 | `GEOIP,CN` 之前加 `GEOSITE,CN` | 列表没覆盖到的国内域名不再落到兜底走代理。三份配置唯一一处有意的分流差异 |
| 订阅 | `interval: 21600`、`proxy: DIRECT`、`exclude-filter`、`override.ip-version: ipv4-prefer` | 按 clash.md 最佳实践设为 6 小时刷新，减少 iOS 后台唤醒与机场限流；订阅更新不经它自己的节点（节点全挂时也能更新）；伪节点在集合层就丢掉；连节点照旧优先 IPv4 |
| 分组 | 每个 `include-all` 的组用 `exclude-type` 排除内置出站 | 订阅里 `type: direct` 一类条目会被当成节点收进来，进了 url-test 组就悄悄直连 |
| 按服务测速 | Netflix / Disney+ / Spotify 默认用 `🇯🇵 日本直连 (Netflix)` 这类组：节点与地区直连组相同，`url` 换成服务自己的地址，`expected-status` 按服务的实际回应写（Netflix 对 HEAD 回 405） | 只测 gstatic 分不出「连得上 gstatic、连不上服务」的节点：12-08 实测香港、新加坡、英国节点连 gstatic 正常却连不上 Netflix / Disney+，美国洛杉矶两个节点连 Spotify 被切断或超时；`🇺🇲 美国直连` 的 7 个节点里 6 个连 gstatic 被切断，只测 gstatic 时只剩美国05。桌面端同一个 mihomo 版本上逐轮验证过，见 `build-clash.py` 的 `SERVICE_CHECKS`。Stash 的分组选项没有 `expected-status`（见 `check-config.py` 的 `STASH_GROUP_KEYS`），Shadowrocket 没有可核对的文档，两份都暂不跟进 |
| 测速时限 | 订阅的 `health-check` 写 `timeout: 10000`、`lazy: true`、`expected-status: 204` | Netflix / Disney+ 经日本节点握手，十次约有一次超过 4.5 秒，5 秒时限下节点被反复判死、组内来回切换。组用 `include-all` 时组上的 `timeout` 不生效（mihomo 只把组的 url、期望状态、filter 注册进订阅的测速），只能写在订阅上 |
| 嗅探 | `sniffer.skip-dst-address` 跳过私网与保留网段 | 纯 IP 访问内网设备（`192.168.x.x` 等）直接跳过嗅探读缓冲，避免服务端先发包协议白等超时 |
| DNS | 只用 IP 直连的国内 DoH（`223.5.5.5` / `1.12.12.12`），启用 `cache-algorithm: arc`，没有 AdGuard 与 `nameserver-policy` | fake-ip 加全量 `no-resolve` 之下只有直连域名才本地解析；IP 直连免去冷启动明文 UDP 53 解析 DoH 主机名本身（与 Shadowrocket 对齐）；iPhone / iPad / Apple TV 默认每解析器仅缓存 1024 条，`arc` 可防突发一次性域名冲刷高频直连缓存 |
| 日志 | `log-level: warning` | clash.md「配置最佳实践」。`/logs?level=info` 订阅按请求里的级别过滤，不受影响（mihomo 上游的行为） |

**模块（URL 重写去广告、iRingo）**：Clash for Apple 能直接导入 Shadowrocket / Surge 模块，
重写、脚本、MITM 都生效。在配置库 ›「模块」粘贴链接（或用 `hako://install-module?url=<URL编码后的模块链接>`
一键打开安装），再按提示安装并信任「Clash 模块证书」：

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/module/adblock-rewrite.sgmodule
https://github.com/NSRingo/News/releases/latest/download/iRingo.News.sgmodule
```

iRingo 其余模块取同一 release 下的 `.sgmodule`（见下方 iRingo 一节的表）。模块对全部配置
生效，Apple TV 不支持。`adblock-rewrite` 会解密 902 个域名，出问题时先关掉它再排查。

**从电脑看连接与日志**：模板里不带外部控制器——照抄的人不改就等于把控制 API 开到局域网。
用 App 自带的：更多 › 客户端设置 › 外部控制器 →「局域网」，全程 HTTPS，地址、密钥和
证书指纹都在那一页。然后：

```bash
python tools/tail-clash.py "wss://<地址:端口>/logs?level=info" --token <密钥> --fingerprint <证书指纹>
```

`--fingerprint` 钉住 App 自签的证书，对不上就拒绝连接，密钥不会发出去。用完把外部控制器
改回「使用配置」。

**Clash Verge**：直接导入上面的 `config/clash.yaml`（落云与另一家机场都已适配）。原来的 `clash-verge/` 扩展脚本与独立配置是按旧机场调的、一直没有适配落云，已于 2026-12 删除；还在用那两个 raw 地址的，请换成 `config/clash.yaml`。

### 镜像

`raw.githubusercontent.com` 拉不动时把域名段整体替换（有缓存延迟，通常几分钟到一小时）：

```
https://cdn.jsdelivr.net/gh/adrianyusong/shadowrocket@main/config/default.conf
```

注意这只换了配置本身。配置里的 35 个 `RULE-SET` 仍指向 `raw.githubusercontent.com`，
那边拉不动时规则集照样会下载失败（该类规则静默消失，不报错）。镜像只解决「配置拉不下来」。

> 仓库为 Public，不含任何节点凭据——`[Proxy]` 段留空，`proxy-providers` 是占位地址。
> 你自己的机场订阅地址等同密码，只留在设备上，别写进任何要提交的文件。

## 三份配置，共用一份规则

| | Shadowrocket | Stash | Clash |
|---|---|---|---|
| 配置 | `config/default.conf` | `config/stash.stoverride` | `config/clash.yaml` |
| 形态 | 完整配置 | 覆写（打补丁） | 完整配置 |
| 规则 | `rule/*.list` | `stash/*.txt` | `mrs/*.mrs` + 内嵌的 classical |
| 生成 | 手写（唯一来源） | 从 `default.conf` 推导 | 从 `default.conf` 推导 |
| MITM / 重写 | ✅ | ✅ | ✅ Clash for Apple 的「模块」（Apple TV 除外） |
| 协议分组 | ❌ | ❌ | ✅ `exclude-type` |

规则数据同源：`tools/sources.txt` → `tools/sync-rules.py` → `rule/*.list`。

**`config/default.conf` 是唯一来源。** Stash / Clash 的规则（顺序、内联规则、注释）
由生成器逐行翻译 `[Rule]` 得到，业务组的候选照抄 `[Proxy Group]`，
`policy-select-name` 体现为「排第一」。改规则或分组只改 `default.conf`，然后跑
`build-stash.py` 与 `build-clash.py`。

> **更正**：之前两个生成器各自手写了一份内联规则与规则顺序，结果漂移了——
> Stash / Clash 把 `DOMAIN-SUFFIX,cn` 与 `apple.com` 排在广告规则集之前，
> Shadowrocket 会拦的 **3402 个广告域名在这两边全部放行**（如 `ad.12306.cn`、
> `searchads.apple.com`）；Steam CDN、MapKit、Claude 等内联规则缺失；Clash 的
> 微软、EMBY 默认出口也与另外两份不同。生成器里还写着「规则顺序与 Shadowrocket 一致」。
> 现在用 14 万个域名全量对照，三份配置分流不一致的为 0；`check-config.py` 的
> `check_derived_parity` 会拦住任何手改生成物或重新塞回手写规则的改动。

### Stash 独有的两点

**规则集按类型拆分。**

> **更正**：早先此处写「Stash 能做协议分组」，是错的。那是查 Mihomo 文档得出的
> 结论，而 Stash 兼容 Clash Premium 但引擎自研 —— 其官方文档的 `proxy-groups`
> 选项里**没有 `exclude-type`**（只有 `filter` / `include-all` / `interval` /
> `lazy` / `strategy` 等）。不支持的选项不报错、只静默忽略，于是「VLESS」组
> 实际等于「全部节点」，Hy2 混在里面。相关分组已全部移除。
>
> `filter` 只能匹配节点名，而机场节点名里没有协议信息，所以这个维度在 Stash 上
> 与 Shadowrocket 同样受限。若机场提供按协议区分的订阅地址，可用
> `proxy-providers` 分别引入再 `use:` 指向，那是另一条路。

**规则集按类型拆分。** Stash 的 rule-provider 有 `domain` / `ipcidr` /
`classical` 三种 behavior，前两种是为海量规则优化的加载器。我们的 `.list`
是混合格式，整份丢给 `classical` 会浪费性能，所以拆成三份各走各的：

```
domain     143,039 条
ipcidr      14,930 条
classical      488 条   （DOMAIN-KEYWORD 等只能走这个）
```

所有 `ipcidr` 规则集引用都带 `no-resolve` —— 不加的话每个域名请求都会为了
判断 IP 归属触发一次本地 DNS 查询，既泄漏域名，又让被污染的解析结果影响分流。

**URL-REGEX 只在 Shadowrocket 侧有效。** 那是 QuantumultX / Surge 语法，
mihomo 与 Stash 的规则引擎不支援，写进 classical provider 只会載入失敗或被
靜默跳過。`build-stash.py` 在拆分時轉換：純主機型轉 `DOMAIN` /
`DOMAIN-WILDCARD`（如 `assets\d+\.xboxlive\.(com|cn)`），廣告類放寬成整台主機
的 `DOMAIN`（僅 `reject-ads` / `reject-privacy` 允許放寬），帶路徑判定的業務規則
（如 Prime Video 的 Amazon 路徑）無法轉換、直接丟棄並在構建時告警。
同理，Surge 语法的 `HOST-WILDCARD` 在拆分時轉成 `DOMAIN-WILDCARD`
（`sync-rules.py` 的歸一化已加入同映射，下次同步後上游不再引入該類型）。
`check-config.py` 的 `check_classical_types` 會攔住任何漏網的不支援類型。

### 用 Stash 的步骤

**订阅地址不进仓库** —— 它带着你的机场凭据。Stash 的模型是订阅作为「配置」在 App
里添加，覆写叠在上面：覆写只替换规则与分组，节点始终来自订阅。

**第一步：添加机场订阅**

配置 → 添加配置 → 从 URL 下载 → 粘贴机场的 **Clash / Stash 格式**订阅地址。

注意格式：机场给 Shadowrocket 的那条（base64 分享链接）Stash 读不了。多数机场
在订阅页会同时给出 Clash 订阅，或者同一地址加 `&flag=clash` / `&flag=stash`。
只有一条通用订阅时，用 subconverter 转一次。

**第二步：添加覆写**

配置 → 覆写 → 添加：

```
https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/config/stash.stoverride
```

**第三步：在订阅配置上启用该覆写**

覆写不会自己生效，要在对应的订阅配置里勾选。

### 为什么覆写里只有一条重写

Shadowrocket 那边现在有内容了：`[URL Rewrite]` 四条（`g.cn` / `google.cn` /
`ditu|maps.google.cn` → Google，加 iRingo MapKit 三条端点重写）、`[Script]` 三条
（iRingo News，版本钉死在 v3.2.1）、`[MITM] hostname` 十个域名。

Stash 覆写只保留 `g.cn` 系列重写，因为 **iRingo 官方直接发布 `.stoverride`**，
自带 `rules` + `http.mitm` + `http.script` + `script-providers`，在 Stash 里作为
独立覆写叠加即可，不需要我们手抄一遍。

`config/clash.yaml` 本身不带这些。Clash for Apple 用「模块」直接导入 iRingo 的
`.sgmodule`，重写、脚本、MITM 都生效（见上方「Clash for Apple / Clash Verge」）；
Apple TV 不支持模块。

MITM 本身有代价：要装并信任 CA、解密 HTTPS、耗电。域名列表越小越好，
`tools/check-config.py` 会核对 `[URL Rewrite]` 与 `[Script]` 涉及的每个域名
是否都在 `hostname` 列表里，不在就是死代码。

**iRingo 官方直接发布 `.stoverride`**，自带 `rules` + `http.mitm` +
`http.script` + `script-providers`，在 Stash 里作为独立覆写叠加即可：

| 模块 | 地址 |
|---|---|
| WeatherKit | `https://github.com/NSRingo/WeatherKit/releases/latest/download/iRingo.WeatherKit.stoverride` |
| LocationService | `https://github.com/NSRingo/LocationServices/releases/latest/download/iRingo.LocationService.stoverride` |
| Siri | `https://github.com/NSRingo/Siri/releases/latest/download/iRingo.Siri.stoverride` |
| Spotlight | `https://github.com/NSRingo/Siri/releases/latest/download/iRingo.Spotlight.stoverride` |
| TestFlight | `https://github.com/NSRingo/TestFlight/releases/latest/download/iRingo.TestFlight.stoverride` |
| News | `https://github.com/NSRingo/News/releases/latest/download/iRingo.News.stoverride` |
| TV | `https://github.com/NSRingo/TV/releases/latest/download/iRingo.TV.stoverride` |

Shadowrocket 与 Clash for Apple 用户取同一 release 下的 `.sgmodule`，例如
`https://github.com/NSRingo/News/releases/latest/download/iRingo.News.sgmodule`。
本仓库已把 MapKit 的重写与 News 的脚本内联进 `config/default.conf`，
装了模块就不必再启用那两项，否则会重复解密同一批域名。

**叠加时的一个注意点**：本覆写的 `rules` 带 `#!replace`，且以 `MATCH` 收尾。
iRingo 的覆写各自带几条 `REJECT-DROP`（如 `weather-analytics-events.apple.com`），
若本覆写排在它们之后生效，那几条会被 `MATCH` 之前的规则抢先命中而失效。

影响有限——iRingo 的核心功能靠 `http.mitm` 与 `http.script`，与 `rules` 无关，
不受顺序影响。只有那几条埋点拦截可能被遮蔽。要确认的话，在 Data 里看
`weather-analytics-events.apple.com` 是否显示 REJECT-DROP；被遮蔽了就把
iRingo 的覆写排到本覆写之前。

### 合并多个订阅

Stash 一个配置对应一个订阅。要把第二、第三家机场并进来，用 `proxy-providers`
把它们作为「代理集合」引入。

**主覆写不用改** —— 所有地区直连线路分组都写了 `include-all: true`，
其定义是「包含全部出站代理**和代理集合**」，provider 的节点会自动流进这些分组。

模板见 [`config/stash-providers.example.stoverride`](config/stash-providers.example.stoverride)：

```yaml
proxy-providers:
  airport-b:
    type: http
    url: "第二家的 Clash 格式订阅地址"
    path: ./providers/airport-b.yaml
    interval: 3600
    health-check:
      enable: true
      url: https://www.gstatic.com/generate_204
      interval: 300
```

复制模板、填入真实地址、在 Stash 里新建**本地覆写**粘贴进去，与主覆写一起在
同一份订阅配置上启用。

**订阅地址等同凭据，只留在设备上。** 要存本地文件就命名为 `*.local.stoverride`，
该模式已在 `.gitignore` 中排除。

`health-check` 不能省：不开的话 `url-test` / `fallback` 类分组无法判断这批
节点的可用性。

两家若有同名节点会冲突，可用 `override.additional-prefix` 加前缀区分——
是否支持取决于内核版本，加上去若分组变空就说明不支持。

### 分组怎么用

`🚀 节点选择` 的候选全是分组，不含单个节点。要手动指定某个具体节点，用
`🔧 手动选择` —— 它按节点名筛出订阅里全部真实节点（已排除「剩余流量」「到期时间」
这类信息类伪节点与自建 CF 节点）。三份配置都有；Shadowrocket 里它是
`select, policy-regex-filter = …`，手册「代理分组」一节确认 select 组支持正则筛选。

所有按节点名筛选的组都排除了信息类伪节点。之前「剩余流量：412 GB」里的 `GB`
被英国组当成地区标签，把一个 ws 中转伪节点收进了 `🇬🇧 英国直连`。排除词覆盖两家
机场的写法：剩余 / 到期 / 流量 / 重置 / 套餐 / 官网，以及落云的「续费地址」「请更新
订阅」「客户端不对」和整排以 `🇦🇶` 打头的公告节点（其中一个名字只有旗子加空白）。

排除词只有一份：`build-stash.py` 的 `PSEUDO_WORDS`，`default.conf` 各组手写同一批，
`check_pseudo_parity` 核对。自动 / 手动组另加「官方 / 直连 / DIRECT」（`EXCLUDE_EXTRA`）——
「官方」会连带排掉「CF官方优选」，不能进 `☁️ CF优选` 自己的排除词。以前生成器里有两份互相
漏词的表：自动组没有「官網」，地区组与 Clash 的协议组没有「客服 / 群组 / 网站」，名字含
这些词的同协议公告节点会直接进协议组。Clash 另在 `proxy-providers` 层用 `exclude-filter`
先丢一遍，组内的排除词是第二道保险。

**两家机场。** 配置原按两份订阅同时装载来设计：旧机场（名字带 `CTCU` / `流媒体` /
`0.1x` 这类标签）和落云（`[地区]₁`、`原生`、`家宽` 这类标签）。各组的来源：
- 落云没有 ws 中转，名字里也没有 `CTCU`，它的地区节点全部算「直连」。
- 旧机场的 `CTCU` 中转节点不进任何地区组，只能经 `♻️` / `🔯` / `🔮` 自动组或
  `🔧 手动选择` 用到。
- 泰国、德国、澳洲、加拿大等二十来个其他地区没有单独分组，在 `🔧 手动选择` 里点。

落云已不再使用。只有它才有节点的 `🇰🇷 韩国直连`、`🔒 ANYTLS` 在只装旧机场时是空组——
空的 url-test 组在 Shadowrocket 里只剩 DIRECT、在 mihomo 里只剩 COMPATIBLE，选中就
悄悄直连——所以 2026-12 删掉了。落云的伪节点排除词与上面的判据都留着，再订回来时照样
生效；韩国与 AnyTLS 节点那时先经 `♻️` / `🔧` 使用，要单独分组就按 `tools/build-stash.py`、
`tools/build-clash.py` 里的注释加回。

2026-11 精简：去掉了 7 个纯地区组（`🇭🇰 香港` 等）与 4 个线路属性组（`🏠 住宅IP`
`🛣️ 专线` `🎞️ 流媒体节点` `💴 低倍率`），地区只保留无中转版本。节点分组现在是：

| 类别 | 分组 |
|---|---|
| 自动 / 手动 | `♻️ 自动选择` `🔯 故障转移` `🔮 负载均衡` `🔧 手动选择` |
| 未送中 | `✅ 日本未送中` `✅ 狮城未送中` `✅ 香港未送中`（只收实测没被 Google 判成中国的节点，编号写死，见下方「未送中分组」；`🚀 节点选择` 默认 `✅ 日本未送中`，见「2026-12 按实测调整默认出口」） |
| 地区直连 | `🇺🇲 美国直连` `🇯🇵 日本直连` `🇸🇬 狮城直连` `🇭🇰 香港直连` `🇹🇼 台湾直连` `🇬🇧 英国直连`（地区 × 无中转，三份配置都有） |
| 自建 | `☁️ CF优选` |
| 协议 | **仅 Clash**：`🔐 VLESS` `⚡ HY2`（只列订阅里有的协议——筛完为空的组在 mihomo 里只剩 COMPATIBLE，等同 DIRECT；VMESS / TROJAN / ANYTLS 因此移除，有节点后在 `build-clash.py` 加回） |
| 按服务测速 | **仅 Clash**：`🇯🇵 日本直连 (Netflix)` `🇯🇵 日本直连 (Disney+)` `🇯🇵 日本直连 (Spotify)` `🇺🇲 美国直连 (Spotify)`（节点同括号前的地区直连组，测速改测服务自己的地址，连不上该服务的节点被跳过；见「Clash for Apple / Clash Verge」一节的表） |

Stash 与 Clash 的策略组页按 `proxy-groups` 的顺序列出，生成器把 `🚀 节点选择` 排在
第一个（以前排在 15 个节点组之后）；Shadowrocket 按 `[Proxy Group]` 的顺序，本来就是第一行。

**未送中分组。** 「送中」是 Google 把节点的出口 IP 判成中国：google.com 跳 google.com.hk，
YouTube Music / Premium 显示所在地区不支持，Gemini 拒绝服务。看的是出口 IP，节点名看不出来，
所以 `✅` 三组按实测结果把良心云的节点编号写死：

| 分组 | 收录（良心云） | 2026-11-07 实测 |
|---|---|---|
| `✅ 狮城未送中` | 新加坡专线 01-04 | 专线 01-03 正常；新加坡高速 01-08 全部送中，不收 |
| `✅ 日本未送中` | 日本专线 01-04、日本高速 01-05 | 活着的 8 个全部正常（专线01 那轮连不上） |
| `✅ 香港未送中` | 香港专线 01-04、香港高速 01-05 | 7 个全部正常 |

美国、英国、台湾、韩国没有实测干净的节点，不建组：`🇺🇲 美国直连` 的 7 个节点那轮只活
美国05，而它送中——这也是 `🚀 节点选择` 默认从 `🇺🇲 美国直连` 改成 `✅ 狮城未送中` 的原因
（2026-12 又改成 `✅ 日本未送中`，见下方「2026-12 按实测调整默认出口」）。
机场新增的同名节点没测过，不会自动进组；下架的编号留在正则里，比对不到就是了。
编号后用 `(?!\d)` 截断，不依赖「|」之后的标签（机场改过：住宅IP → 流媒体）。

`📢 谷歌服务` 与 `📹 YOUTUBE` 默认 `✅ 日本未送中` 并用 `policy-select-name` 钉住，**不跟 `🚀` 走**：
机场在服务端把 accounts.google.com、gemini.google.com、aistudio 等一批 Google 登录与 AI 域名另外分流，
新加坡专线的那个分流出口会掐断 TLS 握手（11-03 实测专线 01、02 都是），Google 账号登录不了。
日本、香港的分流出口时好时坏、国家在日本 / 台湾 / 美国之间轮换，但没有整个掐断。
两组用同一个出口，同一个 Google 账号不会同时从两个 IP 出现。2026-12 起 `🚀` 默认也是
`✅ 日本未送中`，三者同一出口；把 `🚀` 切去新加坡时这两组不受牵连。

Gemini、AI Studio、NotebookLM 等 Google 系 AI 也归 `📢 谷歌服务`（2026-11 从 `🤖 AI 服务` 挪来），
与 Google 登录同一出口：`🇺🇲 美国直连` 只剩送中的美国05（AI 组当时默认它），Gemini 直接拒绝服务。
同时剔除了 `ai.list` 里上游带来的 `DOMAIN-SUFFIX,googleapis.com`——它排在 youtube / google
之前，把 YouTube App 的 `youtubei.googleapis.com`、登录用的 `oauth2.googleapis.com` 与 FCM
都拖进了 AI 组。做法见 `tools/exclude.txt` 末节与 `tools/sources.txt` 的 Gemini 一行。

送中状态会变，要定期复测（测试脚本在桌面端 Clash Verge 那边，不在本仓库）。改名单要同时改
`tools/build-stash.py` 的 `UNSENT_REGIONS` 与 `default.conf` 手写的正则，`check_unsent_groups`
要求两边逐字相同；`check-direct.py` 用真实订阅核对它们没混进中转、没有筛成空组。

**2026-12 按实测调整默认出口。** 桌面端 node-test 的 `2026-12-08-services-rest.json` /
`-us-uk-services.json`（良心云 45 个节点，逐个用浏览器大小的 TLS 握手连 20 个常用站点）、
`2026-12-08-spotify*.json` 与 `2026-11-26-ai-region.json` 显示，新加坡已经不适合当总出口：

| 服务 | 日本（专线01-04、高速01-05） | 新加坡（专线01/02、高速01-08） | 其他 |
|---|---|---|---|
| ChatGPT / OpenAI API / Claude / Anthropic API | 全通，API 回 401（地区放行） | 全部超时或被切断 | 香港回 403；美国直连组只测得通美国05 |
| Netflix / Disney+ | 全通 | 全部连不上 | 台湾高速01/02 通；美国、英国、香港全部连不上 |
| Spotify | 全通 | 全部失败 | 香港、台湾通；美国只有美国01-05 通 |
| YouTube / Google（未送中） | 11-07 实测干净 | 专线干净、高速送中 | — |

于是：`🚀 节点选择` 默认 `✅ 日本未送中`；`🤖 AI 服务` 默认 `🇯🇵 日本直连`，去掉 `🇸🇬 狮城直连`、
加 `🇹🇼 台湾直连`；Netflix / Disney+ 只留 `🇯🇵 日本直连` `🇹🇼 台湾直连` 与 `🚀`；Prime Video 改以
`🇯🇵 日本直连` 打头；Spotify 改以 `🇯🇵 日本直连` 打头、`🇺🇲 美国直连` 作备选，不再跟随 `🚀`
（12-08 桌面端 Spotify 就是因为 `🚀` 被切到新加坡而断的）。HBO 没有实测数据，没动。

Netflix / Disney+ 删掉美国、狮城、香港三项而不是加 `policy-select-name`：App 里存着的旧选择
（以前默认 `🇺🇲 美国直连`）不在候选里了，自动退回第一项；手动选的 `🇹🇼 台湾直连` 则不会在每次
更新配置时被覆盖。这批结论只对良心云成立，测法与复测脚本在桌面端 `ClashVerge-Tools\node-test`。

**Clash for Apple 再进一步**：Netflix / Disney+ / Spotify 默认用按服务测速的组（`🇯🇵 日本直连 (Netflix)`
等，见「Clash for Apple / Clash Verge」一节的表），同一批日本 / 美国节点里连不上该服务的会被自动跳过。
Stash 与 Clash 没有 `policy-select-name`：App 记着以前的选择时，更新配置后旧选择只要还在候选里就
照旧——`🚀 节点选择` 以前默认的 `✅ 狮城未送中`、`🤖 AI 服务` 以前默认的 `🇺🇲 美国直连`、
`🎧 SPOTIFY` 以前默认的 `🚀 节点选择` 都还在，这三组要各手动点一次（Netflix / Disney+ 的旧默认已不在候选里，自动换到第一项）。

**协议维度在 Shadowrocket 与 Stash 上做不到**，原因见上方更正。
`tools/check-config.py` 会拒绝任何 Stash 未记载的 `proxy-groups` 选项，
防止再写出这类静默失效的配置。

`config/clash.yaml` 能做，因为 mihomo 真的实现了 `exclude-type`
（`adapter/outboundgroup/groupbase.go`）。但有个坑：group 层比较的是
`p.Type().String()`（`Vless` / `Shadowsocks`），不是配置里的 `type:` 值
（`vless` / `ss`）。`EqualFold` 让 `hysteria2` 能对上 `Hysteria2`，
但 **`ss` 对不上 `Shadowsocks`** —— 网上抄来的 `exclude-type: "ss|ssr|..."`
在 group 上排不掉 SS 节点，而且不报错。`check_clash` 会拦这个写法。

## 目录结构

| 目录 | 内容 |
|---|---|
| `config/` | 三份主配置（`.conf` / `.stoverride` / `.yaml`） |
| `rule/` | 分流规则集（`.list`），已收编上游 |
| `module/` | 模块（`.module` / `.sgmodule`） |
| `stash/` | Stash 的规则集（`.txt`）；Clash 内嵌的 classical 规则与 `mrs/` 都取自这里 |
| `mrs/` | Clash 用的 MRS 规则集（由 `stash/` 的 domain / ipcidr 转换，二进制） |
| `script/` | 自托管的重写脚本（`.js`），`SHA256SUMS` 记录哈希与上游地址，`check-config.py` 逐个核对 |
| `tools/` | 维护脚本 |

### 规则集为什么收编进仓库

原先配置直接引用 54 个 blackmatrix7 的远程规则集。每次配置更新就是 54 次网络请求，
任何一个失败该类规则会**静默消失**，不报错。上游改动也会在你不知情时改变分流。

现在全部收编进 `rule/`，共 35 个文件、15.8 万条规则，再派生出 `stash/` 下 83 个按 behavior 拆分的规则集，
其中 domain / ipcidr 的 53 个再转成 `mrs/` 下的 MRS 给 Clash 用。

### 维护

| 文件 | 作用 |
|---|---|
| `tools/sources.txt` | **上游清单，脚本的唯一数据来源**。顺序只决定同一策略内多个上游的先后；跨策略的优先级由 `default.conf` 的 `[Rule]` 决定 |
| `tools/exclude.txt` | 上游缺陷黑名单，同步时剔除 |
| `tools/sync-rules.py` | 拉取、去重、按策略合并 |
| `tools/sync-modules.py` | 收编上游模块到 `module/` 自托管 |
| `tools/build-stash.py` | 生成 Stash 覆写与 `stash/*.txt` |
| `tools/build-mrs.py` | 用钉死版本的 mihomo 把 `stash/` 的 domain / ipcidr 规则集转成 `mrs/*.mrs`（逐字节确定） |
| `tools/build-clash.py` | 生成完整 mihomo YAML |
| `tools/check-config.py` | 静态校验（含凭据扫描），失败退出码非 0 |
| `tools/check-mihomo.py` | 用真实 mihomo 内核载入 Clash 配置与规则集，内核版本与 SHA-256 钉死 |
| `tools/fixtures/mihomo-nodes.yaml` | `check-mihomo.py` 用的假订阅节点（RFC 5737 文档地址） |
| `tools/sync-report.py` | 同步 PR 的摘要与风险闸门：有需要人工审核的变更时拦下自动合并 |
| `tools/lint-workflows.py` | 用 actionlint 与 zizmor 审计 workflow（版本与 SHA-256 钉死） |
| `tools/ci-issue.sh` | CI 开 / 关告警 issue，同一标题只留一个，恢复后自动关闭 |
| `tools/requirements.txt`、`requirements-dev.txt` | 脚本与 CI 的 Python 依赖，版本钉死 |
| `tests/` | 单元测试：`python -m pytest tests` |
| `.github/workflows/sync.yml` | 每周日自动同步：只读的 build 生成并校验，publish 开 PR，没有需要人工审核的变更就自动合并；失败或告警开 issue |
| `.github/workflows/validate.yml` | 推送 `main`、每个 PR 与每天定时：重新生成并校验，跑测试与 workflow 审计；另有不挡合并的 Windows 校验 |
| `.github/dependabot.yml` | 每周升级钉死的 action 与 Python 依赖 |
| `.github/rulesets/main.json` | `main` 的保护规则（要求 PR + `validate`、禁止强推与删除） |
| `tools/apply-github-settings.sh` | 一次性套上 ruleset、secret scanning、自动合并、action 白名单与钉 SHA、Dependabot、CodeQL 等仓库设置 |

```bash
python tools/sync-rules.py \
  && python tools/sync-modules.py \
  && python tools/build-stash.py \
  && python tools/build-mrs.py \
  && python tools/build-clash.py \
  && python tools/check-config.py \
  && python tools/check-mihomo.py
```

改了 `tools/` 或 `.github/` 之后再跑测试与 workflow 审计：

```bash
pip install -r tools/requirements-dev.txt
python -m pytest tests && python tools/lint-workflows.py
```

CI 分两条。`sync.yml` 每周日抓上游、重新生成并校验，通过后把 `rule/`、`module/`、
`stash/`、`mrs/`、`config/stash.stoverride`、`config/clash.yaml` 推到 `bot/sync-rules` 分支并开 PR。
它拆成三个 job，写权限不进处理外部数据的那一个：`build` 只读，拉上游、生成、校验、跑内核，
结果打成 git bundle 交出去；`publish` 核对 bundle（必须直接建在当次的 `main` 上、只改上面这些
路径）后推分支、开 PR；`alert` 只能开关 issue。

`validate.yml` 在推送 `main`、每个 PR 与每天定时重新生成并校验，再核对生成结果与已提交内容
一致；单元测试与 workflow 审计也在这里跑。它不抓上游规则，结果只取决于提交的内容；要联网的
只有钉死版本、核对 SHA-256 的工具（mihomo、actionlint）与地理库。改了 `default.conf`
或 `tools/` 之后，要在本地跑 `python tools/build-stash.py && python tools/build-mrs.py && python tools/build-clash.py`
并把变动一起提交，否则 `validate.yml` 会失败。两条都会跑 `check-config.py` 与
`check-mihomo.py`；`sync.yml` 里它们排在提交之前，失败就不会把坏规则推给设备。
另有一个 Windows 上的同样校验（`validate (windows)`），不是必需检查，失败不挡合并。

**`main` 的保护**写在 `.github/rulesets/main.json`：必须经 PR 且 `validate` 通过才能合并，
禁止强推与删除，没有任何人绕过——包括机器人。规则集与 secret scanning 是 GitHub 设置，
提交改不了，需要管理员用自己的 `gh` 登录跑一次：

```bash
bash tools/apply-github-settings.sh
```

之前 `validate` 只在推送之后才跑，坏提交已经上线，只算事后告警；套上之后它才真正挡在前面。

**机器人怎么过保护**：`sync.yml` 不再直推 `main`，而是推 `bot/sync-rules` 分支、开 PR、
开启自动合并。`GITHUB_TOKEN` 开的 PR 会触发 `validate` 的 `pull_request` 运行，但
`github-actions[bot]` 被当成首次贡献者，运行停在「等待批准」，PR 一直 BLOCKED
（2026-10-18 第一次同步 PR #8 就卡在这里）。另用 `workflow_dispatch` 跑一次也没用——
那次检查不算进 PR 的必需检查。所以 `sync.yml` 开完 PR 会自己批准那次运行，通过后自动
合并；批准失败会开 `sync-alert` issue，到 Actions 页点 Approve and run 即可。
自动合并与「允许 Actions 创建 PR」两项设置也由上面的脚本打开；没开时 PR 会留着等手动合并。

可选：配一个 GitHub App（仓库变量 `SYNC_APP_CLIENT_ID`、密钥 `SYNC_APP_PRIVATE_KEY`，App 只需
Contents 与 Pull requests 的读写），`sync.yml` 就改用它的令牌推分支、开 PR。`GITHUB_TOKEN`
做的事不会触发新的运行，所以 bot PR 合并进 `main` 时 `validate` 的 push 运行不会跑；
没配 App 时由 `validate.yml` 每天的定时运行补查 `main`。

**同步守卫**：
- 缩水阈值：单个规则文件少于原来的 90% 且至少少 50 条，或总量少于 95%，`sync-rules.py`
  就中止、不提交。之前只拦「整个策略 0 条」，上游返回截断内容时照样推给设备。近 7 次同步
  单文件最大删除约 3%。确认是上游有意删减时，手动触发 `sync.yml` 并勾选 `allow_shrink`。
- 风险闸门：`tools/sync-report.py` 把每次同步的 diff 压成摘要写进 PR 描述。新增 MITM 主机或
  `force-http-engine-hosts`、宽于 /8（IPv6 宽于 /16）的网段、裸顶级域后缀或通配、`IP-ASN` /
  `GEOIP` / `GEOSITE` 时不开自动合并，PR 贴 `needs-review` 并开 issue。只看新增，已有的不重复报。
  模块里出现跳转、改写、脚本这类非拦截写法时，`check-config.py` 直接判失败。
- `publish` 拒收改到登记路径之外的同步提交：同步一旦能改 `tools/` 或 `.github/`，PR 上的
  `validate` 跑的就是被改过的校验脚本。
- 定时在 UTC 19:23（北京时间周一 03:23）。GitHub 的定时任务在整点扎堆排队，原先的
  `0 20 * * 0` 实测每次晚 2 小时 17 分到 4 小时 38 分才开跑。
- `concurrency` 排队（不取消）、`timeout-minutes: 20`。手动触发时可勾 `dry_run`：只同步与校验，
  不推分支、不开 PR 与 issue，摘要见运行页。
- 失败开 issue（标签 `sync-alert`，已有未关闭的就追加评论），恢复后自动关闭。协议漂移、
  内核版本与 Clash Core 不一致、需要人工审核的变更在**成功**的运行里也会开 issue——成功的
  运行没人会点开看。`validate.yml` 的每日定时运行失败、同步 PR 超过 24 小时没合并或没通过
  校验时，同样开 issue。

**凭据防泄**两层：GitHub 原生的 secret scanning + push protection 拦云厂商令牌一类；
它认不得代理分享链接、机场订阅 token 与 Shadowrocket 的 `ca-p12`，这些由
`check-config.py` 的 `check_secrets` 扫，CI 每次都跑，本地提交前跑一遍也能拦住。

`sources.txt` 必须独立存在：规则集收编后配置里只剩指向本仓库的 URL，
脚本再也无法从配置反推上游。

`sync-rules.py` 拉取后**全局去重** —— 同一条规则只保留首次出现的策略。「首次」按
`default.conf` `[Rule]` 里 `RULE-SET` 的先后算，与设备的匹配顺序一致；只处理完全
相同的规则，关键词、宽后缀这类「重叠而非重复」的规则仍由 `[Rule]` 顺序决定谁先命中。

> **更正**：之前按 `sources.txt` 的顺序去重，而设备按 `[Rule]` 匹配，两个顺序有
> 181 对前后颠倒——你在 `[Rule]` 里排的优先级对重复规则不起作用。切换后 15.8 万条里
> 有 66 条换组，逐条核对：多数是改对了（Tailscale 的 `ts.net` 与极路由后台改直连、
> 港台 B 站 IP 改走国外媒体、Minecraft 等游戏域名归游戏平台），逐条核对出 `snssdk.com`
> （抖音与 TikTok 共用）和 Apple TV 的 UA 需要例外；之后用真实日志重放又查出
> `digicert.com`、`akadns.net`、`xboxlive.com/.cn` 三处，都已写进 `exclude.txt`。

同时把 QuantumultX 的 `HOST-SUFFIX` 归一化为原生 `DOMAIN-SUFFIX`，并给**所有**
IP 类规则补上 `no-resolve`（见下文「DNS 泄漏」）。

`exclude.txt` 记录上游缺陷。收编后上游的错误也进了本仓库，手工删除会在下次同步时
被搬回，所以必须记在这里。当前三十余条（`sync-rules.py` 运行时会打印准确条数），
每条都有实测依据，按类别举例。
值以 `*.` 开头的按后缀匹配，例如 `DOMAIN-SUFFIX,*.cn,game` 剔除游戏集里所有 `.cn` 后缀：

- `DOMAIN-KEYWORD,jav` —— 误伤 `javascript.info`、`javadoc.io`
- `DOMAIN-SUFFIX,ms` —— `.ms` 是蒙特塞拉特国家域，非中国 gTLD
- `DOMAIN-SUFFIX,simility.com,reject-ads` —— PayPal 风控引擎，只从广告策略剔除
- `DOMAIN-SUFFIX,grok.com,twitter` —— Grok 属 X 旗下被 Twitter 集抢走，让 AI 集接管
- `DOMAIN-SUFFIX,stripe.com,ai` —— OpenAI 用 Stripe 收款，通用支付商不该进 AI 组
- `dns.weixin.qq.com.cn` 与 `101.124.19.122` —— 微信 HTTPDNS，被误判为广告，小程序因此打不开
- `openx` / `adform` / `adservice` / `adsystem` / `wixsite.com` / `m.suning.com` 关键词 ——
  误伤所有 Wix 站、苏宁移动站、openxlab.org.cn 等。主投放域名 anti-AD 都有精确后缀；
  关键词顺带拦住、却没有精确后缀的（各国家后缀的 `adservice.google.<cc>`、
  `servedbyopenx.com`、`adformdsp.net`）在 `default.conf` 广告段用更窄的规则补回
- `crl.microsoft.com` —— 证书吊销列表，拦掉会让证书校验失败
- `in.th` —— 泰国域名被归进了国内集
- `thunder` 关键词 —— 本意是迅雷，却把 thunderbird.net、warthunder.com 送去直连
- `smoot.apple.com` —— 被 AI 集顺带收走，抢在 iRingo 内联规则之前
- B 站国际版的 API 与 CDN —— 被收进国内媒体走直连
- 去重改按 `[Rule]` 顺序后的五处例外：`snssdk.com`（抖音与 TikTok 共用）、
  Apple TV UA，以及真实日志重放查出的 `digicert.com`（被巴哈姆特集收走）、
  `akadns.net`（Apple 推送被微软集收走）、`xboxlive.com/.cn`（下载 CDN 被游戏集收走）
- 游戏集的 `.cn` 后缀（29 条：暴雪国服、腾讯 Switch、英雄联盟、索尼中国等）——
  只在国内提供，却被默认走代理的游戏组抢在 `.cn` 直连之前

### 用真实内核验证 Clash 配置

`check-config.py` 只能用 Python 推测 mihomo 的行为。推测与内核之间有三类实测到的差距，
`check-mihomo.py` 用钉死版本的真实内核（版本号取自 `sync-modules.py` 的 `MIHOMO_REF`，
下载后核对 SHA-256，不符就拒绝运行；缓存里只留压缩包，每次使用前重新核对再解压，地理库按
发布页的 `.sha256sum` 核对）把它们补上：

- **正则引擎不同**：group filter 走 regexp2，Python 合法的 `(?P<n>…)` 它直接 panic。
- **配置项被移除却不报错**：`global-client-fingerprint` 在 v1.19 已删，内核只记一行
  `level=error`，退出码仍是 0。所以日志里除白名单外不许出现任何 warning / error。
- **规则集静默少载**：`mihomo -t` 不加载规则集，必须完整启动，再经 REST API 核对每个规则集
  的载入条数是否等于来源的条数。这是「规则静默消失，不报错」那一类故障。地理库（含 ASN 库）
  预先备好；取不到 ASN 库时含 `IP-ASN` 的规则会被丢掉。

`USER-AGENT` 规则只有 Stash 认，mihomo 会丢弃（目前 165 条）。它们留在 Stash 用的
`stash/*-classical.txt` 里；`clash.yaml` 内嵌 classical 时已经剔掉，所以日志里不许再出现任何
warning / error。

订阅用 `tools/fixtures/mihomo-nodes.yaml` 的假节点代替。domain / ipcidr 规则集取本地的
`mrs/*.mrs`（测的是这次提交的内容）；MRS 是二进制，按它的 `stash/` 源文件核对条数——转换丢了
条目或 `mrs/` 没跟着重新生成，都会在这里失败。classical 内嵌在配置里，按 payload 条数核对，
内容是否与 `stash/` 源文件一致由 `check-config.py` 逐条比对。配置里不带
控制器，测试时临时注入一个只绑 `127.0.0.1` 的。升级内核时改
`MIHOMO_REF`，再用 `python tools/check-mihomo.py --print-pins` 取各平台的官方 SHA-256 更新 `PINS`。
什么时候该升：`sync-modules.py` 每周对照 [clash.md/core](https://clash.md/core) 上 Clash Core
所基于的 mihomo 版本，与 `MIHOMO_REF` 不一致时在同步告警里提醒。

### 广告拦截

`reject-ads.list` 以 [anti-AD](https://anti-ad.net) 为主，10 万条。

引入原因：blackmatrix7 的 Advertising 系列按服务分类而非按广告网络，实测 19 个常见
广告域名只覆盖 4 个，换完整版 `Advertising`（781 条）也只到 2/15。anti-AD 同组覆盖
13/19，且对 LinkedIn、拼多多、QQ、GitHub、OpenAI、Google、Apple、支付宝、淘宝
九个正常服务 0 误伤。

**代价**：规则总量从 2.3 万涨到 12.3 万，iOS 端加载表现未在设备上验证。

`rule/*.list` 由脚本生成，**不要手改** —— 下次同步会覆盖。需要增补规则请写进
`config/default.conf` 的内联规则段（LinkedIn、拼多多、埋点拦截都在那里），
需要剔除上游规则请写进 `tools/exclude.txt`。

例外：`rule/ChinaDomains.list` 是手工维护的，不参与同步。

## 配置说明

`config/default.conf` 包含 47 个策略组、35 个规则集（全部托管于本仓库 `rule/`，
来自 70 个上游），合计 15.8 万条规则。上游为 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)
与 [anti-AD](https://anti-ad.net)。

### 节点分组

自动测速类分组（`♻️ 自动选择`、`🔯 故障转移`、`🔮 负载均衡`）与 6 个地区直连分组
使用 `policy-regex-filter` 按**节点名关键词**匹配订阅节点。
`policy-regex-filter` 与逆序环视 `(?<!...)` 已在设备上确认生效。

地区正则里的英文缩写一律用 `(?<![A-Za-z])XX(?![A-Za-z])` 包裹。裸写 `US` 在
`(?i)` 下会匹配 R**us**sia、A**us**tralia、Br**us**sels、Pl**us**，把俄罗斯和
澳洲节点混进美国组 —— 而 `🤖 AI 服务` 以地区直连组为首选、美国组是备选，落地混淆会直接触发风控。
同理不使用裸单字 `台` / `日` / `美`（会命中 烟台、台州、重置日、美食）。

某个地区直连分组为空，说明节点名不含该地区关键词，扩充对应正则即可。

直连线路分组是「地区 × 无中转」：只收节点自身直接落地的线路，排除前置 Cloudflare
的中转节点。中转节点出口是共享边缘 IP，支付风控与 AI 服务对它命中率高，长连接也
容易中断。`🤖 AI 服务` 以 `🇯🇵 日本直连` 为首选；`🚀 节点选择` 默认 `✅ 日本未送中`
（2026-12 起，见上方「2026-12 按实测调整默认出口」）。这里的「直连」与 `DIRECT` 策略无关。

**判据：节点名里单独出现的 `CTCU` 标签 = 中转。** 用机场订阅文件的真实传输方式核对过
（`network: ws` 即 Cloudflare 中转）：

| | 节点数 | 带裸 `CTCU` |
|---|---|---|
| 中转 | 15 | 15 |
| 直连 | 39 | 1（`🇬🇧英国伦敦02`，reality 直连，会被误排除） |

误排除是安全方向的错，只是少一个可用节点，不会把中转混进来。`CTCUCM` 是三网直连
标签，所以正则写成 `(?<![A-Za-z])CTCU(?![A-Za-z])`，只截单独的 `CTCU`。

> **更正**：最初版本（#1）把 `CTCU` 当成「美国直连」的正向条件，结果 `🇺🇲 美国直连`
> 选中的 5 个节点**全是中转**，`🇸🇬 狮城直连` 也混进 3 个。原先的
> `(?!.*(中转|中轉|隧道|转发|轉發))` 排除条件从未生效——这家机场的中转节点名字里
> 根本没有这些字。节点名本身看不出对错，所以这个错一直没被发现，直到拿真实数据对照。
>
> 同一段里「mihomo 走 RE2，`(?=` 得改写」也不对：mihomo 用的是 `dlclark/regexp2`
> （`adapter/outboundgroup/parser.go`），.NET 兼容，支持前后环视。所以三份配置
> 用的是同一条带环视的正则。

**这个判据只对当前机场的命名成立。** 换机场或机场改名后要重新核对：

```bash
python tools/check-direct.py 旧机场订阅.yaml
```

它只读订阅文件里每个节点的 `name` / `type` / `network` 三个字段，以 `network`
为真实依据检查三份配置里的分组。返回 1 的情形：直连组混进中转、任何组收进伪节点，
或直连组 / 被 select 组当默认首选的组筛出来为空——空的 url-test 组在 Shadowrocket
里只剩 DIRECT、在 mihomo 里只剩 COMPATIBLE，默认流量会悄悄直连。其余被引用的空组
只告警。Clash 的协议分组按节点真实 `type` 计算成员。订阅文件含服务器地址与凭据，
只在本地读取，不写出任何字段，也不进仓库——Clash Verge 的 `profiles` 目录里就有现成的。

`tools/check-config.py` 在 CI 里守结构：每个直连组必须带中转排除子句、不能把
`CTCU` 写成正向条件、三份配置的直连组必须一致。CI 拿不到私有订阅，所以真实数据
的核对只能靠上面那个本地工具。

可以一次传多份订阅，按合并后的节点核对——设备上装了几家就传几家。

### DNS 泄漏与 DNS 服务器

**所有 IP 类规则都带 `no-resolve`。** 缺一条就会泄漏：求值走到它时，域名要先经
本地（国内）DNS 解析才能判断 IP 归属。之前 `apple.list` 13 条、`china.list` 19 条、
`proxy.list` 56 条都缺——Apple 源取的是 QuantumultX 格式，IP 行不带这个修饰符，而
`check-config.py` 只查 `china.list` 且容忍 10% 缺失，所以一直通过。泄漏范围取决于
Shadowrocket 的求值方式：严格逐行时 `apple.list` 之后所有没被前面域名规则接住的域名
都会被解析；按手册「域名类的规则优先于 IP 类规则」则只有最终落到 FINAL 的会被解析。
现在 `sync-rules.py` 生成时强制补上，`check-config.py` 查全部文件、零容忍。

代价：域名层没覆盖到的国内站点不再有「解析后按 IP 判国内」的兜底，会落到 FINAL
走代理。用两份真实日志核对过，161 个域名里受影响的为 0；复核时抽查到的得物、唯品会、
贝壳、中通、快手 / 火山 CDN、飞书、kimi、豆包等 25 个已补进 `rule/ChinaDomains.list`。
发现别的国内服务走了代理，补进这个文件即可。

**`dns-server` 只放 DoH。** 手册原文是「并行查询，最先返回的结果将被采用」——
之前末尾的明文 `223.5.5.5` 并不是「DoH 失效时的兜底」，而是与 DoH 赛跑，而明文通常
更快，于是大部分解析走的是可被劫持的明文。现在用 IP 直连的 DoH（`https://223.5.5.5/dns-query`、
`https://1.12.12.12/dns-query`，免去解析 DoH 主机名本身）。真正的兜底是
`fallback-dns-server = system`，手册写的触发条件是「查询失败」「未返回有效响应」或
超过 2 秒。`router.asus.com` 这类只在局域网存在的名字，公共 DoH 会明确答 NXDOMAIN——
NXDOMAIN 算不算「查询失败」手册没写，也没在设备上验证，别指望靠它；进路由器后台
直接用路由器 IP。

**`hijack-dns` 覆盖国内公共 DNS。** 规则全带 `no-resolve` 之后，唯一还能绕过去的是
App 自己硬编码的明文 DNS：发往 `114.114.114.114:53`、`223.5.5.5:53`、
`119.29.29.29:53` 的查询按目的 IP 命中 `GEOIP,CN` 走直连，App 查的任何域名（包括
境外的）都以明文交给国内 DNS。之前只劫持了 `8.8.8.8` / `8.8.4.4` / `1.1.1.1` 三个
境外地址——恰好是不会泄漏的那一半（它们随 FINAL 走代理）。现在补齐 114、阿里、
腾讯 / DNSPod、百度、CNNIC、360 共 12 个国内地址，外加 Quad9、OpenDNS 等境外地址。
逐个列出而不写 `*:53`：社区手册只举了具体地址的写法，通配是否支持未经验证。
`check-config.py` 的 `check_hijack_dns` 会在国内地址缺失时报错。

**`skip-proxy` 只放规则本来就判直连的域名。** `skip-proxy` 在规则层之前生效，
命中即绕过，解析也脱离本配置的 DNS 设置。Surge 模板遗留的 `*.crashlytics.com`
在规则里归 `🛑 广告拦截`，放在这里等于让拦截失效，已移除。以前的检查只看 Apple
域名才一直没发现；现在 `check_skip_proxy` 对每个域名按规则求值，判拦截或判代理的
都报错。`captive.apple.com` 免于「不许 Apple 域名」那一条，但同样要过策略核对（见下文 Apple 一节）。

**自测用 ipleak.net 或 dnsleaktest.com。** 结果里只出现机场出口所在地的 DNS 为正常；
出现阿里、腾讯或本地运营商才是泄漏。`browserleaks.com` 被上游国内规则误收、会走直连，
测出来必然是国内 DNS——已在 `exclude.txt` 从国内策略剔除，现在随 FINAL 走代理，也能用了。

### IP 稳定性

`🤖 AI 服务` 的候选中**刻意不放** `🚀 节点选择` —— 它可间接指向 `🔮 负载均衡`，
导致每个请求换一次出口，会被 OpenAI 判定异常。AI 组以直连线路组打头，默认
`🇯🇵 日本直连`；不放 `🇭🇰 香港直连`，因为 OpenAI / Claude 都不对香港开放
（Gemini 已改走 `📢 谷歌服务`）；2026-12 起也不放 `🇸🇬 狮城直连`，见上方「2026-12 按实测调整默认出口」。

Netflix / Disney+ / HBO / Prime Video / Spotify / 巴哈姆特 / AbemaTV 把地区直连组
排在 `🚀` 之前，默认不落到它，`🚀` 只作备选（之前文档说「流媒体组不放 🚀」，
与实际不符）。TikTok / Twitch / 国外媒体 / PikPak 则以 `🚀` 打头、默认
跟随它——把 `🚀` 切到 `🔮 负载均衡` 时，它们也会跟着每请求换出口。
Netflix / Disney+ / Prime Video / Spotify 以 `🇯🇵 日本直连` 打头，HBO 仍以 `🇺🇲 美国直连` 打头（没有实测数据）。
以前四组都以美国打头，依据是节点名里的流媒体标签，2026-12 实测并不成立。
YouTube 例外：它与 `📢 谷歌服务` 一起以 `✅ 日本未送中` 打头并用 `policy-select-name`
强制——它是 Google 的服务，送中就没有 Premium / Music，与片库地区无关。

地区直连分组的测速间隔调为 `interval = 600, tolerance = 200` 抑制抖动。
要彻底稳定，选 `🔧 手动选择` 再点具体节点。
这组数值三份配置必须相同：生成器取自 `build-stash.py` 的 `AUTO_TEST` / `REGION_TEST`，
`default.conf` 手写，`check_test_params` 核对。Clash 那份曾在生成器里另写了一组 `300 / 50`，
而 `🤖 AI 服务` 默认就落在地区直连组上——容差小了出口更常跳，与本节的目的相反。
Clash 有一处不同：组从订阅取节点（`include-all`）时，组上的 `interval` 不起作用，所有组按订阅
`health-check` 的 300 秒一起测（mihomo 1.19.35 `adapter/outboundgroup/parser.go` 只把组的 url、
期望状态与 filter 注册进订阅的测速），`tolerance` 照样生效。

### 规则顺序

有几处是刻意安排的，改动时注意：

| 位置 | 原因 |
|---|---|
| 埋点 `REJECT-DROP` 在广告规则之前 | 否则用的是普通 REJECT，抑制不了重试风暴 |
| 广告 / 隐私规则靠前 | 拦截优先于分流，否则被后面的域名规则抢先命中 |
| AI 服务在 Global / Microsoft / Google 之前 | 否则 OpenAI、Copilot 会被宽泛规则集吞掉 |
| GoogleFCM 随 Google 走 📢 谷歌服务 | 国内直连连不上，推送整个失效（之前走 DIRECT 是错的） |
| AppleID 随 Apple 走 🍎 苹果服务 | 默认经 🚀 走代理，不是直连（两者已合并进同一个 `apple.list`，无先后可言） |
| Bing 在 Microsoft 之前 | 否则被 Microsoft 规则集吞掉走直连 |
| LinkedIn 在 `.cn` 与 `GEOIP,CN` 之前 | 国内 DNS 把 `linkedin.com` 解析到国内 IP，GEOIP 会误判成国内服务 |
| `jpush.cn` 的 `REJECT-DROP` 在广告规则与 `.cn` 之前 | `reject-ads.list` 也收了 `jpush.cn`，排在它后面就只是普通 REJECT，抑制不了重试；上游不收时还会被 `.cn` 当成国内服务放行 |
| 游戏 CDN 内联规则在 Steam / Blizzard 之前 | 见下 |
| BiliBiliIntl 在 BiliBili 之前 | 国际版需代理，国内版直连 |
| `adservice.google.` 关键词在 Google 之前 | anti-AD 的短关键词已剔除（误伤太多），各国家后缀的 adservice 靠它补回 |
| Google 系 AI 不进 `ai.list` | `ai.list` 排在 YouTube / Google 之前，上游的 `googleapis.com`、`apis.google.com` 宽后缀曾把 YouTube App 的 API、Google 登录与 FCM 抢进 AI 组；由 `exclude.txt` 从 ai 策略剔除，Gemini 集改映射到 📢 谷歌服务 |
| 游戏集不含 `.cn` 域名 | 游戏组排在 `.cn` 之前且默认代理，暴雪国服、腾讯 Switch 等会被拖去境外；由 `exclude.txt` 的 `DOMAIN-SUFFIX,*.cn,game` 剔除 |
| Speedtest 走直连 | 测本地真实带宽 |
| `china.list` + `GEOIP,CN` 在 FINAL 之前 | 域名规则先行，IP 兜底 |

这些约束由 `tools/check-config.py` 验证，破坏或标记缺失都会 FAIL：
- `ORDER` 核对位置（哪一行必须早于哪一行）；
- `MUST_ROUTE` 核对去向：每一行挑一两个关键主机，按 `[Rule]` 模拟首条命中，
  核对它最终落到哪个策略。模拟只覆盖域名类规则与规则集里的域名条目，`GEOIP`、
  `IP-CIDR`、`FINAL` 不在其中——`GEOIP,CN` 那半行只核对它的位置与策略（须为
  `🇨🇳 国内服务` 且带 `no-resolve`），不核对 IP 兜底的实际效果。

### QUIC

用 `[General]` 的 `block-quic = all-proxy`，不再用 `[Rule]` 里的
`AND,((PROTOCOL,UDP),(DST-PORT,443))`。

后者对所有连接生效，日志里 5990 条 QUIC 拒绝中相当一部分是国内 App 被迫回落
TCP，属于纯损失。而阻断 QUIC 的两个理由——绕过 TCP 侧规则匹配、流媒体解锁判定
不稳——只对代理连接成立。`all-proxy` 正好只管代理连接。

**Clash 没有这个开关**（clash.md 全站只有「写规则」一种做法），所以 `clash.yaml` 用子规则
做出同样的效果：第一条规则 `SUB-RULE,(AND,((NETWORK,UDP),(DST-PORT,443))),QUIC` 把 UDP/443
交给 `sub-rules` 里的 `QUIC`。它是主规则的逐条镜像——策略组的默认候选是 `DIRECT` /
`REJECT` 的保持原策略，其余一律换成 `REJECT`——所以直连流量的 QUIC 不受影响，代理流量回落
TCP，同一个域名的 TCP 与 QUIC 也不会被判去两条路。镜像由 `build-clash.py` 生成，
`check_derived_parity` 独立重算一遍核对。两点与 Shadowrocket 不完全相同：

- 判定按**默认候选**，不看 App 里的当前选择：把某个代理组手动切成 `DIRECT`，它的 QUIC
  仍被拒绝（回落 TCP，不影响使用）；把直连组切去代理，QUIC 会跟着走代理。
- Stash 那份这次没有动，仍没有任何 QUIC 屏蔽规则。

### 游戏下载为什么要单独拦

`🎮 游戏平台` 是代理优先（商店、社区、登录需要代理），但 `Steam.list` 与
`Blizzard.list` 内部混着下载 CDN 域名，整组走代理会把几十 GB 的游戏本体
拖进代理烧套餐。`SteamCN.list` 只覆盖国区 CDN，实测 `Steam.list` 里有 11 个
全球下载 CDN 域名不在其中（含 `steampipe.akamaized.net`、
`steamcdn-a.akamaihd.net`），Blizzard 另有 6 个（含主下载 CDN
`blzddist1-a.akamaihd.net`）。`Download.list`（已并入 `direct-global.list`）只收
下载工具，不含这些 CDN，救不了。

所以这 18 条域名（另加 Minecraft 的 5 个下载主机）以内联 `DOMAIN-SUFFIX` 规则
显式拦到直连，位置在游戏规则集之前。

### Apple 全量走代理

`🍎 苹果服务` 为代理优先，`AppleID` 也归入该组（不再单独直连）。

`apple.list` 现有 1869 条，已含 `apple.com` / `icloud.com` 全域后缀。早先它只有
41 条、没有全域后缀，大量 Apple 域名解析到国内 IP 后被 `GEOIP,CN` 判成国内服务走了
直连（日志实测 `ocsp2.apple.com` 286 次、`gs-loc-cn.apple.com` 169 次）。当时补的
12 条内联域名后缀加 `IP-CIDR,17.0.0.0/8`（Apple 独占段）仍保留，位置在 `china.list`
与 `GEOIP,CN` 之前，只作 `apple.list` 拉取失败时的保险。

**唯一例外**：`captive.apple.com` 保留在 `skip-proxy`。那是 WiFi 门户检测，
`skip-proxy` 在规则之前生效、直接绕过隧道；走代理会导致连不上酒店与机场热点。
Stash / Clash 没有 `skip-proxy`，所以 `[Rule]` 在 `apple.list` 之前另有一条
`DOMAIN,captive.apple.com,DIRECT`，它也在 `always-real-ip` / `fake-ip-filter` 里。
以前缺这一条，Stash / Clash 一直把它随 `🍎 苹果服务` 送去代理。

**APNs 推送单独成组**：`DOMAIN-SUFFIX,push.apple.com` 交给 `🔔 苹果推送`，默认直连，
排在 `apple.list` 之前。推送是一条长连接，随 `🍎 苹果服务` 走代理时，自动测速组一换节点
它就断线重连，表现为通知延迟或丢失；推送不分区，外区账号直连同样可用（clash.md「配置
最佳实践」的三份社区模板也把 Apple 推送拆成独立策略组）。想让它也走代理，在 App 里把这组
切到 `🚀 节点选择`。
直接用 IP 发起、没有域名的推送连接仍落到 `IP-CIDR,17.0.0.0/8` 随 `🍎 苹果服务`。

**代价**：

| 影响 | 后果 |
|---|---|
| App Store 下载 | 应用动辄几百 MB，全走机场流量 |
| iCloud 备份 / 照片同步 | 流量可能很大 |
| Apple ID 登录 | 走代理易触发二次验证 |
| 中国区 iCloud | 服务器在云上贵州，代理反而更慢 |

要回退某一项，把对应域名单独加一条 `DIRECT` 规则，位置放在这批规则之前即可。

### WebRTC 防泄漏

```
stun-response-ip = 1.1.1.1
stun-response-ipv6 = ::1
```

浏览器与部分 App 通过 STUN 探测公网地址，那条路径不经过代理，是绕过隧道
暴露真实 IP 的经典途径。开启后 STUN 只能拿到固定假值。

**代价**：P2P 打洞失败。FaceTime、微信视频、腾讯会议、Discord 语音会被迫
走中继，接通变慢、质量下降，个别情况连不上。遇到通话问题就注释掉这两行，
立即恢复，不需要改别处。

`stun-response-ip` / `stun-response-ipv6` 仅 Shadowrocket 支持，mihomo / Clash 无对应字段。
在 Clash for Apple 上若选到不支持 UDP 的节点，或网页调用直连的国内 `.cn` STUN 服务器，
可在 **更多 › 客户端设置 › UDP 兜底** 开启「拒绝 QUIC」或「拒绝所有走不了代理的 UDP」
（Apple TV 无此开关）。

### 已知不确定项

`[General]` 中的 `private-ip-answer` 语义未在设备上验证。若国内域名解析异常，
优先注释该行排查。

引入 anti-AD 后规则总量从 2.3 万涨到 12.3 万，iOS 网络扩展的加载表现未在设备上
验证。若出现启动慢或内存告警，从 `tools/sources.txt` 移除 anti-AD 一行后重跑同步即可。
Clash 那份的 domain / ipcidr 规则集已改用 MRS，正是为了这一点（见「Clash for Apple / Clash Verge」）。

`clash.yaml` 里按 clash.md 文档与 mihomo 1.19.35 源码改的几处，同样没有在设备上验证：

- **IPv6**：`ipv6: true` 之后隧道才接管 IPv6。验证：蜂窝网络下连上 Clash，Safari 打开
  `https://[2606:4700:4700::1111]/cdn-cgi/trace`，`ip=` 不应是你的真实 IPv6（改之前会是）。
  若直连或节点连接因此出问题，把顶层 `ipv6` 改回 `false`（代价是回到「IPv6 连接绕过 Clash」）。
- **QUIC 子规则**：被拒绝的 UDP/443 靠客户端自己超时后回落 TCP，回落要多久取决于 App。
  若某个走代理的 App 首次加载明显变慢，这里最可疑。
- **`IP-ASN`**：内嵌的 classical 规则里有 7 条（telegram 5 / meta 1 / china 1；`ai` 的 2 条已在
  `exclude.txt` 剔除）。按 clash.md「通用配置」，iPhone、iPad 与 Mac 在 `geo-auto-update: true` 下
  会从 `geox-url.asn` 自动更新，仅 Apple TV 固定用 App 自带资源；首次启动尚未更新完时可在 App
  的「资源」页确认 ASN 库已就绪，否则这 7 条暂不生效（Telegram 的 IP 段另有 `telegram-ipcidr` 接着，影响有限）。
- **`GEOSITE,CN`**：依赖 App 备好的 GeoSite 数据。它只接「本来会落到兜底」的域名，
  误判时在 `default.conf` 里它之前的任意位置加一条显式规则即可压过。
- **订阅 `proxy: DIRECT`**：订阅域名在当前网络直连不通时订阅更新会失败，改成另一家订阅的
  节点或组名。

### MITM

`enable = true`。这里若写 false，每次拉取配置都会把 App 内的开关按回去，
表现为模块间歇性失效。

`hostname` 现在有十个域名：`*.g.cn` / `*.google.cn`（跳转重写）、
`configuration.ls.apple.com` 与 `gspe35-ssl.ls.apple.com`（iRingo MapKit）、
六个 `news-*.apple.com`（iRingo News）。App 内另装的模块用
`hostname = %APPEND% xxx` 追加，会并入而非替换本列表。

**列表越小越好**——每多一个域名就多一份明文流量被解密。
`check-config.py` 会核对 `[URL Rewrite]` 与 `[Script]` 里每个 pattern 涉及的
域名是否都在 `hostname` 中：不在就是永不触发的死代码，这正是当初
`g.cn` 那两条重写被删掉的原因。

自托管的 `module/adblock-rewrite.sgmodule` 会再解密 902 个域名。
做成独立模块而非写进配置，就是为了出问题能一键关掉。

证书需在 App 内生成并**在系统里信任**：

设置 → 证书 → 生成新的 CA 证书 → 安装 → 系统「通用 → 关于 → 证书信任设置」中启用

## 关于敏感信息

本仓库**不包含**任何真实的服务器地址、密码或机场订阅链接。

`[Proxy]` 段留空，节点通过 App 内订阅添加即可自动并入各策略组。若要保存本地节点，
复制一份命名为 `*.local.conf` 或 `*.private.conf` —— 这两类文件名已在
`.gitignore` 中排除，不会被提交。

MITM 的 `ca-passphrase` 与 `ca-p12` 是本机私钥，同样不要入库。

仓库是公开的，凭据一旦提交就已泄漏——删掉文件补救不了，只能轮换。所以有两道防线：
`check-config.py` 的凭据扫描（代理分享链接、URL 内嵌口令、MITM 私钥、controller `secret`、
订阅 / 口令参数、UUID；输出已脱敏），扫描范围是「这次提交会带上的文件」，即已跟踪的加上
未跟踪却没被 `.gitignore` 挡住的，所以**提交前本地跑一遍**就能拦住；以及 GitHub 的
secret scanning 与 push protection（只认云厂商 / 令牌格式，认不得代理链接，是补充）。
