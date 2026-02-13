# Phase III: 决策协议 (Decision Protocol)

**日期**: 2026-02-06  
**状态**: 开发中  
**依赖**: VALUE_MODEL.md

---

## 1. 协议概述

### 1.1 协议目标

定义agent在任务调度系统中的决策流程和交互规则。

### 1.2 协议参与者

| 角色 | 描述 | 职责 |
|------|------|------|
| **TaskManager** | 任务管理器 | 接收任务、分配、协调 |
| **Agent** | 执行agent | 本地/协作/云端执行 |
| **Memory** | 记忆模块 | 策略查询与存储 |
| **Outcome** | 结果模块 | 预测与记录 |
| **CloudGateway** | 云端网关 | 云端调用管理 |

### 1.3 协议流程

```
任务接收 → 价值评估 → 策略选择 → 执行决策 → 结果反馈 → 策略更新
    │           │           │           │           │           │
    ▼           ▼           ▼           ▼           ▼           ▼
  Input    ValueModel   Decision    Executor   Feedback   Evolution
```

---

## 2. 消息格式

### 2.1 任务消息

```python
@dataclass
class TaskMessage:
    """任务消息"""
    task_id: str
    task_type: str
    priority: int           # 1-10
    deadline: int           # ms
    complexity: float       # 0-1
    factors: Dict[str, bool]
    payload: Any = None
    
    # 元数据
    timestamp: str = None
    source: str = None
```

### 2.2 决策消息

```python
@dataclass
class DecisionMessage:
    """决策消息"""
    task_id: str
    decision: str           # local/collab/cloud/reject
    confidence: float       # 0-1
    reliability: float      # 预测可靠性
    latency: int            # 预测延迟 ms
    cost: float             # 预测成本
    
    # 决策依据
    reason: str = None
    factors: List[str] = None
```

### 2.3 执行结果

```python
@dataclass
class ExecutionResult:
    """执行结果"""
    task_id: str
    status: str             # success/failure/partial
    actual_latency: int     # ms
    actual_cost: float
    
    # 详细信息
    error: str = None
    retry_count: int = 0
    cloud_used: bool = False
```

---

## 3. 决策流程

### 3.1 决策状态机

```
                    ┌─────────────────┐
                    │   任务接收       │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │   快速过滤       │ ← 拒绝条件检查
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
     ┌────────▼────────┐     │    ┌────────▼────────┐
     │   检查Memory     │     │    │   检查Outcome    │
     │   策略缓存       │     │    │   成功率预测     │
     └────────┬────────┘     │    └────────┬────────┘
              │              │              │
              └──────────────┼──────────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
     ┌────────▼────────┐ ┌───▼────┐ ┌──────▼─────┐
     │ 置信度高 → 本地 │ │ 置信度中│ │ 置信度低  │
     └────────┬────────┘ │ → 协作 │ └─────┬──────┘
              │          └────┬────┘       │
              └───────────────┼────────────┘
                              │
              ┌───────────────┼────────────┐
              │               │            │
     ┌────────▼────────┐ ┌────▼────┐ ┌────▼─────┐
     │ 满足条件 → 执行 │ │ 协作   │ │ 检查云端 │
     └────────┬────────┘ └────┬────┘ └────┬────┘
              │               │           │
              │        ┌──────┴──────┐    │
              │        │  协商成功？  │    │
              │        └──────┬──────┘    │
              │               │           │
              │      ┌────────┴────────┐   │
              │      │                 │   │
     ┌────────▼───────▼─────┐   ┌──────▼───────┐
     │   回报执行结果       │   │   调用云端   │
     └──────────────────────┘   └─────────────┘
```

### 3.2 决策算法

