# API Reference

**版本**: 1.0  
**日期**: 2026-02-06

---

## 目录

1. [VALUE_MODEL](#value_model)
2. [DECISION_PROTOCOL](#decision_protocol)
3. [TASK_SCHEDULER](#task_scheduler)
4. [LOCAL_EXECUTOR](#local_executor)
5. [COLLABORATIVE_EXECUTOR](#collaborative_executor)
6. [CLOUD_GATEWAY](#cloud_gateway)
7. [FEEDBACK_AGGREGATOR](#feedback_aggregator)
8. [VALUE_NEGOTIATION](#value_negotiation)

---

## VALUE_MODEL

### 位置
`VALUE_MODEL.py`

### 类

#### `class VALUE_MODEL`

三目标价值计算模型。

```python
from VALUE_MODEL import VALUE_MODEL

vm = VALUE_MODEL(
    reliability_weight: float = 1.0,  # 可靠性权重
    latency_weight: float = 0.5,      # 延迟权重
    cost_weight: float = 0.3          # 成本权重
)
```

#### 方法

##### `calculate_value(task: Dict) -> Dict`

计算任务价值。

**参数**:
```python
task = {
    "task_id": "task_001",
    "complexity": 0.5,        # 复杂度 0-1
    "priority": 7,            # 优先级 1-10
    "factors": {
        "cached_data": True,  # 缓存命中
        "network_issue": False
    },
    "deadline_ms": 200       # 截止时间
}
```

**返回值**:
```python
{
    "total_value": 0.85,
    "components": {
        "reliability_score": 0.90,
        "latency_score": 0.80,
        "cost_score": 0.85
    },
    "decision": "execute",
    "confidence": 0.85
}
```

##### `calculate_latency(task: Dict) -> float`

计算预估延迟。

##### `calculate_cost(task: Dict) -> float`

计算预估成本。

##### `calculate_reliability(task: Dict) -> float`

计算预估可靠性。

---

## DECISION_PROTOCOL

### 位置
`DECISION_PROTOCOL.py`

### 类

#### `class DecisionProtocol`

决策协议，基于VALUE_MODEL进行决策。

```python
from DECISION_PROTOCOL import DecisionProtocol

dp = DecisionProtocol(
    value_model: VALUE_MODEL,  # VALUE_MODEL实例
    thresholds: Dict = None    # 决策阈值
)
```

#### 方法

##### `make_decision(task: Dict) -> DecisionResult`

做出执行决策。

**参数**: 同VALUE_MODEL.calculate_value

**返回值**:
```python
{
    "decision": "local",      # local/collab/cloud/reject
    "confidence": 0.85,
    "reason": "high_reliability",
    "alternative": "cloud",   # 备选方案
    "estimated_metrics": {
        "latency_ms": 150,
        "success_rate": 0.90,
        "cost": 0.10
    }
}
```

##### `select_mode(task: Dict) -> str`

选择执行模式。

**返回值**: `"local"` | `"collab"` | `"cloud"` | `"reject"`

---

## TASK_SCHEDULER

### 位置
`TASK_SCHEDULER.py`

### 类

#### `class TaskScheduler`

任务调度器，管理任务队列和Agent。

```python
from TASK_SCHEDULER import TaskScheduler

scheduler = TaskScheduler(
    config: Dict = None,  # 配置字典
    agents: List = None   # Agent列表
)
```

#### 方法

##### `add_task(task: Dict) -> str`

添加任务。

**参数**:
```python
{
    "task_id": "task_001",
    "type": "inference",      # 任务类型
    "data": {...},            # 任务数据
    "priority": 7,
    "timeout_ms": 5000
}
```

**返回值**: `task_id` 字符串

##### `get_next_task(agent_id: str) -> Optional[Dict]`

获取下一个任务。

##### `complete_task(task_id: str, result: Dict)`

完成任务。

##### `get_status() -> Dict`

获取调度器状态。

```python
{
    "pending_tasks": 10,
    "running_tasks": 5,
    "completed_tasks": 85,
    "failed_tasks": 2,
    "active_agents": 3,
    "queue_length": 10
}
```

---

## LOCAL_EXECUTOR

### 位置
`LOCAL_EXECUTOR.py`

### 类

#### `class LocalExecutor`

本地执行器，单Agent执行任务。

```python
from LOCAL_EXECUTOR import LocalExecutor

executor = LocalExecutor(
    agent_id: str = "local_001",
    config: Dict = None
)
```

#### 方法

##### `execute(task: Dict) -> ExecutionResult`

执行任务。

**返回值**:
```python
{
    "success": True,
    "task_id": "task_001",
    "result": {...},
    "latency_ms": 150,
    "cost": 0.05,
    "metrics": {
        "accuracy": 0.95,
        "confidence": 0.90
    }
}
```

##### `execute_with_retry(task: Dict, max_retries: int = 3)`

带重试执行。

---

## COLLABORATIVE_EXECUTOR

### 位置
`COLLABORATIVE_EXECUTOR.py`

### 类

#### `class CollaborativeExecutor`

协作执行器，多Agent协作执行。

```python
from COLLABORATIVE_EXECUTOR import CollaborativeExecutor

executor = CollaborativeExecutor(
    agents: List[str],        # Agent ID列表
    config: Dict = None
)
```

#### 方法

##### `execute(task: Dict) -> CollaborationResult`

协作执行任务。

**返回值**:
```python
{
    "success": True,
    "task_id": "task_001",
    "sub_results": [
        {"agent_id": "agent_1", "success": True, "result": {...}},
        {"agent_id": "agent_2", "success": True, "result": {...}}
    ],
    "aggregation_method": "weighted_average",
    "final_result": {...},
    "latency_ms": 300,
    "cost": 0.15
}
```

##### `decompose_task(task: Dict) -> List[Dict]`

分解任务。

##### `aggregate_results(sub_results: List[Dict]) -> Dict`

聚合结果。

---

## CLOUD_GATEWAY

### 位置
`CLOUD_GATEWAY.py`

### 类

#### `class CloudGateway`

云端网关，管理云端资源。

```python
from CLOUD_GATEWAY import CloudGateway

gateway = CloudGateway(
    provider: str = "auto",   # openai/anthropic/auto
    config: Dict = None
)
```

#### 方法

##### `execute(task: Dict) -> CloudResult`

云端执行。

**返回值**:
```python
{
    "success": True,
    "task_id": "task_001",
    "provider": "openai",
    "model": "gpt-4",
    "result": {...},
    "tokens_used": 1500,
    "cost_usd": 0.045,
    "latency_ms": 2500
}
```

##### `estimate_cost(task: Dict) -> float`

预估成本。

##### `check_budget() -> Dict`

检查预算。

```python
{
    "daily_used": 0.50,
    "daily_limit": 1.0,
    "monthly_used": 5.0,
    "monthly_limit": 20.0,
    "status": "ok"  # ok/warning/exceeded
}
```

---

## FEEDBACK_AGGREGATOR

### 位置
`FEEDBACK_AGGREGATOR.py`

### 类

#### `class FeedbackAggregator`

反馈聚合器，收集和聚合执行反馈。

```python
from FEEDBACK_AGGREGATOR import FeedbackAggregator

aggregator = FeedbackAggregator(
    config: Dict = None
)
```

#### 方法

##### `record(execution: Dict)`

记录执行结果。

##### `aggregate(period: str = "hour") -> Dict`

聚合周期统计。

```python
{
    "period": "hour",
    "timestamp": "2026-02-06T23:00:00Z",
    "total_tasks": 150,
    "success_rate": 0.92,
    "avg_latency_ms": 180,
    "total_cost": 12.50,
    "mode_distribution": {
        "local": 100,
        "collab": 30,
        "cloud": 20
    },
    "evolution_events": 3
}
```

##### `trigger_evolution() -> bool`

触发演化检查。

---

## VALUE_NEGOTIATION

### 位置
`VALUE_NEGOTIATION.py`

### 类

#### `class ValueNegotiation`

价值协商模块，管理Agent间奖励分配。

```python
from VALUE_NEGOTIATION import ValueNegotiation

negotiation = ValueNegotiation(
    agents: List[str],
    config: Dict = None
)
```

#### 方法

##### `bid(task: Dict, agent_id: str) -> float`

Agent对任务投标。

##### `allocate_reward(task: Dict, results: Dict) -> Dict`

分配奖励。

```python
{
    "task_id": "task_001",
    "total_reward": 1.0,
    "allocations": {
        "agent_1": 0.6,
        "agent_2": 0.4
    }
}
```

##### `get_credit_balance(agent_id: str) -> float`

获取信用余额。

---

## 完整使用示例

```python
import asyncio
from VALUE_MODEL import VALUE_MODEL
from DECISION_PROTOCOL import DecisionProtocol
from TASK_SCHEDULER import TaskScheduler
from LOCAL_EXECUTOR import LocalExecutor

async def main():
    # 1. 创建组件
    vm = VALUE_MODEL(reliability_weight=1.2, latency_weight=0.4)
    dp = DecisionProtocol(vm)
    scheduler = TaskScheduler()
    executor = LocalExecutor()
    
    # 2. 添加任务
    task = {
        "task_id": "test_001",
        "type": "inference",
        "data": {"input": "hello"},
        "priority": 7,
        "timeout_ms": 5000
    }
    
    # 3. 决策
    decision = dp.make_decision(task)
    print(f"Decision: {decision.decision}")
    
    # 4. 执行
    result = await executor.execute(task)
    print(f"Success: {result.success}")
    
    # 5. 反馈
    scheduler.complete_task("test_001", result)

asyncio.run(main())
```

---

*文档更新时间: 2026-02-06*
