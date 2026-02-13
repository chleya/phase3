# Phase III: 三目标价值模型 (Tri-Objective Value Model)

**日期**: 2026-02-06  
**状态**: 开发中

---

## 1. 模型定义

### 核心概念

三目标价值模型定义了agent在资源受限环境下必须持续权衡的三个核心目标：

| 目标 | 描述 | 单位 | 优化方向 |
|------|------|------|----------|
| **Latency (L)** | 延迟/响应时间 | ms | 最小化 |
| **Reliability (R)** | 可靠性/成功率 | 0-1 | 最大化 |
| **Cost (C)** | 执行成本 | token/资源 | 最小化 |

### 数学表达

```
任务价值 V = α · R - β · L_norm - γ · C_norm

其中:
- R ∈ [0, 1] 任务成功率
- L_norm ∈ [0, 1] 归一化延迟
- C_norm ∈ [0, 1] 归一化成本
- α, β, γ ∈ [0, 1] 动态权重
```

---

## 2. 目标详细定义

### 2.1 Latency (延迟)

```
L = L_local · w_local + L_collab · w_collab + L_cloud · w_cloud

组成部分:
- L_local: 本地执行时间 (目标: <100ms)
- L_collab: 协作通信时间 (目标: <200ms)
- L_cloud: 云端往返时间 (目标: <2000ms)

权重:
- w_local = 1.0 (本地权重)
- w_collab = 1.5 (协作权重，增加协商开销)
- w_cloud = 2.0 (云端权重，增加网络开销)
```

### 2.2 Reliability (可靠性)

```
R = R_base · Π_factors · Π_conditions

基础可靠性:
- R_base = 0.85 (agent基础成功率)

正向因素 (乘法提升):
- cached_data: ×1.15
- proper_validation: ×1.15
- validation_passed: ×1.15
- type_check: ×1.10
- value_check: ×1.10

负向因素 (乘法下降):
- retry_needed: ×0.70
- timeout: ×0.70
- network_issue: ×0.70
- memory_limit: ×0.80
- data_too_large: ×0.85

条件乘数:
- 简单任务: ×1.0
- 标准任务: ×0.95
- 复杂任务: ×0.85
```

### 2.3 Cost (成本)

```
C = C_local + C_collab + C_cloud + C_failure

成本组成:
- C_local: 0.1 (本地算力成本)
- C_collab: 0.3 (协作通信成本)
- C_cloud: 1.0 (云端API调用成本)
- C_failure: 0.5 (失败重试成本)

特殊成本:
- 紧急任务: ×1.5
- 高优先级: ×1.2
- 批量任务: ×0.8 (规模经济)
```

---

## 3. 动态权重系统

### 3.1 权重公式

```
α(t) = α_base · f_performance(t)
β(t) = β_base · f_latency_pressure(t)
γ(t) = γ_base · f_cost_pressure(t)

其中:
- f_performance(t): 性能调节因子
- f_latency_pressure(t): 延迟压力因子
- f_cost_pressure(t): 成本压力因子
```

### 3.2 压力调节

```python
class PressureSystem:
    """压力调节系统"""
    
    def __init__(self):
        self.performance_pressure = 0.0
        self.latency_pressure = 0.0
        self.cost_pressure = 0.0
    
    def update(self, metrics):
        """根据当前指标更新压力"""
        # 性能压力
        if metrics.success_rate < 0.9:
            self.performance_pressure += 0.1
        else:
            self.performance_pressure = max(0, self.performance_pressure - 0.05)
        
        # 延迟压力
        if metrics.avg_latency > 200:
            self.latency_pressure += 0.15
        else:
            self.latency_pressure = max(0, self.latency_pressure - 0.05)
        
        # 成本压力
        if metrics.total_cost > metrics.budget:
            self.cost_pressure += 0.2
        else:
            self.cost_pressure = max(0, self.cost_pressure - 0.1)
    
    def get_weights(self):
        """获取当前权重"""
        return {
            "reliability": 1.0 + self.performance_pressure,
            "latency": 0.5 + self.latency_pressure,
            "cost": 0.3 + self.cost_pressure
        }
```

