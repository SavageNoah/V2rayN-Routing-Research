# V2rayN TUN 模式 + 路由分流配置方案

> 目标：Antigravity 正常使用不触发 Google 风控，国内应用保持直连速度
> 日期：2026-05-25

---

## 第一步：切换核心为 sing-box

V2rayN 默认使用 Xray-core，需要切换到 sing-box 以获得最佳 TUN + 进程路由支持。

```
V2rayN 主界面 → 参数设置 → Core类型设置 → 选择 sing-box
```

## 第二步：开启 TUN 模式

```
V2rayN 主界面 → 参数设置 → Core基础设置
  → TUN模式：启用
  → Stack：system（Windows 推荐，性能最好）
```

## 第三步：配置路由规则

在 V2rayN 的路由设置中，按以下优先级添加规则：

### 规则设计原则

```
[最特殊] 飞书/国内办公 → 直连（优先匹配，避免走代理变慢）
     ↓
[特殊] Google/Antigravity → 代理（防风控关键）
     ↓
[一般] 中国域名/IP → 直连（国内速度）
     ↓
[兜底] 其他所有 → 代理
```

### 完整路由规则 JSON

在 V2rayN 路由设置中，以 JSON 格式导入：

```json
[
  {
    "outboundTag": "direct",
    "domain": [
      "domain:feishu.cn",
      "domain:feishu.net",
      "domain:feishucdn.com",
      "domain:larksuite.com",
      "domain:bytedance.com",
      "domain:byteimg.com",
      "domain:pstatp.com"
    ],
    "enabled": true,
    "remarks": "飞书直连"
  },
  {
    "outboundTag": "proxy",
    "domain": [
      "geosite:google",
      "domain:googleapis.com",
      "domain:googleusercontent.com",
      "domain:gstatic.com",
      "domain:ggpht.com",
      "domain:youtube.com",
      "domain:ytimg.com",
      "domain:youtu.be"
    ],
    "enabled": true,
    "remarks": "Google/Antigravity走代理"
  },
  {
    "outboundTag": "proxy",
    "domain": [
      "domain:claude.ai",
      "domain:anthropic.com",
      "domain:api.anthropic.com",
      "domain:github.com",
      "domain:githubusercontent.com"
    ],
    "enabled": true,
    "remarks": "Claude/GitHub走代理"
  },
  {
    "outboundTag": "direct",
    "ip": ["geoip:private"],
    "enabled": true,
    "remarks": "局域网直连"
  },
  {
    "outboundTag": "direct",
    "domain": ["geosite:private"],
    "enabled": true,
    "remarks": "私有域名直连"
  },
  {
    "outboundTag": "direct",
    "ip": ["geoip:cn"],
    "enabled": true,
    "remarks": "中国IP直连"
  },
  {
    "outboundTag": "direct",
    "domain": ["geosite:cn"],
    "enabled": true,
    "remarks": "中国域名直连"
  },
  {
    "outboundTag": "proxy",
    "port": "0-65535",
    "enabled": true,
    "remarks": "默认代理"
  }
]
```

## 第四步：DNS 配置

防止 DNS 泄露导致 Google 风控。在 V2rayN 的 DNS 设置中：

```
远程DNS（用于代理域名解析）：
  https://1.1.1.1/dns-query
  或 https://8.8.8.8/dns-query

直连DNS（用于国内域名解析）：
  223.5.5.5
  或 119.29.29.29
```

## 第五步：防风控进阶

如果 Google 仍然风控，需要确保代理出口 IP 的质量：

1. **使用住宅 IP 落地节点** — 数据中心 IP 容易被 Google 识别
2. **固定出口 IP** — 不要频繁切换，Google 会检测 IP 跳变
3. **确保 DNS 不泄露** — Google 会交叉验证 DNS 来源和连接 IP
4. **链式代理（可选）**：入口节点(香港) → 落地节点(美国住宅IP)

## 速度优化说明

TUN 模式会接管所有流量，但路由规则确保：
- 国内流量（飞书、百度等）→ **直连**，速度不受影响
- 国外流量（Google、GitHub 等）→ **代理**，正常速度
- 局域网流量 → **直连**，不受影响

对国内应用的延迟影响仅增加约 1-3ms（TUN 封装开销），几乎无感。