```python
class DecisionProtocol:
    """决策协议"""
    
    def __init__(self, value_model, memory, outcome, agents):
        self.value_model = value_model
        self.memory = memory
        self.outcome = outcome
        self.agents = agents
    
    def make_decision(self, task: TaskMessage) -> DecisionMessage:
        """做出决策"""
        
        # Step 1: 快速过滤
        if self._should_reject(task):
            return DecisionMessage(
                task_id=task.task_id,
                decision="reject",
                confidence=0.0,
                reason="rejected_by_filter"
            )
        
        # Step 2: 查询Memory策略
        cached_strategy = self.memory.lookup({
            "type": task.task_type,
            "factors": task.factors
        })
        
        if cached_strategy and cached_strategy.confidence > 0.8:
            return self._use_cached_strategy(task, cached_strategy)
        
        # Step 3: Outcome预测
        predicted_success = self.outcome.predict_success({
            "factors": task.factors,
            "type": task.task_type
        })
        
        # Step 4: 价值评估
        weights = self.value_model.get_current_weights()
        value = self.value_model.calculate_value(task, weights)
        
        # Step 5: 决策选择
        return self._select_decision(task, value, predicted_success)
    
    def _should_reject(self, task: TaskMessage) -> bool:
        """判断是否应该拒绝"""
        # 极端低成功率
        if task.priority < 3 and task.factors.get("network_issue"):
            return True
        # 成本超限
        if self._cost_exceeds_budget(task):
            return True
        # 资源不可用
        if not self._has_available_agent(task):
            return True
        return False
    
    def _select_decision(self, task, value, predicted_success) -> DecisionMessage:
        """选择决策"""
        
        # 高置信 + 高可靠性 → 本地
        if value.reliability > 0.9 and value.cost < 0.3:
            return DecisionMessage(
                task_id=task.task_id,
                decision="local",
                confidence=predicted_success,
                reliability=value.reliability,
                latency=value.latency,
                cost=value.cost,
                reason="high_confidence_local"
            )
        
        # 中等置信 → 协作
        if value.reliability > 0.7:
            return DecisionMessage(
                task_id=task.task_id,
                decision="collab",
                confidence=predicted_success * 1.1,  # 协作提升
                reliability=value.reliability * 1.05,
                latency=value.latency * 1.5,
                cost=value.cost * 1.3,
                reason="medium_confidence_collaborate"
            )
        
        # 低置信 + 可接受成本 → 云端
        if self._can_use_cloud(task):
            return DecisionMessage(
                task_id=task.task_id,
                decision="cloud",
                confidence=predicted_success,
                reliability=min(0.99, value.reliability + 0.15),
                latency=min(2000, value.latency * 2),
                cost=value.cost * 2.0,
                reason="low_confidence_cloud"
            )
        
        # 最后手段 → 拒绝
        return DecisionMessage(
            task_id=task.task_id,
            decision="reject",
            confidence=0.0,
            reason="no_viable_option"
        )
```

---

## 4. 协作协议

### 4.1 协作请求

```python
@dataclass
class CollaborateRequest:
    """协作请求"""
    task_id: str
    requester: str
    task_type: str
    factors: Dict
    deadline: int  # ms
    offered_reward: float
    needed_capabilities: List[str]
```

### 4.2 协作响应

```python
@dataclass
class CollaborateResponse:
    """协作响应"""
    request_id: str
    responder: str
    decision: str  # accept/reject/defer
    committed_latency: int
    committed_cost: float
    reason: str = None
```

### 4.3 协商流程

```python
class NegotiationProtocol:
    """协商协议"""
    
    def __init__(self, agents):
        self.agents = agents
        self.pending_requests: Dict[str, CollaborateRequest] = {}
        self.negotiations: Dict[str, NegotiationSession] = {}
    
    def request_collaboration(self, request: CollaborateRequest) -> str:
        """发起协作请求"""
        request_id = self._generate_id()
        self.pending_requests[request_id] = request
        
        # 广播请求到合适agent
        for agent in self.agents:
            if self._can_help(agent, request):
                self._send_request(agent, request_id)
        
        return request_id
    
    def receive_response(self, response: CollaborateResponse):
        """接收响应"""
        session = self.negotiations.get(response.request_id)
        if not session:
            return
        
        if response.decision == "accept":
            session.add_participant(response.responder)
        elif response.decision == "reject":
            session.record_rejection(response.responder, response.reason)
    
    def finalize_negotiation(self, request_id: str) -> NegotiationResult:
        """完成协商"""
        session = self.negotiations.get(request_id)
        if not session:
            return None
        
        if len(session.participants) >= 2:
            return NegotiationResult(
                status="success",
                participants=session.participants,
                total_cost=session.total_cost,
                guaranteed_latency=session.max_latency
            )
        else:
            return NegotiationResult(
                status="failed",
                reason="insufficient_participants"
            )
```

---

## 5. 云端调用协议

### 5.1 调用条件

