# V2rayN 路由规则深度研究报告

> 作者：AI研究助手
> 日期：2026-05-24
> 版本：v1.0

---

## 目录

1. [第一部分：基础知识扫盲](#第一部分基础知识扫盲)
2. [第二部分：V2rayN界面操作详解](#第二部分v2rayn界面操作详解)
3. [第三部分：链式代理详解](#第三部分链式代理详解)
4. [第四部分：针对用户场景的完整配置方案](#第四部分针对用户场景的完整配置方案)
5. [第五部分：测试和调试](#第五部分测试和调试)
6. [第六部分：进阶建议](#第六部分进阶建议)

---

## 第一部分：基础知识扫盲

### 1.1 什么是路由规则？为什么需要它？

#### 📦 快递分拣中心的比喻

想象一下**快递分拣中心**：

```
你发出一个包裹（网络请求）
    ↓
到达分拣中心（V2rayN的路由系统）
    ↓
工作人员根据包裹地址检查路由规则：
    - 寄往国内 → 走绿色通道（直连）
    - 寄往Google → 走美国专线（代理）
    - 寄往飞书 → 走国内快车（直连）
    - 其他国家 → 走国际航线（代理）
    ↓
包裹通过不同的通道送达目的地
```

**路由规则就是告诉系统：哪些流量走代理、哪些流量直连的"分拣指令"。**

#### 为什么需要路由规则？

| 场景 | 不使用路由规则 | 使用路由规则 |
|------|---------------|-------------|
| 访问百度（国内） | 绕远路走美国代理再回国，速度慢 | 直连国内，速度快 |
| 访问Google | 被墙，无法访问 | 走代理，正常访问 |
| 访问飞书办公 | 可能触发风控（IP异常） | 直连国内，稳定 |
| Antigravity | Google检测到IP不一致 | 始终走美国IP，风控安全 |

### 1.2 V2rayN核心概念

#### 入站（Inbound）- "收货口"

**大白话**：入站就是V2rayN接收你流量的大门。

```
你的电脑程序
    ↓
发送请求到入站端口（如10808）
    ↓
V2rayN的入站（Inbound）接收流量
    ↓
根据路由规则分拣
    ↓
发送到出站
```

**常见的入站配置**：
- **SOCKS入站**：端口10808，支持TCP+UDP
- **HTTP入站**：端口10809，只支持HTTP协议
- **TUN入站**：虚拟网卡，捕获所有系统流量

#### 出站（Outbound）- "发货口"

**大白话**：出站就是流量离开V2rayN前往目的地的大门。

```
路由规则分拣后
    ↓
发送到出站（Outbound）
    ↓
出站决定流量的去向：
    - "proxy" → 发送给代理服务器
    - "direct" → 直连互联网
    - "block" → 阻断请求
    - 另一个出站 → 链式代理！
```

**常见的出站类型**：
- **proxy（代理）**：通过代理服务器转发
- **direct（直连）**：直接访问目标网站
- **block（阻断）**：拒绝连接（用于广告拦截）
- **dns（DNS）**：DNS查询专用

#### 路由（Routing）- "分拣员"

**大白话**：路由就是检查每个包裹（请求），决定它该走哪条通道的规则。

```
请求到达 → 逐条检查路由规则 → 第一条匹配的规则生效 → 发送到对应出站
```

**路由规则的字段**：

| 字段 | 作用 | 示例 |
|------|------|------|
| `domain` | 匹配域名 | `"geosite:google"` 匹配所有Google相关网站 |
| `ip` | 匹配IP地址 | `"geoip:cn"` 匹配所有中国IP |
| `port` | 匹配端口 | `"443"` 只匹配HTTPS端口 |
| `network` | 匹配网络类型 | `"tcp"` 或 `"udp"` |
| `protocol` | 匹配协议类型 | `"http"`, `"bittorrent"` |
| `inboundTag` | 匹配入站标签 | 来自特定入站的流量 |
| `outboundTag` | 匹配后发送到的出站 | `"proxy"`, `"direct"`, `"block"` |

### 1.3 匹配优先级和顺序

#### ⚠️ 重要：从上到下，第一条匹配就停止！

```
规则1: 如果域名是google.com → 走代理  ✓ 匹配！执行并停止
规则2: 如果是中国域名 → 直连            × 不检查
规则3: 其他所有流量 → 代理               × 不检查
```

**这就是为什么规则顺序很重要！**

#### 正确的顺序示例

```json
"rules": [
  // 1. 最特殊的规则放在最前面
  {
    "domain": ["geosite:google"],
    "outboundTag": "us-proxy"  // Google走美国代理
  },

  // 2. 较特殊的规则
  {
    "domain": ["feishu.cn", "larksuite.com"],
    "outboundTag": "direct"  // 飞书直连
  },

  // 3. 一般规则
  {
    "domain": ["geosite:cn"],
    "outboundTag": "direct"  // 中国域名直连
  },

  // 4. 最一般的规则（兜底）放在最后
  {
    "port": "0-65535",
    "outboundTag": "proxy"  // 其他所有流量走代理
  }
]
```

### 1.4 geosite 和 geoip 是什么？

#### geosite - "域名分类清单"

**大白话**：geosite就是一个巨大的**域名分类数据库**，把成千上万个域名按类别整理好。

```
geosite:google 包含：
  - google.com
  - googleapis.com
  - gmail.com
  - youtube.com
  - chrome.com
  - android.com
  ...（数千个Google相关域名）

geosite:cn 包含：
  - baidu.com
  - taobao.com
  - qq.com
  - weibo.com
  ...（数万个中国域名）
```

**使用geosite的好处**：
- 不用一个个写域名，一行代码搞定整个分类
- 社区维护，自动更新，省心

#### geoip - "IP地址分类数据库"

**大白话**：geoip是按地理位置分类的IP地址段。

```
geoip:cn 包含：
  - 所有中国大陆的IP地址段
  - 如：1.0.1.0/24, 14.0.0.0/8 等

geoip:private 包含：
  - 127.0.0.0/8（本地回环）
  - 10.0.0.0/8（内网）
  - 172.16.0.0/12（内网）
  - 192.168.0.0/16（内网）
```

#### 可用的geosite/geoip类别清单

根据Loyalsoldier/v2ray-rules-dat规则集：

| 类别 | 说明 | 使用场景 |
|------|------|---------|
| `geosite:cn` | 中国大陆域名 | 直连 |
| `geosite:geolocation-!cn` | 非中国域名 | 走代理 |
| `geosite:google` | Google相关域名 | 走代理 |
| `geosite:google-cn` | Google中国可访问服务 | 可直连 |
| `geosite:github` | GitHub相关域名 | 走代理 |
| `geosite:category-ads-all` | 广告域名 | 阻断 |
| `geosite:gfw` | GFWList域名 | 走代理 |
| `geosite:tld-cn` | .cn顶级域名 | 直连 |
| `geosite:private` | 私有域名 | 直连 |
| `geosite:apple-cn` | Apple中国服务 | 直连 |
| `geosite:icloud` | iCloud服务 | 按需 |
| `geoip:cn` | 中国大陆IP | 直连 |
| `geoip:private` | 私有IP段 | 直连 |

---

## 第二部分：V2rayN界面操作详解

### 2.1 进入路由设置

```
V2rayN主界面
    ↓
点击顶部菜单 "参数设置"
    ↓
选择 "路由设置"
    ↓
进入路由配置界面
```

**路由设置界面包含**：

1. **路由规则选择框**：下拉选择不同的路由配置
2. **添加/编辑/删除按钮**：管理路由配置
3. **规则列表**：显示当前配置的所有规则
4. **测试规则按钮**：测试域名匹配哪条规则

### 2.2 路由规则字段说明

在V2rayN中，每条路由规则包含以下字段：

| 字段名 | 含义 | 示例值 | 说明 |
|--------|------|--------|------|
| **启用** | 是否激活此规则 | ✅ | 勾选表示启用 |
| **备注** | 规则说明 | "Google代理" | 方便识别 |
| **出站标签** | 匹配后发往哪里 | `proxy` | 可选：proxy, direct, block |
| **域名** | 匹配的域名列表 | `geosite:google` | 支持geosite和具体域名 |
| **IP** | 匹配的IP列表 | `geoip:cn` | 支持geoip和具体IP段 |
| **端口** | 匹配的端口 | `443` | 单端口或范围 `80-443` |
| **网络** | TCP/UDP | `tcp,udp` | 协议类型 |
| **进程** | 匹配进程名 | `chrome.exe` | ⚠️ V2rayN不支持进程路由 |
| **用户** | 匹配用户名 | - | 很少使用 |

### 2.3 添加自定义规则

#### 方法一：通过界面添加

1. 打开"参数设置" → "路由设置"
2. 选择一个路由配置（或新建）
3. 点击"添加"按钮
4. 填写规则字段：
   - **备注**：输入规则说明
   - **出站标签**：选择 proxy/direct/block
   - **域名/IP/端口**：填写匹配条件
5. 点击确定保存

#### 方法二：通过JSON编辑

V2rayN支持直接编辑规则的JSON格式：

```json
[
  {
    "Id": "自定义ID",
    "Port": "443",
    "Network": "udp",
    "OutboundTag": "block",
    "Enabled": true,
    "Remarks": "阻断UDP 443"
  },
  {
    "Id": "自定义ID",
    "OutboundTag": "proxy",
    "Domain": ["geosite:google"],
    "Enabled": true,
    "Remarks": "Google代理"
  }
]
```

### 2.4 规则的书写格式和示例

#### 域名匹配格式

```json
"Domain": [
  "domain:example.com",      // example.com 及其子域名
  "full:www.example.com",    // 完全匹配 www.example.com
  "keyword:google",          // 包含 google 的域名
  "regex:.*\\.google\\.com", // 正则表达式
  "geosite:google",          // Google分类的所有域名
  "ext:配置文件.dat:google"  // 从外部文件加载
]
```

#### IP匹配格式

```json
"Ip": [
  "geoip:cn",        // 所有中国IP
  "geoip:private",   // 私有IP段
  "8.8.8.8",         // 单个IP
  "1.1.1.0/24"       // CIDR格式的IP段
]
```

#### 端口匹配格式

```json
"Port": "53",           // 单个端口
"Port": "80,443",       // 多个端口
"Port": "1000-2000",    // 端口范围
"Port": "0-65535"       // 所有端口
```

#### 完整规则示例

```json
{
  "Id": "rule-google-proxy",
  "OutboundTag": "proxy",
  "Domain": ["geosite:google", "geosite:youtube"],
  "Enabled": true,
  "Remarks": "Google和YouTube走代理"
}
```

---

## 第三部分：链式代理详解

### 3.1 什么是链式代理？

#### 📦 多级转运的比喻

想象一下**快递转运**：

```
你 → 发送包裹
    ↓
[第一站：香港中转站] 收到包裹
    ↓
转发到 [第二站：美国机场]
    ↓
转发到 [第三站：本地快递员]
    ↓
最终送达目的地
```

**链式代理**就是让流量经过**多个代理服务器**的转发，每一步都是一"环"：

```
你的电脑
    ↓
[入口节点 A] → 加密转发
    ↓
[中转节点 B] → 继续转发
    ↓
[落地节点 C] → 最终出口
    ↓
目标网站
```

#### 为什么链式代理能防风控？

| 单层代理 | 链式代理 |
|---------|---------|
| 你的IP → 代理服务器 → 目标 | 你的IP → 入口 → 中转 → 落地 → 目标 |
| 目标只看到代理服务器IP | 目标只看到落地节点IP |
| 入口IP暴露 | 只有落地IP暴露 |

**防风控原理**：
1. **IP隔离**：目标网站只能看到最终落地节点的IP
2. **风险分散**：每一层只知道自己上下游的IP
3. **住宅IP落地**：使用住宅IP作为落地节点，更像真实用户

### 3.2 V2rayN中配置链式代理

#### 方法一：通过Xray配置（推荐）

链式代理的核心是在**出站配置**中使用 `proxySettings` 字段：

```json
{
  "outbounds": [
    // 落地节点（最终出口）
    {
      "protocol": "vmess",
      "tag": "exit-node",
      "settings": {
        "vnext": [{
          "address": "exit-server.com",
          "port": 443,
          "users": [{"id": "uuid-here"}]
        }]
      }
    },

    // 中转节点
    {
      "protocol": "vmess",
      "tag": "relay-node",
      "settings": {
        "vnext": [{
          "address": "relay-server.com",
          "port": 443,
          "users": [{"id": "uuid-here"}]
        }]
      },
      // ⭐ 关键：指定流量转发给哪个出站
      "proxySettings": {
        "tag": "exit-node"  // 转发给落地节点
      }
    },

    // 入口节点（你直连的第一个）
    {
      "protocol": "vmess",
      "tag": "entry-node",
      "settings": {
        "vnext": [{
          "address": "entry-server.com",
          "port": 443,
          "users": [{"id": "uuid-here"}]
        }]
      },
      "proxySettings": {
        "tag": "relay-node"  // 转发给中转节点
      }
    }
  ]
}
```

**流量路径**：
```
你的请求 → entry-node → relay-node → exit-node → 目标网站
```

#### 方法二：通过V2rayN界面配置

V2rayN支持**链式订阅**功能：

1. **添加订阅**：导入代理服务器订阅
2. **设置链式**：
   - 右键点击服务器 → "设置为链式代理"
   - 选择下一跳服务器
3. **启动系统代理**：使用链式代理作为默认出口

**注意**：V2rayN界面配置链式代理的功能有限，复杂配置建议使用JSON编辑。

### 3.3 链式代理完整案例

#### 案例 A：VMess（入口）→ Trojan（落地）

```json
{
  "outbounds": [
    // 落地节点 - Trojan协议
    {
      "tag": "trojan-exit",
      "protocol": "trojan",
      "settings": {
        "servers": [{
          "address": "trojan-server.com",
          "port": 443,
          "password": "your-trojan-password"
        }],
        "streamSettings": {
          "network": "tcp",
          "security": "tls",
          "tlsSettings": {
            "serverName": "trojan-server.com",
            "allowInsecure": false
          }
        }
      }
    },

    // 入口节点 - VMess协议
    {
      "tag": "vmess-entry",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "vmess-server.com",
          "port": 443,
          "users": [{
            "id": "your-uuid",
            "alterId": 0,
            "security": "auto"
          }]
        }]
      },
      // ⭐ 关键配置：流量转发给Trojan落地节点
      "proxySettings": {
        "tag": "trojan-exit"
      }
    }
  ]
}
```

**V2rayN操作步骤**：
1. 添加两个服务器（VMess和Trojan）
2. 手动编辑配置JSON，添加 `proxySettings`
3. 启用VMess服务器，流量会自动转发到Trojan

#### 案例 B：Shadowsocks → VLESS+Reality

```json
{
  "outbounds": [
    // 落地节点 - VLESS + Reality
    {
      "tag": "vless-reality-exit",
      "protocol": "vless",
      "settings": {
        "vnext": [{
          "address": "reality-server.com",
          "port": 443,
          "users": [{
            "id": "your-uuid",
            "flow": "xtls-rprx-vision",
            "encryption": "none"
          }]
        }]
      },
      "streamSettings": {
        "network": "tcp",
        "security": "reality",
        "realitySettings": {
          "dest": "www.microsoft.com:443",  // 伪装目标
          "serverNames": ["www.microsoft.com"],
          "privateKey": "your-private-key",
          "shortIds": ["your-short-id"]
        }
      }
    },

    // 入口节点 - Shadowsocks
    {
      "tag": "ss-entry",
      "protocol": "shadowsocks",
      "settings": {
        "servers": [{
          "address": "ss-server.com",
          "port": 8388,
          "method": "aes-256-gcm",
          "password": "your-ss-password"
        }]
      },
      "proxySettings": {
        "tag": "vless-reality-exit"
      }
    }
  ]
}
```

#### 案例 C：自建中转 VPS → 商业机场落地

```json
{
  "outbounds": [
    // 商业机场落地节点
    {
      "tag": "airport-exit",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "airport.com",
          "port": 443,
          "users": [{"id": "airport-uuid"}]
        }]
      }
    },

    // 自建中转VPS（使用WireGuard连接）
    {
      "tag": "self-relay",
      "protocol": "wireguard",
      "settings": {
        "secretKey": "your-private-key",
        "peers": [{
          "publicKey": "server-public-key",
          "endpoint": "your-vps-ip:51820"
        }],
        "reserved": [0, 0, 0],
        "mtu": 1420
      },
      "proxySettings": {
        "tag": "airport-exit"
      }
    }
  ]
}
```

#### 案例 D：双重链式（A → B → C）

```json
{
  "outbounds": [
    // 第三跳：落地节点
    {
      "tag": "hop-3-exit",
      "protocol": "trojan",
      "settings": {
        "servers": [{
          "address": "node-c.com",
          "port": 443,
          "password": "password-c"
        }]
      }
    },

    // 第二跳：中转节点
    {
      "tag": "hop-2-relay",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "node-b.com",
          "port": 443,
          "users": [{"id": "uuid-b"}]
        }]
      },
      "proxySettings": {
        "tag": "hop-3-exit"
      }
    },

    // 第一跳：入口节点
    {
      "tag": "hop-1-entry",
      "protocol": "shadowsocks",
      "settings": {
        "servers": [{
          "address": "node-a.com",
          "port": 8388,
          "password": "password-a"
        }]
      },
      "proxySettings": {
        "tag": "hop-2-relay"
      }
    }
  ]
}
```

**流量路径**：
```
你的请求 → hop-1(SS) → hop-2(VMess) → hop-3(Trojan) → 目标
```

#### 案例 E：针对Google服务的专用链路

```json
{
  "outbounds": [
    // Google专用落地（住宅IP）
    {
      "tag": "google-residential-exit",
      "protocol": "trojan",
      "settings": {
        "servers": [{
          "address": "residential-ip.com",
          "port": 443,
          "password": "your-password"
        }]
      }
    },

    // 通用代理出口
    {
      "tag": "general-proxy",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "general-server.com",
          "port": 443,
          "users": [{"id": "general-uuid"}]
        }]
      }
    }
  ],
  "routing": {
    "domainStrategy": "IPIfNonMatch",
    "rules": [
      // Google服务走专用链路
      {
        "type": "field",
        "domain": ["geosite:google"],
        "outboundTag": "google-residential-exit"
      },
      // Antigravity相关域名也走专用链路
      {
        "type": "field",
        "domain": ["googleapis.com", "gstatic.com"],
        "outboundTag": "google-residential-exit"
      },
      // 其他流量走通用代理
      {
        "type": "field",
        "network": "tcp,udp",
        "outboundTag": "general-proxy"
      }
    ]
  }
}
```

---

## 第四部分：针对用户场景的完整配置方案

### 4.1 场景需求分析

| 场景 | 需求 | 路由策略 |
|------|------|---------|
| Antigravity（Google产品） | 防风控，始终使用美国IP | 专用链式代理 |
| 飞书 | 国内直连，速度快 | 直连规则 |
| Claude Code CLI | 走代理稳定访问 | 代理规则 |
| Hermes | 走代理 | 代理规则 |
| 国内网站 | 直连 | 直连规则 |
| 国外网站 | 走代理 | 代理规则 |

### 4.2 完整路由配置JSON

```json
{
  "routing": {
    "domainStrategy": "IPIfNonMatch",
    "rules": [
      // ======== 第一优先级：特殊服务 ========

      // 1. 飞书/Lark 相关域名 - 直连
      {
        "type": "field",
        "outboundTag": "direct",
        "domain": [
          // 飞书国内版域名
          "domain:feishu.cn",
          "domain:feishu.net",
          "domain:feishucdn.com",
          "domain:larksuite.com",
          "domain:feishu-boe.com",
          "domain:feishu-ecc.com",
          "open.feishu.cn",
          "www.feishu.cn",
          "feishu.cn",
          // 飞书相关API域名
          "domain:bytedance.com",
          "domain:byteimg.com",
          "domain:pstatp.com"
        ],
        "enabled": true,
        "remarks": "飞书直连"
      },

      // 2. Claude/Anthropic 相关域名 - 走专用代理
      {
        "type": "field",
        "outboundTag": "claude-proxy",
        "domain": [
          // Claude主站
          "domain:claude.ai",
          "domain:anthropic.com",
          // Claude API
          "domain:api.anthropic.com",
          "domain:a-api.anthropic.com",
          // Claude控制台
          "domain:console.anthropic.com",
          // Claude文档
          "domain:docs.anthropic.com",
          // Claude Code
          "domain:code.claude.com"
        ],
        "enabled": true,
        "remarks": "Claude/Anthropic走专用代理"
      },

      // 3. Hermes相关 - 走代理
      {
        "type": "field",
        "outboundTag": "proxy",
        "domain": [
          "domain:hermesapp.com",
          "domain:hermes.com",
          // 根据实际Hermes使用情况添加域名
        ],
        "enabled": true,
        "remarks": "Hermes走代理"
      },

      // 4. Google/Antigravity 专用链路
      {
        "type": "field",
        "outboundTag": "google-chain-proxy",
        "domain": [
          // Google服务域名
          "geosite:google",
          // Google API和CDN
          "domain:googleapis.com",
          "domain:googleusercontent.com",
          "domain:gstatic.com",
          "domain:ggpht.com",
          "domain:youtube.com",
          "domain:ytimg.com",
          "domain:youtu.be"
        ],
        "enabled": true,
        "remarks": "Google/Antigravity专用链式代理"
      },

      // ======== 第二优先级：基础分流 ========

      // 5. 局域网地址 - 直连
      {
        "type": "field",
        "outboundTag": "direct",
        "ip": ["geoip:private"],
        "enabled": true,
        "remarks": "局域网直连"
      },

      // 6. 局域网域名 - 直连
      {
        "type": "field",
        "outboundTag": "direct",
        "domain": ["geosite:private"],
        "enabled": true,
        "remarks": "私有域名直连"
      },

      // 7. 中国大陆IP - 直连
      {
        "type": "field",
        "outboundTag": "direct",
        "ip": ["geoip:cn"],
        "enabled": true,
        "remarks": "中国IP直连"
      },

      // 8. 中国大陆域名 - 直连
      {
        "type": "field",
        "outboundTag": "direct",
        "domain": ["geosite:cn"],
        "enabled": true,
        "remarks": "中国域名直连"
      },

      // ======== 兜底规则 ========

      // 9. 其他所有流量 - 走代理
      {
        "type": "field",
        "port": "0-65535",
        "outboundTag": "proxy",
        "enabled": true,
        "remarks": "默认代理"
      }
    ]
  },

  // 出站配置（含链式代理）
  "outbounds": [
    // 1. Google专用链式代理出口
    {
      "tag": "google-chain-proxy",
      "protocol": "vmess",  // 或其他协议
      "settings": {
        "vnext": [{
          "address": "your-entry-server.com",
          "port": 443,
          "users": [{"id": "your-uuid"}]
        }]
      },
      // ⭐ 关键：指定下一跳
      "proxySettings": {
        "tag": "google-relay-node"  // 转发到中转节点
      }
    },

    // 2. Google中转节点
    {
      "tag": "google-relay-node",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "your-relay-server.com",
          "port": 443,
          "users": [{"id": "your-uuid"}]
        }]
      },
      "proxySettings": {
        "tag": "google-exit-node"  // 转发到落地节点
      }
    },

    // 3. Google落地节点（住宅IP）
    {
      "tag": "google-exit-node",
      "protocol": "trojan",  // 建议使用Trojan或其他协议
      "settings": {
        "servers": [{
          "address": "your-residential-ip.com",
          "port": 443,
          "password": "your-password"
        }]
      }
    },

    // 4. Claude专用代理
    {
      "tag": "claude-proxy",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "claude-server.com",
          "port": 443,
          "users": [{"id": "claude-uuid"}]
        }]
      }
    },

    // 5. 通用代理
    {
      "tag": "proxy",
      "protocol": "vmess",
      "settings": {
        "vnext": [{
          "address": "general-server.com",
          "port": 443,
          "users": [{"id": "general-uuid"}]
        }]
      }
    },

    // 6. 直连
    {
      "tag": "direct",
      "protocol": "freedom"
    },

    // 7. 阻断
    {
      "tag": "block",
      "protocol": "blackhole"
    }
  ]
}
```

### 4.3 规则顺序解释

```
[1] 飞书直连 ← 最特殊，优先匹配
    ↓
[2] Claude专用代理
    ↓
[3] Hermes代理
    ↓
[4] Google专用链路 ← 防风控关键
    ↓
[5] 局域网直连
    ↓
[6] 私有域名直连
    ↓
[7] 中国IP直连
    ↓
[8] 中国域名直连
    ↓
[9] 默认代理 ← 兜底规则
```

**为什么这个顺序？**

1. **飞书规则最前面**：确保办公流量不误走代理
2. **Google/Antigravity靠前**：优先匹配，确保防风控
3. **国内规则靠后**：兜底匹配，避免误判
4. **默认代理最后**：捕获所有未匹配流量

### 4.4 域名清单

#### 飞书需要直连的域名清单

```text
# 核心域名
feishu.cn
www.feishu.cn
open.feishu.cn
feishu.net
feishucdn.com

# 国际版域名
larksuite.com
www.larksuite.com
open.larksuite.com

# 相关服务域名
feishu-boe.com
feishu-ecc.com
bytedance.com
byteimg.com
pstatp.com
```

#### Google系产品需要走代理的域名清单

```text
# 使用 geosite:google 即可覆盖：
# - google.com
# - googleapis.com
# - googleusercontent.com
# - gstatic.com
# - gmail.com
# - youtube.com
# - blogger.com
# - chromecast.com
# 等数千个Google相关域名

# Antigravity可能额外使用的域名：
googleapis.com
gstatic.com
googleusercontent.com
ggpht.com
ytimg.com
```

#### Claude/Anthropic相关域名清单

```text
# 主站
claude.ai
www.claude.ai

# API
api.anthropic.com
a-api.anthropic.com

# 控制台
console.anthropic.com

# 文档
docs.anthropic.com

# Claude Code
code.claude.com

# OAuth相关
claude.ai/oauth/authorize
console.anthropic.com/v1/oauth/token
console.anthropic.com/oauth/code/callback

# MCP服务
mcp-proxy.anthropic.com

# 分析服务
a-api.anthropic.com (Segment.io analytics)
```

### 4.5 V2rayN数据库配置方法

由于V2rayN的路由规则存储在SQLite数据库中，您可以直接修改数据库：

```sql
-- 备份数据库
.backup guiNDB.db guiNDB.db.backup

-- 创建新的路由配置
INSERT INTO RoutingItem (
    Id,
    Remarks,
    RuleSet,
    RuleNum,
    Enabled,
    IsActive
) VALUES (
    'custom-routing-' || datetime('now'),
    '用户自定义路由（飞书直连+Google链式+Claude代理）',
    '[
      {
        "Port": "443",
        "Network": "udp",
        "OutboundTag": "block",
        "Enabled": true,
        "Remarks": "阻断UDP 443"
      },
      {
        "OutboundTag": "direct",
        "Domain": ["domain:feishu.cn", "domain:feishu.net", "domain:larksuite.com"],
        "Enabled": true,
        "Remarks": "飞书直连"
      },
      {
        "OutboundTag": "claude-proxy",
        "Domain": ["domain:claude.ai", "domain:anthropic.com", "domain:api.anthropic.com"],
        "Enabled": true,
        "Remarks": "Claude专用代理"
      },
      {
        "OutboundTag": "google-chain",
        "Domain": ["geosite:google", "domain:googleapis.com", "domain:gstatic.com"],
        "Enabled": true,
        "Remarks": "Google专用链式代理"
      },
      {
        "OutboundTag": "direct",
        "Ip": ["geoip:private"],
        "Enabled": true,
        "Remarks": "局域网直连"
      },
      {
        "OutboundTag": "direct",
        "Domain": ["geosite:private"],
        "Enabled": true,
        "Remarks": "私有域名直连"
      },
      {
        "OutboundTag": "direct",
        "Ip": ["geoip:cn"],
        "Enabled": true,
        "Remarks": "中国IP直连"
      },
      {
        "OutboundTag": "direct",
        "Domain": ["geosite:cn"],
        "Enabled": true,
        "Remarks": "中国域名直连"
      },
      {
        "Port": "0-65535",
        "OutboundTag": "proxy",
        "Enabled": true,
        "Remarks": "默认代理"
      }
    ]',
    9,
    1,
    0
);

-- 查看创建的路由配置
SELECT Id, Remarks, RuleNum, Enabled, IsActive FROM RoutingItem
WHERE Remarks LIKE '%自定义路由%';
```

---

## 第五部分：测试和调试

### 5.1 测试每个网站的线路

#### 方法一：在线IP检测工具

| 工具 | 地址 | 用途 |
|------|------|------|
| ip.sb | https://ip.sb | 检测当前出口IP |
| ipify | https://api.ipify.org | 纯文本显示IP |
| ifconfig.me | https://ifconfig.me | 显示IP和位置 |
| ip.cn | https://ip.cn | 国内IP检测（测试直连） |

**测试步骤**：
1. 配置好路由规则
2. 启用系统代理
3. 访问上述网站
4. 检查显示的IP是否符合预期

#### 方法二：浏览器开发者工具

```
Chrome浏览器
    ↓
按F12打开开发者工具
    ↓
切换到 Network 标签
    ↓
访问目标网站（如 google.com）
    ↓
查看请求的 Remote Address
    ↓
确认是否走代理（应该是代理服务器IP）
```

#### 方法三：命令行测试

```bash
# 测试直连（应该是本地IP）
curl ip.cn

# 测试代理（应该是代理服务器IP）
curl --proxy socks5://127.0.0.1:10808 ip.sb

# 测试特定域名
curl --proxy socks5://127.0.0.1:10808 https://www.google.com -v
```

### 5.2 V2rayN日志查看

#### 日志位置

```
V2rayN安装目录
    └── guiConfigs
            └── logs
```

或者在V2rayN中：
```
主界面
    ↓
点击 "日志" 按钮（或按 Ctrl+L）
    ↓
查看实时日志
```

#### 日志级别设置

```
参数设置
    ↓
核心设置：基础设置
    ↓
日志级别：选择 debug/info/warning/error
    ↓
debug 最详细，error 最简洁
```

#### 关键日志信息

```
[Info] API: started at 127.0.0.1:10808
[Debug] proxy: [Google] 127.0.0.1:12345 -> google.com:443
[Debug] routing: matched rule "Google代理" for google.com:443
[Debug] tcp:127.0.0.1:10808 accepted tcp:www.google.com:443
```

### 5.3 常见错误和解决办法

| 错误 | 原因 | 解决办法 |
|------|------|---------|
| 所有网站都无法访问 | 代理服务器未连接 | 检查服务器状态，ping测试 |
| 国内网站很慢 | 国内流量走代理 | 检查路由规则，确保中国规则靠前 |
| Google无法访问 | Google规则未生效 | 检查 `geosite:google` 是否正确 |
| 飞书断连 | 飞书规则未匹配 | 确认飞书域名规则已启用 |
| IP不对 | 路由优先级错误 | 调整规则顺序 |
| "未找到匹配的规则" | 缺少兜底规则 | 添加最后的 `port: 0-65535` 规则 |

### 5.4 验证落地IP类型

#### 住宅IP检测网站

1. **ipinfo.io** - https://ipinfo.io
   - 显示 `type` 字段，`hosting` 为数据中心IP，其他可能是住宅IP

2. **ipqualityscore.com** - https://www.ipqualityscore.com/free-ip-lookup-proxy-vpn-test
   - 显示 Fraud Score，低分数表示可能是真实用户IP

3. **whoer.net** - https://whoer.net
   - 综合检测IP类型

4. **ip.sb** - https://ip.sb
   - 显示ISP信息，住宅IP会显示家庭宽带运营商

#### 判断标准

| 特征 | 数据中心IP | 住宅IP |
|------|-----------|--------|
| ISP名称 | 数据中心名称 | 家庭宽带运营商 |
| 延迟 | 较低 | 稍高 |
| 风控风险 | 高 | 低 |
| 速度 | 稳定 | 可能波动 |

---

## 第六部分：进阶建议

### 6.1 住宅IP落地节点方案

#### 方案一：购买住宅IP代理

| 服务商 | 特点 | 价格 |
|--------|------|------|
| IPRoyal | 真实住宅IP | 按流量计费 |
| Smartproxy | 覆盖多国 | 月付$75+ |
| Bright Data | 企业级 | 较贵 |

#### 方案二：自建住宅IP节点

1. **购买云服务器** + 住宅IP转换服务
2. **使用日本/韩国VPS** + IPTraf伪装
3. **SoftEther VPN** + 住宅IP网关

### 6.2 防风控其他技巧

#### UA伪装

```json
{
  "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
```

#### TLS指纹伪装

```json
{
  "fingerprint": "chrome",
  "realitySettings": {
    "serverNames": ["www.microsoft.com"],
    "publicKey": "your-key",
    "shortIds": ["your-id"]
  }
}
```

#### DNS泄露防护

```json
{
  "dns": {
    "servers": [
      {
        "address": "https://1.1.1.1/dns-query",
        "domains": ["geosite:geolocation-!cn"]
      },
      {
        "address": "223.5.5.5",
        "domains": ["geosite:cn"]
      }
    ]
  }
}
```

### 6.3 规则集订阅推荐

| 规则集 | 地址 | 更新频率 |
|--------|------|---------|
| Loyalsoldier | https://github.com/Loyalsoldier/v2ray-rules-dat/releases | 每日 |
| v2fly | https://github.com/v2fly/domain-list-community | 每周 |
| 将其猫 | https://github.com/Loyalsoldier/geoip | 每周 |

**V2rayN中自动更新**：
```
参数设置
    ↓
规则设置
    ↓
订阅更新
    ↓
设置自动更新间隔
```

---

## 附录：参考资料

1. V2rayN官方仓库：https://github.com/2dust/v2rayN
2. Xray-core文档：https://xtls.github.io/config/
3. V2Ray文档：https://www.v2fly.org/config/
4. Loyalsoldier规则集：https://github.com/Loyalsoldier/v2ray-rules-dat
5. v2fly域名列表：https://github.com/v2fly/domain-list-community

---

## 结语

通过本报告，您应该能够：

✅ 理解V2rayN路由的工作原理
✅ 独立配置路由规则
✅ 实现链式代理防风控
✅ 让飞书直连、Claude走代理、Google使用专用链路
✅ 测试和调试配置

**记住核心原则**：
1. 规则从特殊到一般排列
2. 兜底规则必须有
3. 测试每个场景确保生效
4. 遇到问题先看日志

祝您使用顺利！

---

*报告生成时间：2026-05-24*
*版本：v1.0*
