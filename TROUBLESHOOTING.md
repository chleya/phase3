# 故障排除指南

**版本**: 1.0  
**日期**: 2026-02-06

---

## 目录

1. [快速诊断](#快速诊断)
2. [常见问题](#常见问题)
3. [网络问题](#网络问题)
4. [执行问题](#执行问题)
5. [云端问题](#云端问题)

---

## 快速诊断

### 一键诊断

```bash
python3 check_devices.py --verbose
```

### 诊断检查项

| 检查项 | 命令 | 正常表现 |
|--------|------|---------|
| Python环境 | `python3 --version` | 3.8+ |
| 模块导入 | `python3 -c "import *"` | 无错误 |
| 端口监听 | `netstat -tlnp | grep 800` | 看到端口 |
| 日志错误 | `tail -50 logs/error.log` | 无ERROR |

---

## 常见问题

### Q1: 导入模块失败

**错误**:
```
ModuleNotFoundError: No module named 'VALUE_MODEL'
```

**原因**: Python路径未设置

**解决**:
```bash
cd /path/to/phase3
python3 -c "import sys; sys.path.insert(0, '.'); from VALUE_MODEL import VALUE_MODEL"
```

### Q2: 端口被占用

**错误**:
```
OSError: [Errno 98] Address already in use
```

**解决**:
```bash
# 查找占用端口的进程
lsof -i :8000

# 或使用其他端口
export PHASE3_PORT=8001
```

### Q3: 权限不足

**错误**:
```
PermissionError: [Errno 13] Permission denied
```

**解决**:
```bash
chmod +x deploy.sh
chmod +x check_devices.py
```

### Q4: 内存不足

**错误**:
```
MemoryError: Unable to allocate array
```

**解决**:
```bash
# 减少并发数
export PHASE3_MAX_CONCURRENT=2

# 或使用轻量模式
python3 TASK_SCHEDULER.py --lite
```

---

## 网络问题

### 问题: 无法连接设备

**症状**: `check_devices.py` 显示设备离线

**排查步骤**:

```bash
# 1. 检查设备IP
ping 192.168.1.100

# 2. 检查SSH端口
nc -zv 192.168.1.100 22

# 3. 检查Phase III端口
nc -zv 192.168.1.100 8000
```

**可能原因**:

| 原因 | 解决方案 |
|------|---------|
| 设备未开机 | 给设备上电 |
| 网络不通 | 检查路由器/网线 |
| IP错误 | 重新扫描: `nmap -sn 192.168.1.0/24` |
| 防火墙阻止 | 配置防火墙规则 |

### 问题: 延迟过高

**症状**: 延迟 > 500ms

**排查**:

```bash
# 测试网络延迟
ping -c 10 device_ip

# 查看当前负载
ssh pi@device "top -bn1 | head -5"
```

**解决方案**:

| 方案 | 效果 |
|------|------|
| 使用有线网络 | 延迟降低50-100ms |
| 减少并发数 | 降低网络拥塞 |
| 启用压缩传输 | 减少数据传输量 |

---

## 执行问题

### 问题: 任务执行失败

**症状**: 执行返回 `success: False`

**排查**:

```bash
# 查看执行日志
grep "task_id" logs/execution.log

# 查看错误日志
tail -20 logs/error.log
```

**常见原因**:

| 原因 | 解决方案 |
|------|---------|
| 任务超时 | 增加 `timeout_ms` |
| 输入格式错误 | 检查任务数据结构 |
| 资源不足 | 减少并发或升级硬件 |

### 问题: 协作执行失败

**症状**: 多个Agent部分失败

**排查**:

```python
# 查看子任务结果
result = await executor.execute(task)
for sub in result['sub_results']:
    if not sub['success']:
        print(f"{sub['agent_id']}: {sub.get('error')}")
```

**解决方案**:

| 策略 | 说明 |
|------|------|
| 增加重试次数 | `config['collab_retry_max'] = 3` |
| 减少协作人数 | `config['collab_max_agents'] = 2` |
| 切换为本地执行 | 改用 `LocalExecutor` |

### 问题: 负载不均衡

**症状**: 部分Agent过载，其他空闲

**排查**:

```bash
# 查看Agent负载
python3 check_devices.py | grep load
```

**解决方案**:

```json
// 调整负载均衡配置
{
  "load_balancing": {
    "max_agent_load": 0.7,
    "rebalance_interval_ms": 5000
  }
}
```

---

## 云端问题

### 问题: API调用失败

**错误**: `CloudGateway` 返回 `success: False`

**排查**:

```bash
# 检查API密钥
echo $OPENAI_API_KEY

# 测试API连接
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models
```

**常见原因**:

| 原因 | 错误码 | 解决方案 |
|------|--------|---------|
| API密钥错误 | 401 | 检查密钥设置 |
| 配额超限 | 429 | 等待或升级 |
| 网络超时 | - | 增加超时时间 |
| 服务不可用 | 503 | 使用备选提供商 |

### 问题: 成本超支

**症状**: 日账单 > 预期

**排查**:

```bash
# 查看云端使用统计
grep "cost_usd" logs/execution.log | awk '{sum+=$NF} END {print sum}'
```

**解决方案**:

```json
{
  "budget": {
    "daily_limit": 0.5,
    "alert_threshold": 0.8,
    "fallback_to_local": true
  }
}
```

### 问题: 响应慢

**症状**: 云端响应 > 10s

**可能原因**:

| 原因 | 解决方案 |
|------|---------|
| 网络延迟 | 使用本地代理 |
| 模型过大 | 使用轻量模型 |
| 请求过长 | 减少max_tokens |

---

## 日志分析

### 关键日志文件

| 文件 | 用途 |
|------|------|
| `logs/error.log` | 错误信息 |
| `logs/execution.log` | 执行详情 |
| `logs/system.log` | 系统状态 |
| `logs/collaboration.log` | 协作日志 |

### 日志级别

```python
# 在代码中设置
import logging
logging.basicConfig(level=logging.DEBUG)  # DEBUG/INFO/WARNING/ERROR
```

### 日志搜索

```bash
# 搜索特定任务
grep "task_001" logs/execution.log

# 搜索错误
grep "ERROR" logs/error.log

# 搜索云端调用
grep "cloud" logs/execution.log
```

---

## 联系支持

如果以上方案无法解决问题:

1. 收集诊断信息:
```bash
python3 check_devices.py > device_report.txt
tar -czf logs.tar.gz logs/
```

2. 查看文档:
   - [README.md](README.md)
   - [API_REFERENCE.md](API_REFERENCE.md)

3. 提交问题报告

---

*文档更新时间: 2026-02-06*