```python
CLOUD_USAGE_RULES = {
    # 允许条件 (OR)
    "allowed": [
        "local_confidence < 0.5",
        "task_complexity > 0.85",
        "retry_count >= 3 AND success_rate < 0.7",
        "reliability_required > 0.99",
    ],
    
    # 禁止条件 (OR)
    "forbidden": [
        "budget_exhausted",
        "network_unavailable",
        "latency_sensitive < 100ms",
    ],
    
    # 惩罚
    "penalties": {
        "cost": 2.0,        # 2倍成本
        "latency": 3.0,     # 3倍延迟
        "logging": True,    # 记录日志
    }
}
```

### 5.2 调用流程

```python
class CloudGatewayProtocol:
    """云端网关协议"""
    
    def __init__(self, budget_manager):
        self.budget_manager = budget_manager
        self.call_history = []
        self.total_cloud_calls = 0
    
    def request_cloud(self, task, reason) -> CloudDecision:
        """请求云端"""
        # 检查是否允许
        if not self._is_allowed(task):
            return CloudDecision(
                decision="denied",
                reason="cloud_not_allowed"
            )
        
        # 检查预算
        estimated_cost = self._estimate_cost(task)
        if not self.budget_manager.can_afford(estimated_cost):
            return CloudDecision(
                decision="denied",
                reason="budget_exceeded"
            )
        
        # 应用惩罚
        penalty = self._apply_penalty(task)
        
        # 记录调用
        self.call_history.append({
            "task": task.task_id,
            "reason": reason,
            "cost": estimated_cost,
            "timestamp": datetime.now()
        })
        self.total_cloud_calls += 1
        
        return CloudDecision(
            decision="approved",
            estimated_cost=estimated_cost,
            estimated_latency=task.deadline * 2,
            penalty_applied=penalty
        )
    
    def _apply_penalty(self, task) -> Dict:
        """应用惩罚"""
        return {
            "cost_multiplier": CLOUD_USAGE_RULES["penalties"]["cost"],
            "latency_multiplier": CLOUD_USAGE_RULES["penalties"]["latency"],
            "log_required": CLOUD_USAGE_RULES["penalties"]["logging"]
        }
```

---

## 6. 反馈协议

### 6.1 反馈消息

```python
@dataclass
class FeedbackMessage:
    """反馈消息"""
    task_id: str
    decision: str           # local/collab/cloud/reject
    actual_result: str      # success/failure
    
    # 性能指标
    predicted_latency: int
    actual_latency: int
    latency_error: float    # (actual - predicted) / predicted
    
    predicted_cost: float
    actual_cost: float
    cost_error: float
    
    # 学习信号
    decision_quality: float  # 1.0 = perfect, 0.0 = wrong
    should_update_memory: bool
```

### 6.2 反馈处理

```python
class FeedbackProtocol:
    """反馈协议"""
    
    def __init__(self, memory, outcome, dfa, evolution_controller):
        self.memory = memory
        self.outcome = outcome
        self.dfa = dfa
        self.evolution = evolution_controller
    
    def process_feedback(self, feedback: FeedbackMessage):
        """处理反馈"""
        # 1. 更新Memory
        if feedback.should_update_memory:
            self.memory.update(
                key=feedback.task_id,
                result={
                    "decision": feedback.decision,
                    "quality": feedback.decision_quality,
                    "success": feedback.actual_result == "success"
                }
            )
        
        # 2. 更新Outcome
        self.outcome.record(
            task={"factors": feedback.task_id},
            result=feedback.actual_result
        )
        
        # 3. 更新DFA
        self.dfa.learn(
            task={"decision": feedback.decision},
            success=feedback.actual_result == "success"
        )
        
        # 4. 检查是否需要演化
        self.evolution.check_and_evolve(feedback)
```

---

## 7. 异常处理

### 7.1 异常类型

| 异常类型 | 描述 | 处理策略 |
|----------|------|----------|
| **AgentUnavailable** | Agent不可用 | 重试其他agent或云端 |
| **Timeout** | 执行超时 | 重试或拒绝 |
| **BudgetExceeded** | 成本超限 | 降级到低成本方案 |
| **NetworkUnavailable** | 网络不可用 | 本地执行或拒绝 |

### 7.2 异常处理