### 3.3 权重示例

| 场景 | α (可靠性) | β (延迟) | γ (成本) |
|------|------------|----------|----------|
| **正常** | 1.0 | 0.5 | 0.3 |
| **高性能需求** | 1.5 | 0.5 | 0.3 |
| **低延迟需求** | 1.0 | 1.0 | 0.3 |
| **低成本需求** | 1.0 | 0.5 | 0.8 |
| **全成本敏感** | 0.8 | 0.5 | 1.5 |
| **危机模式** | 2.0 | 1.5 | 0.5 |

---

## 4. 决策边界

### 4.1 决策矩阵

| 条件 | 本地执行 | 协作执行 | 云端升级 | 拒绝任务 |
|------|----------|----------|----------|----------|
| R ≥ 0.9, C ≤ 0.2 | ✅ | - | - | - |
| R ≥ 0.8, C ≤ 0.3 | ✅ | ⚠️ | - | - |
| R < 0.5, C > 0.5 | - | - | ⚠️ | ✅ |
| R < 0.3 | - | - | - | ✅ |
| cost/budget > 1.0 | - | ⚠️ | ❌ | ⚠️ |

### 4.2 云端调用条件

```python
CLOUD_TRIGGERS = {
    # 触发条件 (满足任一即允许)
    "low_confidence": lambda r: r < 0.5,                    # 本地置信度低
    "high_complexity": lambda c: c > 0.8,                   # 任务复杂度高
    "retry_overflow": lambda r: r >= 3,                    # 重试次数过多
    "reliability_demand": lambda r: r > 0.99,             # 需要极高可靠性
    
    # 禁止条件 (满足任一即禁止)
    "cost_exceeded": lambda c: c > 1.0,                    # 成本超限
    "latency_sensitive": lambda l: l < 50,                 # 延迟敏感任务
    "network_unstable": lambda n: n.packet_loss > 0.3,     # 网络不稳定
}
```

---

## 5. 价值池分配

### 5.1 分配规则

```python
VALUE_POOL = {
    # 基础分配
    "executor": 0.6,      # 执行者获得60%
    "collaborators": 0.3, # 协作者获得30%
    "system": 0.1,        # 系统保留10%
    
    # 特殊情况
    "cloud_assist": {
        "executor": 0.4,
        "cloud_service": 0.4,
        "system": 0.2,
    },
    
    "rejected": {
        "executor": 0.0,
        "system": 0.1,    # 拒绝奖励系统保留
    }
}
```

### 5.2 奖励累积

```python
class RewardAccumulator:
    """奖励累积器"""
    
    def __init__(self):
        self.agent_rewards = {}
        self.system_pool = 0.0
    
    def add_reward(self, task_result):
        """添加任务奖励"""
        base_reward = 1.0
        
        # 成功奖励
        if task_result.success:
            reward = base_reward
        else:
            reward = base_reward * 0.3  # 失败也有部分奖励
    
    def distribute(self, agents):
        """分配给agent"""
        for agent in agents:
            self.agent_rewards[agent] += self.get_agent_share(agent)
    
    def get_agent_share(self, agent):
        """计算agent份额"""
        performance = agent.success_rate
        participation = agent.task_count / self.total_tasks
        return performance * participation * self.total_pool
```

---

## 6. 演化机制

### 6.1 演化触发器

```python
EVOLUTION_TRIGGERS = {
    "performance_drop": {
        "threshold": 0.1,  # 性能下降10%触发
        "action": "retune_weights"
    },
    "environment_change": {
        "indicator": "task_distribution_shift",
        "action": "adapt_strategy"
    },
    "periodic_check": {
        "interval": "1h",
        "action": "optimize_weights"
    },
    "cost_alert": {
        "threshold": "budget_90%",
        "action": "cost_optimization"
    }
}
```

### 6.2 权重演化

