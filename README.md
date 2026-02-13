# Phase III 配置说明文档

**版本**: 1.0  
**日期**: 2026-02-06  
**状态**: ✅ 准备完成

---

## 目录

1. [三目标权重配置](#三目标权重配置)
2. [部署顺序](#部署顺序)
3. [重试策略](#重试策略)
4. [日志位置](#日志位置)
5. [硬件需求](#硬件需求)
6. [云资源说明](#云资源说明)

---

## 三目标权重配置

Phase III 采用 **延迟(Latency) / 可靠性(Reliability) / 成本(Cost)** 三目标平衡模型。

### 默认配置

```json
{
  "config": {
    "reliability_weight": 1.2,
    "latency_weight": 0.4,
    "cost_weight": 0.3,
    "max_agent_load": 0.7,
    "load_threshold_high": 0.7,
    "load_threshold_low": 0.3
  }
}
```

### 权重说明

| 权重 | 默认值 | 范围 | 说明 |
|------|--------|------|------|
| **Reliability** | 1.2 | 0.5-2.0 | 成功率权重，越高越倾向选择稳定方案 |
| **Latency** | 0.4 | 0.1-1.0 | 延迟权重，越高越倾向选择快速方案 |
| **Cost** | 0.3 | 0.1-1.0 | 成本权重，越高越倾向选择低成本方案 |

### 调优建议

| 场景 | 配置 |
|------|------|
| **低延迟优先** | R=1.0, L=0.8, C=0.2 |
| **高可靠性优先** | R=1.5, L=0.3, C=0.3 |
| **低成本优先** | R=1.0, L=0.3, C=0.8 |
| **平衡** | R=1.2, L=0.4, C=0.3 |

---

## 部署顺序

### 完整部署 (Recommended)

```
Step 1: 环境检查
  └── python3 check_devices.py --verbose

Step 2: 配置环境
  └── chmod +x deploy.sh && ./deploy.sh --mode all

Step 3: 启动调度器
  └── python3 TASK_SCHEDULER.py

Step 4: 验证运行
  └── python3 check_devices.py
```

### 分步部署

| 顺序 | 步骤 | 命令 |
|------|------|------|
| 1 | 检查环境 | `./deploy.sh --mode check` |
| 2 | 配置本地 | `./deploy.sh --mode local` |
| 3 | 配置云端 | `./deploy.sh --mode cloud` |
| 4 | 启动模块 | `python3 TASK_SCHEDULER.py &` |

### 模块启动顺序

```
1. VALUE_MODEL.py        (价值计算)
2. DECISION_PROTOCOL.py  (决策选择)
3. TASK_SCHEDULER.py     (任务调度) ← 主入口
4. LOCAL_EXECUTOR.py     (本地执行)
5. COLLABORATIVE_EXECUTOR.py (协作执行)
6. CLOUD_GATEWAY.py     (云端调用)
7. FEEDBACK_AGGREGATOR.py (反馈学习)
8. VALUE_NEGOTIATION.py (奖励协商)
```

---

## 重试策略

### 云端重试配置

```json
{
  "cloud_retry_max": 2,
  "cloud_timeout_ms": 3000,
  "cloud_fallback_enabled": true
}
```

### 重试规则

| 场景 | 重试次数 | 间隔 |
|------|---------|------|
| 网络超时 | 2 | 1s, 2s |
| 服务不可用 | 1 | 5s |
| 认证失败 | 0 | 不重试 |
| 配额超限 | 0 | 不重试 |

### 本地重试配置

```json
{
  "local_retry_max": 3,
  "local_timeout_ms": 5000
}
```

### 任务执行超时

| 执行模式 | 超时时间 |
|---------|---------|
| Local | 5s |
| Collaborative | 10s |
| Cloud | 30s |

---

## 日志位置

### 日志文件结构

```
logs/
├── system.log         # 系统日志
├── error.log          # 错误日志
├── execution.log      # 执行日志
├── collaboration.log  # 协作日志
└── archive/           # 历史日志
    ├── system_2026-02-06.log
    └── ...
```

### 日志级别

| 级别 | 文件 | 说明 |
|------|------|------|
| DEBUG | execution.log | 详细执行信息 |
| INFO | system.log | 一般信息 |
| WARN | error.log | 警告信息 |
| ERROR | error.log | 错误信息 |

### 查看日志

```bash
# 实时查看系统日志
tail -f logs/system.log

# 查看错误日志
tail -50 logs/error.log

# 查看执行日志
grep "task_id" logs/execution.log
```

### 日志轮转

- **最大文件大小**: 10MB
- **保留数量**: 5个
- **压缩**: 旧日志自动压缩为 .gz

---

## 硬件需求

### 边缘设备需求

| 设备类型 | CPU | 内存 | 存储 | 网络 |
|---------|-----|------|------|------|
| **主节点** (树莓派4B) | 4核 @1.5GHz | 4GB | 16GB+ | WiFi/Eth |
| **协作节点** (Zero 2W) | 4核 @1GHz | 512MB | 8GB+ | WiFi |
| **执行节点** (ESP32-S3) | 双核 @240MHz | 2MB | - | WiFi |

### 软件依赖

```bash
# Python 3.8+
python3 --version

# 必需模块 (Python标准库)
- asyncio
- json
- datetime
- socket
- threading

# 可选模块
- numpy (加速计算)
- aiohttp (HTTP客户端)
```

### 网络要求

| 类型 | 要求 |
|------|------|
| 局域网 | 192.168.x.x 网段 |
| 端口 | 8000-8010 (默认) |
| 带宽 | ≥10Mbps |
| 延迟 | ≤50ms |

---

## 云资源说明

### 云端服务配置

```json
{
  "cloud": {
    "provider": "auto",  // auto/openai/anthropic
    "api_keys": {
      "openai": "${OPENAI_API_KEY}",
      "anthropic": "${ANTHROPIC_API_KEY}"
    },
    "endpoints": {
      "openai": "https://api.openai.com/v1",
      "anthropic": "https://api.anthropic.com/v1"
    }
  }
}
```

### 环境变量

```bash
# 设置API密钥
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-api03-..."

# 可选配置
export PHASE3_LOG_LEVEL="INFO"
export PHASE3_MAX_RETRIES="3"
```

### 云端成本估算

| 服务 | 单次成本 | 每日估算 | 月度估算 |
|------|---------|---------|---------|
| OpenAI GPT-4 | $0.03/1K tokens | $0.50 | $15.00 |
| OpenAI GPT-3.5 | $0.002/1K tokens | $0.10 | $3.00 |
| Anthropic Claude | $0.025/1K tokens | $0.40 | $12.00 |

### 云端预算控制

```json
{
  "budget": {
    "daily_limit": 1.0,      // 每日预算 $1
    "monthly_limit": 20.0,    // 每月预算 $20
    "alert_threshold": 0.8,   // 80% 告警
    "fallback_enabled": true  // 超预算回退到本地
  }
}
```

---

## 快速开始

### 1. 检查环境

```bash
python3 check_devices.py
```

预期输出:
```
[Agent Status]
  Total:  5
  Online: 1
  Offline: 4

[Agent List]
  [ON]  Local Executor       127.0.0.1      12.3ms
  [--] Raspberry Pi 4B      192.168.1.100  N/A
  [--] Raspberry Pi Zero    192.168.1.101  N/A
```

### 2. 部署系统

```bash
chmod +x deploy.sh
./deploy.sh --mode all
```

### 3. 启动服务

```bash
# 前台运行
python3 TASK_SCHEDULER.py

# 后台运行
nohup python3 TASK_SCHEDULER.py > logs/scheduler.log 2>&1 &
```

### 4. 验证运行

```bash
python3 check_devices.py
```

看到 Local Executor 为 [ON] 状态即表示系统正常运行。

---

## 故障排除

### 常见问题

| 问题 | 原因 | 解决方案 |
|------|------|---------|
| 端口被占用 | 8000端口已使用 | 修改端口或kill占用进程 |
| 连接超时 | 设备离线 | 检查网络连接 |
| 认证失败 | API密钥错误 | 检查环境变量 |
| 内存不足 | 设备配置过低 | 减少并发数 |

### 检查命令

```bash
# 检查端口占用
netstat -tlnp | grep 8000

# 检查Python进程
ps aux | grep python3

# 检查日志
tail -f logs/error.log
```

---

## 文件清单

```
phase3/
├── deploy.sh              # 部署脚本
├── check_devices.py       # 设备检查脚本
├── optimized_config.json  # 优化配置
├── README.md              # 本文档
│
├── 核心模块/
│   ├── VALUE_MODEL.py
│   ├── DECISION_PROTOCOL.py
│   ├── TASK_SCHEDULER.py
│   ├── VALUE_NEGOTIATION.py
│   ├── LOCAL_EXECUTOR.py
│   ├── COLLABORATIVE_EXECUTOR.py
│   ├── CLOUD_GATEWAY.py
│   └── FEEDBACK_AGGREGATOR.py
│
├── 文档/
│   ├── API_REFERENCE.md     # API参考
│   ├── TROUBLESHOOTING.md   # 故障排除
│   └── PHASE3_WEEK34_REPORT.md  # 测试报告
│
├── 示例/
│   ├── examples/
│   │   ├── 01_basic_task.py     # 基础任务示例
│   │   ├── 02_collaboration.py  # 协作执行示例
│   │   └── __init__.py
│   │
│   └── 运行示例
│       python3 examples/01_basic_task.py
│       python3 examples/02_collaboration.py
│
├── 日志/
│   └── logs/
│       ├── system.log
│       ├── error.log
│       ├── execution.log
│       └── collaboration.log
│
└── 报告/
    └── device_report.json
```

### 新增文档 (2026-02-06)

| 文件 | 描述 |
|------|------|
| `API_REFERENCE.md` | 完整API文档，所有类和方法说明 |
| `TROUBLESHOOTING.md` | 故障排除指南，常见问题和解决方案 |
| `examples/` | 使用示例脚本，可直接运行 |

---

## 下一步

1. **购买设备**: 树莓派4B + ESP32-S3
2. **配置网络**: 确保设备在同一局域网
3. **运行部署**: `./deploy.sh --mode all`
4. **验证运行**: `python3 check_devices.py`

---

*文档更新时间: 2026-02-06*