```python
class ExceptionHandler:
    """异常处理器"""
    
    HANDLERS = {
        AgentUnavailable: "_handle_agent_unavailable",
        Timeout: "_handle_timeout",
        BudgetExceeded: "_handle_budget_exceeded",
        NetworkUnavailable: "_handle_network_unavailable"
    }
    
    def handle(self, exception, context):
        """处理异常"""
        handler_name = self.HANDLERS.get(type(exception))
        if handler_name:
            return getattr(self, handler_name)(exception, context)
        else:
            return self._default_handler(exception, context)
    
    def _handle_timeout(self, exception, context):
        """超时处理"""
        retry_count = context.get("retry_count", 0)
        
        if retry_count < 3:
            return HandlingAction(
                action="retry",
                strategy="switch_agent",
                new_agent=self._select_alternative_agent(context)
            )
        else:
            return HandlingAction(
                action="escalate",
                strategy="cloud_fallback"
            )
    
    def _handle_budget_exceeded(self, exception, context):
        """预算超限处理"""
        return HandlingAction(
            action="downgrade",
            strategy="local_only",
            max_cost=self._get_budget_remaining()
        )
```

---

## 8. 协议测试

### 8.1 测试用例

```python
class DecisionProtocolTest:
    """决策协议测试"""
    
    def test_normal_decision(self):
        """正常决策测试"""
        task = TaskMessage(
            task_id="test_001",
            task_type="standard",
            priority=5,
            deadline=500,
            complexity=0.5,
            factors={"cached_data": True, "proper_validation": True}
        )
        
        decision = protocol.make_decision(task)
        
        assert decision.decision == "local"
        assert decision.reliability > 0.9
        assert decision.cost < 0.3
    
    def test_rejection(self):
        """拒绝决策测试"""
        task = TaskMessage(
            task_id="test_002",
            task_type="network",
            priority=2,
            deadline=100,
            complexity=0.9,
            factors={"network_issue": True, "retry_needed": True}
        )
        
        decision = protocol.make_decision(task)
        
        assert decision.decision == "reject"
    
    def test_cloud_trigger(self):
        """云端触发测试"""
        task = TaskMessage(
            task_id="test_003",
            task_type="complex",
            priority=8,
            deadline=2000,
            complexity=0.95,
            factors={"retry_needed": True, "retry_count": 3}
        )
        
        decision = protocol.make_decision(task)
        
        assert decision.decision == "cloud"
```

---

## 9. 集成点

### 9.1 与VALUE_MODEL集成

```python
# 决策时获取权重
weights = value_model.get_current_weights()

# 计算任务价值
value = value_model.calculate_value(task, weights)

# 使用价值做决策
decision = protocol.select_by_value(task, value)
```

### 9.2 与Memory集成

```python
# 查询策略
strategy = memory.lookup(context)

# 更新策略
memory.update(key, result)
```

### 9.3 与Outcome集成

```python
# 预测成功率
success_rate = outcome.predict_success(task)

# 记录结果
outcome.record(task, result)
```

---

## 10. 监控指标

### 10.1 协议性能

| 指标 | 描述 | 阈值 |
|------|------|------|
| decision_latency | 决策延迟 | <10ms |
| negotiation_time | 协商时间 | <100ms |
| cloud_approval_rate | 云端批准率 | 10-30% |
| rejection_rate | 拒绝率 | 5-20% |

### 10.2 质量指标

| 指标 | 描述 | 阈值 |
|------|------|------|
| decision_accuracy | 决策正确率 | >90% |
| prediction_error | 预测误差 | <15% |
| evolution_triggers | 演化触发次数 | 可监控 |

---

## 总结

### 协议特点

| 特点 | 描述 |
|------|------|
| **清晰流程** | 任务→评估→选择→执行→反馈 |
| **异常处理** | 完善的异常处理机制 |
| **可测试** | 单元测试覆盖 |
| **可扩展** | 模块化设计 |

### 关键组件

| 组件 | 职责 |
|------|------|
| DecisionProtocol | 核心决策逻辑 |
| NegotiationProtocol | 协作协商 |
| CloudGatewayProtocol | 云端调用 |
| FeedbackProtocol | 反馈处理 |
| ExceptionHandler | 异常处理 |

---

*文档生成时间: 2026-02-06 21:20 GMT+8*  
*状态: 待集成测试*