```python
def evolve_weights(self, history):
    """根据历史数据演化权重"""
    # 分析历史表现
    perf_data = self.analyze_performance(history)
    
    # 调整权重
    if perf_data.success_rate < 0.9:
        # 需要提高可靠性权重
        self.alpha *= 1.1
    elif perf_data.avg_latency > 200:
        # 需要降低延迟
        self.beta *= 1.15
    elif perf_data.cost_efficiency > 1.2:
        # 需要控制成本
        self.gamma *= 1.2
    
    # 归一化权重
    total = self.alpha + self.beta + self.gamma
    self.alpha /= total
    self.beta /= total
    self.gamma /= total
    
    return {
        "reliability": self.alpha,
        "latency": self.beta,
        "cost": self.gamma
    }
```

---

## 7. 与Phase II组件的集成

### 7.1 Evo-Memory 集成

```python
# Memory 提供置信度
memory_confidence = memory.lookup(context)
reliability = R_base * memory_confidence.confidence

# 策略沉淀到Memory
memory.store(
    key=str(task_type + agent_type),
    value={
        "optimal_strategy": decision,
        "weight_config": current_weights,
        "success_rate": success_rate
    }
)
```

### 7.2 Evo-Outcome 集成

```python
# Outcome 提供成功率预测
predicted_success = outcome.predict_success({
    "factors": task.factors,
    "type": task.type
})

# 记录执行结果
outcome.record(task, result)
```

### 7.3 Evo-DFA 集成

```python
# DFA 学习决策策略
dfa.learn(
    task={"depth": task.complexity, **task.factors},
    success=task_result.success
)

# 获取DFA建议
dfa_accuracy = dfa.get_accuracy(task.complexity)
```

---

## 8. 测试用例

### 8.1 正常场景

```python
def test_normal_scenario():
    """正常负载场景"""
    task = Task(
        type="standard",
        factors={"cached_data": True, "proper_validation": True}
    )
    
    # 应该选择本地执行
    decision = DECISION_MATRIX[task.type][task.factors]
    assert decision == "local"
    
    # 计算价值
    value = calculate_value(task, weights=NORMAL_WEIGHTS)
    assert value.reliability > 0.9
    assert value.latency < 100
    assert value.cost < 0.2
```

### 8.2 高成本场景

```python
def test_high_cost_scenario():
    """成本敏感场景"""
    pressure = PressureSystem()
    pressure.cost_pressure = 1.5
    
    weights = pressure.get_weights()
    assert weights["cost"] > 1.5
    assert weights["reliability"] < 1.0
```

### 8.3 云端触发场景

```python
def test_cloud_trigger():
    """云端调用触发测试"""
    task = Task(
        complexity=0.9,
        retry_count=3,
        factors={"network_issue": True}
    )
    
    # 应该触发云端
    should_cloud = check_cloud_triggers(task)
    assert should_cloud == True
```

---

## 9. 指标监控

### 9.1 实时指标

| 指标 | 描述 | 告警阈值 |
|------|------|----------|
| success_rate | 成功率 | <90% |
| avg_latency | 平均延迟 | >200ms |
| cost_efficiency | 成本效率 | >1.2x |
| cloud_ratio | 云端调用比例 | >10% |
| rejection_rate | 拒绝率 | >20% |

### 9.2 历史指标

```python
METRICS_HISTORY = {
    "1h": [],      # 1小时滑动窗口
    "24h": [],     # 24小时滑动窗口
    "7d": [],      # 7天滑动窗口
}

def update_metrics(metric):
    """更新指标历史"""
    for window in METRICS_HISTORY:
        METRICS_HISTORY[window].append(metric)
        if len(METRICS_HISTORY[window]) > window_size[window]:
            METRICS_HISTORY[window].pop(0)
```

---

## 10. 总结

### 模型特点

| 特点 | 描述 |
|------|------|
| **三目标平衡** | 延迟、可靠性、成本持续权衡 |
| **动态权重** | 根据环境自动调节 |
| **演化能力** | 根据历史学习优化 |
| **云端定位** | 高代价外源器官 |
| **Phase II集成** | 复用Memory/Outcome/DFA |

### 关键创新

1. **张力驱动演化**: 三目标不可同时最大化 → 系统必须学习权衡
2. **压力响应**: 动态调整优先级
3. **价值池分配**: 激励协作

---

*文档生成时间: 2026-02-06 21:15 GMT+8*  
*状态: 待集成测试*
