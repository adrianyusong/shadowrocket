#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成完整 mihomo YAML —— 给 Clash for Apple / Clash Verge 用。

与 build-stash.py 的区别：
  Stash 那份是「覆写」(.stoverride)，靠 #!replace 往订阅上打补丁；
  这份是**完整配置**，因为 clash.md 文档明确要求把覆写合并成标准 mihomo YAML
  （"consolidate override files into a clear mihomo YAML configuration"）。

策略组、地区正则、测速参数、伪节点排除词全部从 build-stash.py 导入，避免两份配置漂移。
domain / ipcidr 规则集引用 mrs/ 下的 MRS（tools/build-mrs.py 从 stash/ 转换），
所以顺序是 build-stash.py → build-mrs.py → 本脚本。

规则仍由 default.conf 的 [Rule] 逐行翻译。Clash 独有的只有三处，都在本文件里
显式声明，check-config.py 的 check_derived_parity 逐项核对、不许多出别的：
  * QUIC_ENTRY     开头的子规则入口，把 UDP/443 交给 sub-rules 里的镜像规则；
  * GEOSITE_RULE   GEOIP,CN 之前的域名兜底；
  * 只含 USER-AGENT 的 classical 集不引用（内核一条都不认，见 classical_payload）。

协议分组在这里是可行的（Stash 上不行）——见 PROTOCOLS 处的注释。
按服务本身测速的分组（Netflix / Disney+ / Spotify）也只有这份有——见 SERVICE_CHECKS。
"""
import importlib.util
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'config', 'clash.yaml')
STASH_DIR = os.path.join(ROOT, 'stash')
MRS_DIR = os.path.join(ROOT, 'mrs')

# 从 build-stash.py 取常量：策略映射、地区正则、直连线路只有一份定义。
_spec = importlib.util.spec_from_file_location(
    'bs', os.path.join(ROOT, 'tools', 'build-stash.py'))
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)

BASE = bs.BASE
MRS_BASE = BASE.rsplit('stash/', 1)[0] + 'mrs/'
TEST_URL = bs.TEST_URL
# 测速只认 204。不写 expected-status 时 mihomo 接受任何状态码
# （common/utils/ranges.go 的 IntRanges.Check：区间为空即通过），出口被劫持、
# 返回 200 登录页或 302 跳转的节点也会被判为可用，自动组还可能选中它。
# TEST_URL 是 generate_204，正常出口必定回 204。
EXPECTED_STATUS = '204'

# 局域网与保留网段（direct），以及手写维护、不随每周上游同步变动的国内核心域名表（ChinaDomains）
# 绝不依赖远程代理拉取（冷启动、节点全挂或 tvOS 清缓存时仍能零依赖直连）。
ALWAYS_INLINE_SLUGS = ('direct', 'ChinaDomains')
# 条数不超过此阈值的微型 domain / ipcidr 集直接内嵌（type: inline），省去为几条规则各开一个远程请求。
INLINE_MAX_RULES = 50

# 嗅探跳过私网与保留网段：纯 IP 访问内网设备时无需等待嗅探读缓冲。
SNIFFER_SKIP_DST = (
    '127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16',
    '100.64.0.0/10', '169.254.0.0/16', 'fc00::/7', 'fe80::/10',
)

# IP 直连的国内 DoH，免去用明文 UDP 53 解析 DoH 主机名本身（与 default.conf 对齐）。
DOH_SERVERS = (
    'https://223.5.5.5/dns-query',
    'https://1.12.12.12/dns-query',
)

# mihomo 的全部节点协议（constant/adapters.go 的 AdapterType.String()）。
# 注意大小写形式：group 层的 exclude-type 比较的是 p.Type().String()，
# 不是配置里的 type: 值。EqualFold 让 hysteria2/Hysteria2 能对上，
# 但 ss ≠ Shadowsocks、ssr ≠ ShadowsocksR——照抄网上的 "ss|ssr|..."
# 在 group 上排不掉 SS 节点。这里一律用 AdapterType 名。
# 漏掉任何一个类型，它就会漏进**全部**协议分组——因为分组是靠
# 「排除其余所有类型」实现的，而且同样不报错。
# 首次写这份清单时一口气漏了 8 个（Sudoku / Masque / TrustTunnel /
# ShadowQuic / OpenVPN / Tailscale / ZeroTier / GostRelay），是 Shadowrocket
# 2.2.92 加入 Sudoku 才暴露出来的。tools/sync-modules.py 会拉 Clash Core 所基于的
# mihomo 版本（v1.19.35）比对，漏了在 CI 摘要里告警（不阻断同步）。
# EasyTier 从 mihomo v1.19.31 起进了稳定版。Clash for Apple 只在 Mac 上实现它，
# iPhone / iPad / Apple TV 保留节点但拒绝连接。
# NaiveProxy（Naive）从 Clash for Apple 1.0.22 与 mihomo v1.19.36 起支持，提前列入预留。
ALL_TYPES = ['Shadowsocks', 'ShadowsocksR', 'Snell', 'Socks5', 'Http',
             'Vmess', 'Vless', 'Trojan', 'Hysteria', 'Hysteria2',
             'WireGuard', 'Tuic', 'Ssh', 'Mieru', 'AnyTLS', 'Sudoku',
             'Masque', 'TrustTunnel', 'Naive', 'ShadowQuic', 'OpenVPN',
             'Tailscale', 'ZeroTier', 'EasyTier', 'GostRelay']

# 内置出站。它们不是节点协议，上面那份清单也就一直没收——但 mihomo 的
# adapter/parser.go 允许在 proxies 里用 type: direct / dns / reject / rematch 声明
# 它们（clash.md「内置出站」也这么写），订阅里带一个这样的条目，include-all 就会把它
# 收进来。直连伪节点延迟最低，进了 url-test 组会被选中，整组流量悄悄直连——与
# default.conf 用「直连 / DIRECT」按名字排除的是同一种东西，这里按类型排，不看名字。
# 所有 include-all 的组都带上；名字同样取自 AdapterType.String()，
# tools/sync-modules.py 的 NON_PROXY_TYPES 是同一批（那边多一个兜底的 Unknown）。
BUILTIN_TYPES = ['Direct', 'Reject', 'RejectDrop', 'Compatible', 'Pass',
                 'PassRule', 'Rematch', 'Dns']

# 协议分组。Stash 上做不到（exclude-type 被静默忽略，Hy2 会混进 VLESS 组），
# mihomo 的 adapter/outboundgroup/groupbase.go:211 实现了它，所以这里能做。
# 没有 include-type，只能反着排除其余全部类型。
#
# 只列订阅里确实有的协议。筛完为空的组在 mihomo 里只剩 COMPATIBLE（等同 DIRECT），
# 挂在 🚀 / 🤖 上就是一个标着协议名、实际直连的开关。
# 旧机场只有 vless 与 hysteria2。🔒 ANYTLS 只收得到落云的节点（落云以 anytls 为主，
# 另有 1 个 vless、2 个 hysteria2；它的 5 个 vmess 全是公告伪节点），落云不再使用后
# 是空组，2026-12 删除。有真实 vmess / trojan / anytls 节点后把下面对应的行加回，
# 并用 tools/check-direct.py 核对（它会按节点真实 type 算出每个协议组的成员）。
#   ('🧩 VMESS 节点',  'Vmess'),
#   ('🐴 TROJAN 节点', 'Trojan'),
#   ('🔒 ANYTLS 节点', 'AnyTLS'),
PROTOCOLS = [
    ('🔐 VLESS 节点',  'Vless'),
    ('⚡ HY2 节点',    'Hysteria2'),
]

# 按服务本身测速的分组（Clash 独有）。
# 地区直连组只测 www.gstatic.com，分不出「连得上 gstatic、却连不上这个服务」的节点。
# 良心云 2026-12-08 逐节点实测（桌面端 node-test 的 2026-12-08-services-rest.json、
# -us-uk-services.json、-spotify-us-r2.json：45 个节点用浏览器大小的握手连 20 个常用站点）：
#   - Netflix / Disney+：日本、台湾的节点连得上；香港、新加坡、美国、英国全部连不上——
#     其中连得上 gstatic 的照样会被只测 gstatic 的组选中；
#   - Spotify：日本全部、美国01-05|流媒体（hysteria2）连得上；美国洛杉矶01-02（vless）的
#     网页、API、登录被切断或超时，只有图片与音频 CDN 通；
#   - 🇺🇲 美国直连 的 7 个节点里，美国01-04 与洛杉矶01-02 连 gstatic 会被切断（连 Cloudflare
#     正常），只测 gstatic 时这组实际只剩美国05 一个可选。
# 下面每组与对应的地区直连组收同一批节点（filter 相同），只把测速地址换成服务自己的，
# 连不上该服务的节点在 url-test 里被跳过。
#   - Netflix：HEAD 回 405（GET 才回 302），期望状态收 405；200 / 301 / 302 预留给 Netflix
#     哪天开始正常回应 HEAD。这只验得出「连得上」，验不出片库。
#   - Disney+、Spotify（apresolve.spotify.com 是客户端查连接点用的地址）：HEAD 回 200，只认 200。
# 测速地址一律 https：开了统一延迟后内核连发两次 HEAD，http 地址被机场劫持时第二次会超时，
# 好节点被误判。全部节点都判定失败时 url-test 退回组里第一个节点，不会变成直连。
# 每组排在 select 组里它的地区直连组前面：地区直连组是默认出口时，它就成了默认出口；
# 地区直连组原样留着，可以手选。check-config.py 的 check_clash_service_groups 逐项核对。
SERVICE_CHECKS = [
    # (组名, 节点与这个地区直连组相同, 测速地址, expected-status, 放进这些 select 组)
    ('🇯🇵 日本直连 (Netflix)', '🇯🇵 日本直连', 'https://www.netflix.com/', '200/301/302/405',
     ('🎥 NETFLIX',)),
    ('🇯🇵 日本直连 (Disney+)', '🇯🇵 日本直连', 'https://www.disneyplus.com/', '200',
     ('🎬 DISNEY+',)),
    ('🇯🇵 日本直连 (Spotify)', '🇯🇵 日本直连', 'https://apresolve.spotify.com/', '200',
     ('🎧 SPOTIFY',)),
    ('🇺🇲 美国直连 (Spotify)', '🇺🇲 美国直连', 'https://apresolve.spotify.com/', '200',
     ('🎧 SPOTIFY',)),
]

# 订阅测速的时限（毫秒，内核默认 5000）。上面 Netflix / Disney+ 两组经日本节点握手到网站，
# 十次约有一次超过 4.5 秒、最慢近 6 秒（12-08 实测）。内核要在时限内做完「建连接 + 两次 HEAD」：
# 5 秒时每轮 11 个节点只有 5–10 个通过，10 秒内两边 44 次全部完成。
# 只能写在订阅的 health-check 上：组用 include-all 从订阅取节点时，mihomo 只把组的
# url / expected-status / filter 注册进订阅的测速（addTestUrlToProviders），
# 组上的 timeout、lazy 不生效。
HC_TIMEOUT = 10000
# 订阅定时更新间隔（秒）：按 clash.md「配置最佳实践」取 21600（6 小时），减少 iOS 后台唤醒与机场接口限流。
PROVIDER_INTERVAL = 21600

# ---- Clash 独有的规则 ----
# QUIC 屏蔽。Shadowrocket 用 [General] 的 block-quic = all-proxy 只挡走代理的 UDP/443；
# Clash for Apple 没有对应开关（clash.md 全站只有「写规则」这一种做法：路由规则页与
# 子规则页的示例都是拒绝 UDP/443）。一条全局的 AND,((NETWORK,UDP),(DST-PORT,443)),REJECT
# 会殃及国内直连——default.conf 当初弃用它正是这个原因。所以把 UDP/443 交给一份
# 子规则：它是主规则的逐条镜像，默认走代理的策略换成 REJECT，默认直连 / 拦截的照旧。
QUIC_SUBRULE = 'QUIC'
QUIC_ENTRY = 'SUB-RULE,(AND,((NETWORK,UDP),(DST-PORT,443))),' + QUIC_SUBRULE
# 镜像里保持原策略的条件：策略本身、或策略组的默认候选（第一项）是这三者之一。
KEEP_POLICIES = ('DIRECT', 'REJECT', 'REJECT-DROP')

# 域名层的最后兜底，插在 GEOIP,CN 那一段之前。见 clash_rule_lines 里写进产物的注释。
GEOSITE_RULE = 'GEOSITE,CN,🇨🇳 国内服务'
GEOSITE_BEFORE = 'GEOIP,CN,🇨🇳 国内服务,no-resolve'

# classical 规则集里 mihomo 认不得的类型。Stash 认 USER-AGENT，所以它们留在共用的
# stash/*-classical.txt 里；Clash 这份内嵌时剔掉，否则每次载入都是一行告警。
UNSUPPORTED_CLASSICAL = ('USER-AGENT',)


def q(s):
    """YAML 双引号字符串。正则里的反斜杠必须转义。

    不转义的话 YAML 会把 \\. 当成转义序列而报 unknown escape character。
    与 build-stash.py 的 q() 保持一致。
    """
    return '"%s"' % s.replace(chr(92), chr(92) * 2).replace('"', chr(92) + '"')


def stash_lines(slug, kind):
    """stash/<slug>-<kind>.txt 里的非空非注释规则行，原样、按原顺序。"""
    path = os.path.join(STASH_DIR, '%s-%s.txt' % (slug, kind))
    out = []
    for ln in io.open(path, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        out.append(ln)
    return out


def classical_payload(slug):
    """stash/<slug>-classical.txt 里 mihomo 认得的规则行，原样、按原顺序。"""
    return [ln for ln in stash_lines(slug, 'classical')
            if ln.split(',', 1)[0].strip() not in UNSUPPORTED_CLASSICAL]


def should_inline(slug, kind):
    """是否将规则集直接内嵌进 clash.yaml（type: inline）。

    classical 没有 MRS；局域网 direct 与手写维护的国内核心域名表 ChinaDomains
    绝不依赖远程拉取；微型集（<= INLINE_MAX_RULES）直接内嵌，避免为几条规则各开一个远程请求。
    """
    return (kind == 'classical'
            or slug in ALWAYS_INLINE_SLUGS
            or len(stash_lines(slug, kind)) <= INLINE_MAX_RULES)


def inline_payload(slug, kind):
    """内嵌规则集的 payload 列表。"""
    return classical_payload(slug) if kind == 'classical' else stash_lines(slug, kind)


def clash_kinds():
    """slug -> Clash 实际引用的 behavior 列表，供 emit_rules 展开 RULE-SET。

    与 Stash 的差别只有一处：classical 剔掉 USER-AGENT 后一条不剩的（目前是
    apple-media / bahamut / disney / hbo）整份不引用。那几条 RULE-SET 在 mihomo 上
    本来就什么都匹配不到，留着只是多一个空规则集。
    """
    kinds = {}
    for _policy, slug in bs.POLICIES:
        for kind in ('domain', 'ipcidr', 'classical'):
            if not os.path.exists(os.path.join(STASH_DIR, '%s-%s.txt' % (slug, kind))):
                continue
            kinds.setdefault(slug, [])
            if kind == 'classical' and not classical_payload(slug):
                continue
            kinds[slug].append(kind)
    return kinds


def split_policy(rule):
    """把一条规则拆成 (策略之前的各段, 策略, 尾部修饰符)。"""
    parts = [x.strip() for x in rule.split(',')]
    mods = []
    while len(parts) > 2 and parts[-1] == 'no-resolve':
        mods.insert(0, parts.pop())
    return parts[:-1], parts[-1], mods


def quic_mirror(rules, first):
    """主规则 -> QUIC 子规则。first: 策略组名 -> 它的默认候选（第一项）。"""
    out = []
    for r in rules:
        if r == QUIC_ENTRY:
            continue
        head, pol, mods = split_policy(r)
        keep = pol in KEEP_POLICIES or first.get(pol) in KEEP_POLICIES
        out.append(','.join(head + [pol if keep else 'REJECT'] + mods))
    return out


def clash_rule_lines(kinds):
    """rules: 段的输出行（含注释）：default.conf 的翻译，加 Clash 独有的两条。"""
    lines = []
    bs.emit_rules(lines.append, kinds)

    anchor = '  - ' + GEOSITE_BEFORE
    if lines.count(anchor) != 1:
        raise SystemExit('default.conf 的 [Rule] 里找不到唯一的 %s，GEOSITE,CN 无处可插'
                         % GEOSITE_BEFORE)
    i = lines.index(anchor)
    while i > 0 and lines[i - 1].startswith('  #'):      # 插在 GEOIP 那段注释之前
        i -= 1
    lines[i:i] = [
        '  # GEOSITE,CN（Clash 独有）：域名层的最后兜底。上面的列表没覆盖到的国内域名原本',
        '  # 会落到 MATCH 走代理，只能发现一个往 rule/ChinaDomains.list 补一个。clash.md',
        '  # 「配置最佳实践」的社区模板直接用 GEOSITE,CN；iOS / tvOS 上它是 App 备好的预编译资源。',
        '  # 排在 proxy 规则集之后：只改变「本来会落到兜底」的域名的去向，不与任何显式规则抢。',
        '  # 代价：这部分域名在 Clash 上直连，在 Shadowrocket / Stash 上仍走代理——',
        '  # 三份配置唯一一处有意的分流差异。',
        '  - ' + GEOSITE_RULE,
    ]

    head = [
        '  # ============ QUIC（Clash 独有）============',
        '  # Shadowrocket 用 block-quic = all-proxy 只挡走代理的 UDP/443，Clash for Apple 没有',
        '  # 这个开关，clash.md 的做法是写规则。UDP/443 一律先进子规则 %s（文件末尾的' % QUIC_SUBRULE,
        '  # sub-rules）：它是下面全部规则的镜像，默认走代理的换成 REJECT，默认直连的照旧。',
        '  # 所以国内直连的 QUIC 不受影响，代理流量回落 TCP。必须是第一条。',
        '  - ' + QUIC_ENTRY,
    ]
    return head + lines


def rules_of(lines):
    return [x[4:] for x in lines if x.startswith('  - ')]


def main():
    # 同 build-stash.py：Windows 主控台默认 cp1252，印中文会抛 UnicodeEncodeError。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except AttributeError:
            pass
    out = []
    A = out.append

    A('# Clash for Apple / Clash Verge 完整配置')
    A('# 由 tools/build-clash.py 生成，请勿手改——下次同步会覆盖。')
    A('# https://github.com/adrianyusong/shadowrocket')
    A('# 字段按 clash.md（Clash Core v1.19.35-clash.2，基于 mihomo 1.19.35）的说明取舍。')
    A('#')
    A('# ============================================================')
    A('# 这是模板，不是可直接订阅的地址。')
    A('#')
    A('# 下面 proxy-providers 的 url 是占位符，直接订阅本文件会得到')
    A('# 「DNS lookup failed / Provider airport」——占位域名本就解析不了。')
    A('#')
    A('# Clash for Apple：')
    A('#   1. 下载本文件，在配置库的「添加配置」里选「导入文件」')
    A('#   2. 点这份配置的 ⓘ（Mac 单击配置），打开「代理集合 › airport › 链接」，')
    A('#      粘贴你的 Clash 格式订阅地址并保存（不受配置大小限制）')
    A('#   3. 只有要启用多机场（取消 airport-b / cf 注释）时，才需用「编辑源码」')
    A('#      或先在电脑上改好再导入')
    A('#   ※ 若把填好订阅的本文件放进私有仓库再按 URL 订阅：Clash for Apple 对 URL 配置')
    A('#     默认套用内置「默认规则」（rules=default），会丢弃本文件的 dns、策略组与规则——')
    A('#     须在配置详情把「规则方案」改为「原始配置」（Apple TV 为「规则 › 配置自带规则」），')
    A('#     或用 hako://install-config?rules=original&url=<URL编码后的地址> 导入。')
    A('# Clash Verge 直接改本地文件即可。')
    A('#')
    A('# 订阅地址等同凭据：本地改过的文件存成 *.local.yaml（已在 .gitignore 排除），别提交。')
    A('# ============================================================')
    A('#')
    A('# 这份配置只管节点、分组、DNS 与规则。URL 重写去广告、iRingo 这类要解密 HTTPS')
    A('# 的功能，在 Clash for Apple 里用「模块」：配置库 ›「模块」粘贴')
    A('# module/adblock-rewrite.sgmodule 或 iRingo 的 .sgmodule 链接，再按提示安装并')
    A('# 信任「Clash 模块证书」。Apple TV 不支持模块。')
    A('')

    # ---- 基础 ----
    # 不写 mixed-port / allow-lan / find-process-mode：
    #   - 本地代理端口在 clash.md 的字段表里是 Advanced：Packet Tunnel 收全部流量，
    #     正常使用用不到它；Clash Verge 的端口与局域网共享归 GUI 管，写了也会被盖掉。
    #   - find-process-mode 在 iOS / tvOS 固定关闭；macOS 默认 strict，只在有进程规则时才查。
    #     写 off 只会让 Mac 上日后加的进程规则静默失效。
    # 不要再写 global-client-fingerprint：mihomo v1.19 已移除它，内核只记一行
    # level=error、配置不生效。要指纹只能在节点上设 client-fingerprint。
    A('mode: rule')
    A('# 日常用 warning（clash.md「配置最佳实践」）：info 级每条连接记一行。排查时把这里')
    A('# 临时改回 info，或直接用外部控制器的 /logs?level=info 订阅——mihomo 的日志事件是')
    A('# 先发布、再按这里的级别决定要不要落盘，订阅端按请求里的 level 过滤，不受这里影响。')
    A('log-level: warning')
    A('# 写 true 是为了让隧道接管 IPv6，不是为了让 App 用上 IPv6。clash.md「TUN 与网络接入」：')
    A('# ipv6 为 false 时隧道不接管 IPv6——在有 IPv6 的网络（多数蜂窝网络）上，直接用 IPv6')
    A('# 地址发起的连接整个绕过 Clash：不匹配规则、不走代理、不拦截。受影响的是自带解析')
    A('# （HTTPDNS / DoH）或内置 IPv6 地址的 App，例如 Telegram。')
    A('# App 照样拿不到 IPv6 地址：下面 dns.ipv6 保持 false，不回 AAAA。')
    A('# 副作用：Clash 自己直连时可能用 IPv6（与不开代理时系统的行为一致）；连节点仍优先')
    A('# IPv4，见 proxy-providers 的 override.ip-version。')
    A('ipv6: true')
    A('# 统一延迟基准：扣掉握手耗时再比较，否则 Hy2 会因为握手快而虚高。')
    A('# Clash for Apple 不写也默认开启；写明是给默认关闭的其他 mihomo 客户端。')
    A('unified-delay: true')
    A('tcp-concurrent: true')
    A('# TCP 保活：连接空闲 keep-alive-idle 秒后开始探测，之后每 keep-alive-interval 秒一次。')
    A('# 不写 idle 时 mihomo 用 Go 的默认值（约 15 秒），手机上每条空闲连接 15 秒就开始唤醒')
    A('# 射频，费电。300 秒仍短于常见运营商 NAT 的空闲超时；若遇到长连接（推送、IM）')
    A('# 掉线，删掉 idle 这一行即恢复原状。')
    A('keep-alive-idle: 300')
    A('keep-alive-interval: 30')
    A('')
    A('# 外部控制器不写在这里：这是公开模板，照抄的人不改就等于把控制 API 开到局域网。')
    A('# 要从电脑看连接与日志，用 App 自带的：更多 › 客户端设置 › 外部控制器 →「局域网」')
    A('# （全程 HTTPS，密钥与证书由 App 生成），再用 tools/tail-clash.py 连，')
    A('# 页面上显示的证书指纹填进 --fingerprint。')
    A('')
    A('# 地理库自动更新（clash.md「通用配置」）：iPhone、iPad 与 Mac（以及 Clash Verge 等桌面')
    A('# mihomo 客户端）在 geo-auto-update: true 下均按 geo-update-interval 从 geox-url 自动更新')
    A('# （含 ASN 库）；只有 Apple TV（tvOS）不支持这几项，固定使用 App 自带资源。')
    A('# 规则里用到地理库的有三处：GEOIP,CN、GEOSITE,CN，以及 classical 集里的 IP-ASN')
    A('# （telegram / meta / china 共 7 条）。首次启动尚未完成更新时，可在 App 的「资源」页')
    A('# 确认 ASN 库已就绪，否则那几条 IP-ASN 暂不生效。')
    A('#')
    A('# GeoIP 数据库默认从 GitHub raw 拉，17 MB 直连几乎必定超时，')
    A('# 表现是 [GEO] can.t download GeoIP database file: context deadline exceeded，')
    A('# 而且不影响启动——规则静默按旧库匹配。改用 jsDelivr 镜像。')
    A('# 注意 ASN 的文件名是 GeoLite2-ASN.mmdb，写成 asn.mmdb 会 404。')
    A('geo-auto-update: true')
    A('geo-update-interval: 24')
    A('geox-url:')
    for k, fn in [('geoip', 'geoip.dat'), ('geosite', 'geosite.dat'),
                  ('mmdb', 'country.mmdb'), ('asn', 'GeoLite2-ASN.mmdb')]:
        A('  %s: https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@release/%s'
          % (k, fn))
    A('')
    A('profile:')
    A('  # 记住手动选择的节点，配置更新后不被重置。')
    A('  store-selected: true')
    A('  store-fake-ip: true')
    A('')

    # ---- sniffer ----
    # 端口与 skip-domain 照 clash.md 的示例。HTTP 原先是 8080-8880：嗅探先等客户端
    # 发第一个字节（最多 1 秒），那一段里服务端先说话的协议每条连接都白等，
    # 同一目标失败 6 次后才被跳过（component/sniffer/dispatcher.go）。
    A('# 域名嗅探：只补「没有域名」的连接。走 fake-ip 的连接自带 DNS 查询时的域名，')
    A('# 嗅探不会碰它们；用得上的是自带 DoH 的浏览器、用 HTTPDNS 的国内 App、')
    A('# 写死 IP 的连接——没有它，这些连接只能落到 GEOIP 判定。')
    A('sniffer:')
    A('  enable: true')
    A('  # mihomo 默认就是 true，写明是与 clash.md 的示例对齐。')
    A('  parse-pure-ip: true')
    A('  # 嗅探到的域名只用于规则匹配，不改写连接目标。域名规则读的是嗅探结果')
    A('  # （Metadata.RuleHost），与这个开关无关；改写目标反而会丢掉 App 自己')
    A('  # 选好的 IP（HTTPDNS），Host 头与 IP 对不上时还会连错地方。')
    A('  override-destination: false')
    A('  sniff:')
    A('    HTTP:')
    A('      ports: [80, 8080]')
    A('    TLS:')
    A('      ports: [443, 8443]')
    A('    QUIC:')
    A('      ports: [443]')
    A('  skip-domain:')
    A('    - "+.lan"')
    A('    - "+.local"')
    A('    - "Mijia Cloud"')
    A('    - "+.push.apple.com"')
    A('  # 纯 IP 访问内网设备时跳过嗅探读缓冲（避免服务端先发包协议白等超时）。')
    A('  skip-dst-address:')
    for cidr in SNIFFER_SKIP_DST:
        A('    - %s' % q(cidr))
    A('')

    # ---- DNS ----
    # 不写 dns.listen：它另开一个 TCP/UDP DNS 服务，代理认证、allow-lan、控制器 secret
    # 都不保护它（clash.md「配置与访问保护」）；Packet Tunnel 与 TUN 的 dns-hijack 也
    # 用不到它。原先的 0.0.0.0:1053 等于对局域网开放解析，check-config.py 现在会拦。
    A('dns:')
    A('  enable: true')
    A('  # 不给 App 返回 IPv6 地址（AAAA）。顶层 ipv6 为 true 只是让隧道接管 IPv6，见上。')
    A('  ipv6: false')
    A('  # iPhone / iPad / Apple TV 默认每解析器仅缓存 1024 条（macOS 为 4096）；arc 兼顾频率与近期度，')
    A('  # 防突发一次性域名冲刷高频直连缓存，且同样保留过期缓存回退（GetWithExpire）。')
    A('  cache-algorithm: arc')
    A('  enhanced-mode: fake-ip')
    A('  fake-ip-range: 198.18.0.1/16')
    A('  fake-ip-filter:')
    # 与 Stash 覆写同源：从生成好的 stoverride 里读，保证三份配置一致。
    ov = os.path.join(ROOT, 'config', 'stash.stoverride')
    body = io.open(ov, encoding='utf-8').read()
    blk = body.split('fake-ip-filter:', 1)[1].split('default-nameserver:', 1)[0]
    n = 0
    for line in blk.split(chr(10)):
        s = line.strip()
        if s.startswith('#'):
            A('  %s' % s)
        elif s.startswith('- '):
            A('    %s' % s)
            n += 1
    A('  default-nameserver: [223.5.5.5, 119.29.29.29]')
    # 这一段与 Shadowrocket / Stash 不同：那两份仍并行查 AdGuard，并在各自的注释里写明
    # 是「抢到才生效」的补充拦截。Clash 这份按 clash.md「只在确实需要时添加自定义 DNS」去掉。
    A('  # fake-ip 加全部 IP 规则带 no-resolve 之下，只有走直连的域名才会真的在本地解析，')
    A('  # 所以只放国内 DoH。改用 IP 直连地址（与 default.conf 对齐），免去冷启动时先用')
    A('  # 明文 UDP 53 解析 DoH 主机名本身；两家证书均含对应 IP SAN。')
    A('  nameserver:')
    for url in DOH_SERVERS:
        A('    - %s' % url)
    A('  # 解析节点域名。两家并行，免得一家出问题时所有节点都解析不了。')
    A('  proxy-server-nameserver:')
    for url in DOH_SERVERS:
        A('    - %s' % url)
    A('')

    # ---- proxy-providers ----
    provider_exclude = q('(?i)(' + bs.PSEUDO_WORDS + ')')
    A('proxy-providers:')
    A('  # 机场订阅共用的几项（取消 airport-b / cf 的注释时同样带上）：')
    A('  #   interval              订阅更新间隔 %d 秒（6 小时，按 clash.md「配置最佳实践」设置），' % PROVIDER_INTERVAL)
    A('  #                         减少 iOS 后台唤醒与机场订阅接口限流。')
    A('  #   proxy: DIRECT         订阅更新不经节点。不写时请求按规则走，落到 🐟 漏网之鱼 → 🚀，')
    A('  #                         等于用这家机场的节点去更新这家机场的订阅：节点全挂（换 IP、')
    A('  #                         到期续费后）就再也更新不了。clash.md 也提醒别依赖集合自身。')
    A('  #                         订阅域名在当前网络直连不通时，改成另一家订阅的节点或组名。')
    A('  #   exclude-filter        信息类伪节点在这里就丢掉，不进任何分组。各组的 filter 仍带')
    A('  #                         同一批排除词作第二道保险（新加的订阅忘了写这一项时靠它）。')
    A('  #   override.ip-version   连节点优先 IPv4。顶层 ipv6 为 true 之后，节点域名有 AAAA 时')
    A('  #                         内核会两个地址族一起试；多数机场的 IPv6 入口不完整，照旧走 IPv4。')
    A('  #   health-check          测速时限放宽到 %d 毫秒（默认 5000）：按服务测速的组' % HC_TIMEOUT)
    A('  #                         （Netflix / Disney+）经节点握手到网站，十次约有一次超过 4.5 秒，')
    A('  #                         5 秒时节点被反复判死。组用 include-all 时组上的 timeout 不生效，')
    A('  #                         只能写在这里，各组共用（tools/build-clash.py 的 HC_TIMEOUT）。')
    A('  #                         lazy 默认就是 true：一段时间没有连接用到这份订阅的节点，就跳过')
    A('  #                         这一轮测速，省电省流量。')
    A('  airport:')
    A('    type: http')
    A('    # ↓↓↓ 换成你的订阅地址（必须是 Clash / mihomo 格式）↓↓↓')
    A('    url: "https://请替换.example/subscribe?flag=clash"')
    A('    path: ./providers/airport.yaml')
    A('    interval: %d' % PROVIDER_INTERVAL)
    A('    proxy: DIRECT')
    A('    exclude-filter: %s' % provider_exclude)
    A('    override:')
    A('      ip-version: ipv4-prefer')
    A('    health-check:')
    A('      enable: true')
    A('      url: %s' % TEST_URL)
    A('      interval: 300')
    A('      timeout: %d' % HC_TIMEOUT)
    A('      lazy: true')
    A('      expected-status: %s' % EXPECTED_STATUS)
    A('  # 第二家机场。分组都是 include-all，加进来就会按节点名自动归组；')
    A('  # 没有单独分组的地区（韩国等）与协议（AnyTLS 等）经 ♻️ / 🔯 / 🔮 / 🔧 使用。')
    A('  # airport-b:')
    A('  #   type: http')
    A('  #   url: "https://第二家机场的订阅地址?flag=clash"')
    A('  #   path: ./providers/airport-b.yaml')
    A('  #   interval: %d' % PROVIDER_INTERVAL)
    A('  #   proxy: DIRECT')
    A('  #   exclude-filter: %s' % provider_exclude)
    A('  #   override:')
    A('  #     ip-version: ipv4-prefer')
    A('  #     # 给这家的节点名加前缀，两家有同名节点时才分得清（clash.md「配置最佳实践」的写法）。')
    A('  #     # 前缀不含地区缩写，不影响各组按名字归类。')
    A('  #     additional-prefix: "[B] "')
    A('  #   health-check:')
    A('  #     enable: true')
    A('  #     url: %s' % TEST_URL)
    A('  #     interval: 300')
    A('  #     timeout: %d' % HC_TIMEOUT)
    A('  #     lazy: true')
    A('  #     expected-status: %s' % EXPECTED_STATUS)
    A('  # 自建 CF 节点（edgetunnel 一类）作另一个来源时取消下面的注释。')
    A('  # 节点名须含独立的 CF 或 Cloudflare 才会进 ☁️ CF优选。')
    A('  # 该订阅地址含 UUID，等同密码：只写进 *.local.yaml，别提交。')
    A('  # proxy 写 🚀 节点选择：workers.dev / pages.dev 一类部署域名在大陆常被污染，')
    A('  # 经机场节点更新更可靠（🚀 节点选择 不含 ☁️ CF优选，不存在依赖自身的问题）。')
    A('  # cf:')
    A('  #   type: http')
    A('  #   url: "https://你的部署域名/你的订阅路径"')
    A('  #   path: ./providers/cf.yaml')
    A('  #   interval: %d' % PROVIDER_INTERVAL)
    A('  #   proxy: "🚀 节点选择"')
    A('  #   exclude-filter: %s' % provider_exclude)
    A('  #   override:')
    A('  #     ip-version: ipv4-prefer')
    A('  #   health-check:')
    A('  #     enable: true')
    A('  #     url: %s' % TEST_URL)
    A('  #     interval: 300')
    A('  #     timeout: %d' % HC_TIMEOUT)
    A('  #     lazy: true')
    A('  #     expected-status: %s' % EXPECTED_STATUS)
    A('')

    # ---- proxy-groups ----
    A('proxy-groups:')

    def grp(name, gtype, proxies=None, **kw):
        A('  - name: %s' % q(name))
        A('    type: %s' % gtype)
        for k, v in kw.items():
            A('    %s: %s' % (k.replace('_', '-'), v))
        if 'url' in kw and 'expected_status' not in kw:
            A('    expected-status: %s' % EXPECTED_STATUS)
        if proxies:
            A('    proxies:')
            for x in proxies:
                A('      - %s' % q(x))

    protos = [x[0] for x in PROTOCOLS]
    builtin = q('|'.join(BUILTIN_TYPES))
    auto_iv, auto_tol = bs.AUTO_TEST
    region_iv, region_tol = bs.REGION_TEST
    unsent = list(bs.UNSENTS)
    filtered = list(bs.DIRECTS) + [bs.CF_GROUP]

    # select 组：候选照抄 config/default.conf，policy-select-name 挪到首位。
    # 协议分组是 Clash 独有的，作为附加候选挂在节点选择与 AI 服务上。
    known = ({'♻️ 自动选择', '🔯 故障转移', '🔮 负载均衡', '🔧 手动选择',
              'DIRECT', 'REJECT', 'REJECT-DROP'}
             | {n for n, _ in unsent + filtered} | set(protos) | set(bs.sr_select_groups()))
    extras = {'🚀 节点选择': protos, '🤖 AI 服务': protos}
    first = {}              # 策略组 -> 默认候选，QUIC 镜像靠它判断「默认走不走代理」
    # 按服务测速的组插在同一个 select 组里它的地区直连组前面（见 SERVICE_CHECKS）。
    service_for = {}
    for sname, base, _url, _status, sels in SERVICE_CHECKS:
        for sel in sels:
            service_for.setdefault(sel, []).append((sname, base))

    def select_group(name):
        cands = bs.derived_candidates(name, known, extras.get(name))
        for sname, base in service_for.get(name, []):
            if base not in cands:
                raise SystemExit('SERVICE_CHECKS：%s 的候选里没有 %s，%s 无处可放'
                                 % (name, base, sname))
            cands.insert(cands.index(base), sname)
        first[name] = cands[0]
        grp(name, 'select', cands)

    # 🚀 节点选择 排第一个（build-stash.py 的 FIRST_GROUP）。mihomo 按依赖关系
    # 建组，不要求被引用的组先定义。
    A('  # 🚀 节点选择 排第一个：Clash 的策略组页按这里的顺序列出。候选照抄 default.conf。')
    select_group(bs.FIRST_GROUP)

    A('  # 自动测速类与手动选择。filter 排除信息类伪节点与自建 CF 节点。')
    A('  # exclude-type 排掉订阅里用 type: direct / dns / reject / rematch 声明的内置出站——')
    A('  # 它们不是节点；直连伪节点延迟最低，混进 url-test 组会被选中，整组流量悄悄直连。')
    A('  # 下面每个 include-all 的组都带这一项。测速参数与 Shadowrocket / Stash 是同一组数值，')
    A('  # 但组从订阅取节点时 interval 只是名义值：mihomo 按订阅 health-check 的间隔与时限一起测')
    A('  # 所有组，组上的 tolerance 照样生效（见 proxy-providers 的说明）。')
    grp('♻️ 自动选择', 'url-test', include_all='true', filter=q(bs.AUTO_FILTER),
        exclude_type=builtin, url=TEST_URL, interval=auto_iv, tolerance=auto_tol)
    grp('🔯 故障转移', 'fallback', include_all='true', filter=q(bs.AUTO_FILTER),
        exclude_type=builtin, url=TEST_URL, interval=auto_iv)
    grp('🔮 负载均衡', 'load-balance', include_all='true', filter=q(bs.AUTO_FILTER),
        exclude_type=builtin, url=TEST_URL, interval=auto_iv, strategy='consistent-hashing')
    grp('🔧 手动选择', 'select', include_all='true', filter=q(bs.AUTO_FILTER),
        exclude_type=builtin)

    A('  # 未送中：只收实测没被 Google 判成中国的节点，编号写死（build-stash.py 的 UNSENT_REGIONS）。')
    for name, rex in unsent:
        grp(name, 'url-test', include_all='true', filter=q(bs.guard(rex)),
            exclude_type=builtin, url=TEST_URL, interval=region_iv, tolerance=region_tol)

    A('  # 地区直连线路（地区 × 无中转）、自建 CF。与 Stash 同一份定义')
    A('  # （build-stash.py 的 DIRECTS / CF_GROUP），都过 guard() 排除伪节点。')
    A('  # 英文缩写用逆序环视包裹，否则裸 US 在忽略大小写下会吃掉 Russia / Australia。')
    for name, rex in filtered:
        grp(name, 'url-test', include_all='true', filter=q(bs.guard(rex)),
            exclude_type=builtin, url=TEST_URL, interval=region_iv, tolerance=region_tol)

    A('  # 按服务本身测速（Clash 独有，见 tools/build-clash.py 的 SERVICE_CHECKS）：节点与括号前')
    A('  # 的地区直连组相同，测速改测服务自己的地址，连不上该服务的节点被跳过。')
    A('  # Netflix 对 HEAD 回 405，所以期望状态收 405。测速时限在 proxy-providers 的 health-check。')
    direct_rx = dict(bs.DIRECTS)
    for name, base, url, status, _sels in SERVICE_CHECKS:
        grp(name, 'url-test', include_all='true', filter=q(bs.guard(direct_rx[base])),
            exclude_type=builtin, url=url, expected_status=q(status),
            interval=region_iv, tolerance=region_tol)

    A('  # 协议分组（Clash 独有）。mihomo 没有 include-type，只能反着排除其余全部类型。')
    A('  # 这些名字是 AdapterType.String() 的形式——group 层比较的是它，')
    A('  # 不是配置里的 type: 值，所以必须写 Shadowsocks 而不是 ss。')
    A('  # exclude-filter 与自动测速组排除的是同一批名字（伪节点、直连伪节点、自建 CF）。')
    proto_exclude = q('(?i)(' + bs.CF_NODE + '|' + bs.EXCLUDE_INFO + ')')
    for name, keep in PROTOCOLS:
        ex = '|'.join([t for t in ALL_TYPES if t != keep] + BUILTIN_TYPES)
        grp(name, 'url-test', include_all='true', exclude_type=q(ex),
            exclude_filter=proto_exclude,
            url=TEST_URL, interval=region_iv, tolerance=region_tol)

    A('  # 以下 select 组的候选由 tools/build-clash.py 从 config/default.conf 照抄，')
    A('  # Shadowrocket 的 policy-select-name 在这里体现为「排第一」。')
    A('  # 按服务测速的组插在它的地区直连组前面，地区直连组打头时它就是默认出口。')
    for name in bs.sr_select_groups():
        if name != bs.FIRST_GROUP:
            select_group(name)
    A('')

    # ---- rule-providers ----
    A('# 大中型 domain / ipcidr 用 MRS（mihomo 的预编译格式，tools/build-mrs.py 从 stash/ 转换）：')
    A('# iOS 的 Network Extension 只有约 50 MiB 可用，大型 text 规则集在设备上解析建表')
    A('# 可能把它挤爆。')
    A('# classical（没有 MRS，内嵌时剔掉 mihomo 不认的 USER-AGENT）、局域网 direct、手写国内核心')
    A('# 域名表 ChinaDomains 与 <= %d 条的微型 domain / ipcidr 集直接内嵌（type: inline）：启动与每天' % INLINE_MAX_RULES)
    A('# 更新时少发几十个远程请求，冷启动、节点全挂或 tvOS 清缓存时局域网与国内主流直连也不会失效。')
    A('rule-providers:')
    kinds = clash_kinds()
    nprov = nmrs = ninline = npayload = 0
    skipped = []
    for _policy, slug in bs.POLICIES:
        for kind in ('domain', 'ipcidr', 'classical'):
            fname = '%s-%s.txt' % (slug, kind)
            if not os.path.exists(os.path.join(STASH_DIR, fname)):
                continue
            name = '%s-%s' % (slug, kind)
            if should_inline(slug, kind):
                payload = inline_payload(slug, kind)
                if not payload:
                    skipped.append(name)
                    continue
                A('  %s:' % name)
                A('    type: inline')
                A('    behavior: %s' % kind)
                A('    payload:')
                for x in payload:
                    A('      - %s' % q(x))
                ninline += 1
                npayload += len(payload)
            else:
                mrs = name + '.mrs'
                if not os.path.exists(os.path.join(MRS_DIR, mrs)):
                    raise SystemExit('缺少 mrs/%s，先运行 tools/build-mrs.py' % mrs)
                A('  %s:' % name)
                A('    type: http')
                A('    behavior: %s' % kind)
                A('    format: mrs')
                A('    url: %s' % (MRS_BASE + mrs))
                A('    path: ./ruleset/%s' % mrs)
                A('    interval: 86400')
                # 直连抓取时 raw.githubusercontent.com 一被污染，RULE-SET 会静默失效，
                # 流量整批掉到兜底规则且不报错。走代理抓更可靠。
                A('    proxy: 🚀 节点选择')
                nmrs += 1
            nprov += 1
    if skipped:
        A('  # 没有引用的 classical 集（剔掉 USER-AGENT 后一条不剩）：%s' % '、'.join(skipped))
    A('')

    # ---- rules ----
    A('# 规则由 tools/build-clash.py 从 config/default.conf 的 [Rule] 逐行翻译，')
    A('# 顺序与内联规则与 Shadowrocket 完全一致；注释也一并带过来。')
    A('# Clash 独有的只有三处：开头的 QUIC 子规则入口、GEOIP,CN 之前的 GEOSITE,CN，')
    A('# 以及不引用上面那几份只含 USER-AGENT 的 classical 集。')
    A('rules:')
    lines = clash_rule_lines(kinds)
    out.extend(lines)
    rules = rules_of(lines)
    A('')

    # ---- sub-rules ----
    mirror = quic_mirror(rules, first)
    A('# QUIC 子规则：上面 rules 的逐条镜像（tools/build-clash.py 生成，条数恒等于 rules 减一）。')
    A('# 策略组的默认候选（第一项）是 DIRECT / REJECT / REJECT-DROP 的保持原策略，其余换成 REJECT。')
    A('# 按默认候选判定，不看你在 App 里的当前选择：把某个代理组手动切成 DIRECT 后，它的')
    A('# QUIC 仍被拒绝、回落 TCP，不影响使用；反过来把直连组切去代理，QUIC 会跟着走代理。')
    A('sub-rules:')
    A('  %s:' % QUIC_SUBRULE)
    for r in mirror:
        A('    - %s' % r)
    A('')

    with io.open(OUT, 'w', encoding='utf-8', newline=chr(10)) as fh:
        fh.write(chr(10).join(out))
    print('config/clash.yaml  %d 行 / 分组 %d / 规则集 %d（MRS %d，内嵌 %d 份 %d 条）'
          ' / 规则 %d + QUIC 镜像 %d（其中 REJECT %d）/ fake-ip-filter %d 条'
          % (len(out),
             sum(1 for x in out if x.startswith('  - name:')),
             nprov, nmrs, ninline, npayload, len(rules), len(mirror),
             sum(1 for a, b in zip([r for r in rules if r != QUIC_ENTRY], mirror) if a != b),
             n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
