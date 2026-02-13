# Phase III 快速参考卡

**版本**: 1.0 | **日期**: 2026-02-06

---

## 常用命令速查

### 部署命令

```bash
# 检查环境
python3 check_devices.py --verbose

# 一键部署
chmod +x deploy.sh && ./deploy.sh --mode all

# 运行示例
python3 examples/01_basic_task.py
python3 examples/02_collaboration.py
```

### 日志命令

```bash
# 实时日志
tail -f logs/system.log

# 错误日志
tail -20 logs/error.log

# 搜索任务
grep "task_id" logs/execution.log
```

### 设备命令

```bash
# 复制到设备
scp -r phase3 pi@192.168.1.100:/home/pi/

# SSH连接
ssh pi@192.168.1.100
```

---

## 三目标权重速查

| 场景 | Reliability | Latency | Cost |
|------|-------------|---------|------|
| **默认** | 1.2 | 0.4 | 0.3 |
| 低延迟 | 1.0 | 0.8 | 0.2 |
| 高可靠 | 1.5 | 0.3 | 0.3 |
| 低成本 | 1.0 | 0.3 | 0.8 |

---

## 端口分配

| 服务 | 端口 | 说明 |
|------|------|------|
| Task Scheduler | 8000 | 主调度器 |
| Local Executor | 8001 | 本地执行 |
| Collab Executor | 8002 | 协作执行 |
| Cloud Gateway | 8003 | 云端网关 |
| Value Model | 8004 | 价值计算 |

---

## 超时配置

| 模式 | 默认超时 |
|------|---------|
| Local | 5s |
| Collaborative | 10s |
| Cloud | 30s |

---

## 状态检查

```bash
# 设备状态
python3 check_devices.py

# 预期输出
# [ON] Local Executor 127.0.0.1
# [--] Raspberry Pi 4B 192.168.1.100
```

---

## 快速配置修改

### 修改三目标权重

编辑 `optimized_config.json`:
```json
{
  "config": {
    "reliability_weight": 1.2,
    "latency_weight": 0.4,
    "cost_weight": 0.3
  }
}
```

### 修改云端预算

```json
{
  "budget": {
    "daily_limit": 1.0,
    "monthly_limit": 20.0
  }
}
```

---

## 错误代码速查

| 代码 | 含义 | 解决 |
|------|------|------|
| E001 | 端口占用 | kill占用进程或改端口 |
| E002 | 设备离线 | 检查网络连接 |
| E003 | 认证失败 | 检查API密钥 |
| E004 | 超时 | 增加timeout_ms |
| E005 | 内存不足 | 减少并发数 |

---

## 文件路径速查

| 用途 | 路径 |
|------|------|
| 配置文件 | `optimized_config.json` |
| 日志目录 | `logs/` |
| 示例脚本 | `examples/*.py` |
| API文档 | `API_REFERENCE.md` |
| 故障排除 | `TROUBLESHOOTING.md` |

---

*保持此卡片便于快速查阅*
