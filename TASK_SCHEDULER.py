"""
Phase III: 任务调度引擎 (Task Scheduler)

核心组件：
- 接收任务
- 协调agent执行
- 管理执行状态
- 收集执行结果
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json
import asyncio
from collections import defaultdict
from abc import ABC, abstractmethod

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from VALUE_MODEL import VALUE_MODEL, PressureSystem
from DECISION_PROTOCOL import DecisionProtocol, FeedbackProtocol


class TaskType(Enum):
    """任务类型"""
    LIGHT = "light"           # 轻量任务
    STANDARD = "standard"     # 标准任务
    COMPLEX = "complex"       # 复杂任务
    CRITICAL = "critical"     # 关键任务


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    QUEUED = "queued"
    DECIDING = "deciding"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


class AgentStatus(Enum):
    """Agent状态"""
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"


@dataclass
class Task:
    """任务定义"""
    task_id: str
    task_type: TaskType
    priority: int                    # 1-10
    deadline: int                    # ms
    complexity: float                # 0-1
    factors: Dict[str, bool]        # 执行因素
    payload: Any = None
    
    # 元数据
    created_at: datetime = None
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent: str = None
    
    # 决策信息
    decision: str = None
    predicted_reliability: float = 0.0
    predicted_latency: int = 0
    predicted_cost: float = 0.0
    
    # 执行结果
    result: Dict = None
    actual_latency: int = 0
    actual_cost: float = 0.0
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


@dataclass
class Agent:
    """Agent定义"""
    agent_id: str
    agent_type: str
    capabilities: List[str]
    max_concurrent: int = 3
    timeout: int = 30000           # ms
    
    # 状态
    status: AgentStatus = AgentStatus.IDLE
    current_tasks: List[str] = field(default_factory=list)
    success_count: int = 0
    failure_count: int = 0
    
    # 性能指标
    avg_latency: float = 0.0
    avg_cost: float = 0.0
    
    def can_handle(self, task: Task) -> bool:
        """检查是否能处理任务"""
        return task.task_type.value in self.capabilities
    
    def get_load(self) -> float:
        """获取负载率"""
        return len(self.current_tasks) / self.max_concurrent
    
    def is_available(self) -> bool:
        """检查是否可用"""
        return (
            self.status == AgentStatus.IDLE and
            len(self.current_tasks) < self.max_concurrent
        )


class TaskScheduler:
    """任务调度器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or self._default_config()
        
        # 组件
        self.value_model = VALUE_MODEL()
        self.pressure_system = PressureSystem()
        self.decision_protocol = DecisionProtocol(self.value_model)
        self.feedback_protocol = FeedbackProtocol()
        
        # 状态
        self.tasks: Dict[str, Task] = {}
        self.agents: Dict[str, Agent] = {}
        self.task_queue: List[Task] = []
        self.execution_history: List[Dict] = []
        
        # 统计
        self.stats = {
            "total_tasks": 0,
            "completed_tasks": 0,
            "failed_tasks": 0,
            "rejected_tasks": 0,
            "cloud_calls": 0,
            "avg_decision_time": 0,
            "total_cost": 0.0
        }
        
        # 回调
        self.on_task_completed: List[Callable] = []
        self.on_task_failed: List[Callable] = []
        self.on_agent_status_change: List[Callable] = []
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "max_queue_size": 1000,
            "decision_timeout": 5000,     # ms
            "execution_timeout": 30000,     # ms
            "budget_per_hour": 100.0,
            "cloud_budget_ratio": 0.3,     # 30%预算用于云端
            "enable_negotiation": True,
            "enable_cloud_fallback": True,
        }
    
    # ==================== Agent管理 ====================
    
    def register_agent(self, agent: Agent):
        """注册agent"""
        self.agents[agent.agent_id] = agent
        print(f"[Scheduler] Agent registered: {agent.agent_id} ({agent.agent_type})")
    
    def unregister_agent(self, agent_id: str):
        """注销agent"""
        if agent_id in self.agents:
            del self.agents[agent_id]
            print(f"[Scheduler] Agent unregistered: {agent_id}")
    
    def get_available_agents(self, task: Task) -> List[Agent]:
        """获取可用agent"""
        available = [
            a for a in self.agents.values()
            if a.can_handle(task) and a.is_available()
        ]
        # 按负载排序
        available.sort(key=lambda a: a.get_load())
        return available
    
    # ==================== 任务管理 ====================
    
    def submit_task(self, task: Task) -> str:
        """提交任务"""
        # 检查队列大小
        if len(self.task_queue) >= self.config["max_queue_size"]:
            raise ValueError("Task queue is full")
        
        # 设置状态
        task.status = TaskStatus.QUEUED
        self.tasks[task.task_id] = task
        self.task_queue.append(task)
        self.task_queue.sort(key=lambda t: -t.priority)  # 按优先级排序
        
        self.stats["total_tasks"] += 1
        
        print(f"[Scheduler] Task queued: {task.task_id} (type={task.task_type.value}, priority={task.priority})")
        
        return task.task_id
    
    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            if task.status in [TaskStatus.PENDING, TaskStatus.QUEUED]:
                task.status = TaskStatus.REJECTED
                self.stats["rejected_tasks"] += 1
                return True
        return False
    
    # ==================== 调度循环 ====================
    
    async def run_scheduler(self):
        """运行调度器主循环"""
        print("[Scheduler] Starting scheduler loop...")
        
        while True:
            try:
                # 处理队列
                await self._process_queue()
                
                # 更新压力
                self._update_pressure()
                
                # 等待
                await asyncio.sleep(0.1)  # 100ms检查周期
                
            except asyncio.CancelledError:
                print("[Scheduler] Scheduler loop cancelled")
                break
            except Exception as e:
                print(f"[Scheduler] Error in scheduler loop: {e}")
                await asyncio.sleep(1)
    
    async def _process_queue(self):
        """处理任务队列"""
        for task in list(self.task_queue):
            if task.status != TaskStatus.QUEUED:
                continue
            
            # 获取可用agent
            agents = self.get_available_agents(task)
            
            if not agents:
                continue  # 等待可用agent
            
            # 做决策
            decision = await self._make_decision(task)
            
            if decision["action"] == "execute":
                # 分配执行
                await self._execute_task(task, decision["agent"], decision["strategy"])
            elif decision["action"] == "reject":
                # 拒绝任务
                self._reject_task(task, decision["reason"])
            elif decision["action"] == "cloud":
                # 云端调用
                await self._cloud_execute(task)
    
    async def _make_decision(self, task: Task) -> Dict:
        """做出调度决策"""
        task.status = TaskStatus.DECIDING
        
        start_time = datetime.now()
        
        # 获取权重
        weights = self.value_model.get_current_weights()
        
        # 预测成功率
        predicted_success = self._predict_success(task)
        
        # 价值评估
        value = self.value_model.calculate_value(task, weights)
        
        # 决策选择
        decision = self._select_strategy(task, value, predicted_success)
        
        decision_time = (datetime.now() - start_time).total_seconds() * 1000
        self._update_avg_decision_time(decision_time)
        
        return decision
    
    def _select_strategy(self, task: Task, value: Dict, predicted_success: float) -> Dict:
        """选择策略"""
        
        # 高置信 + 高可靠 → 本地执行
        if value["reliability"] > 0.9 and value["cost"] < 0.3:
            agents = self.get_available_agents(task)
            if agents:
                return {
                    "action": "execute",
                    "agent": agents[0],
                    "strategy": "local",
                    "predicted_latency": value["latency"],
                    "predicted_cost": value["cost"]
                }
        
        # 中等置信 → 协作执行
        if value["reliability"] > 0.7:
            if self.config["enable_negotiation"]:
                agents = self.get_available_agents(task)[:2]
                if len(agents) >= 2:
                    return {
                        "action": "execute",
                        "agent": agents[0],
                        "strategy": "collaborative",
                        "collaborators": [a.agent_id for a in agents[1:]],
                        "predicted_latency": value["latency"] * 1.5,
                        "predicted_cost": value["cost"] * 1.3
                    }
        
        # 低置信 → 云端
        if self.config["enable_cloud_fallback"]:
            if self._can_use_cloud(task):
                return {
                    "action": "cloud",
                    "strategy": "cloud_fallback",
                    "predicted_latency": min(2000, value["latency"] * 2),
                    "predicted_cost": value["cost"] * 2.0
                }
        
        # 最后手段 → 拒绝
        return {
            "action": "reject",
            "reason": "no_viable_strategy"
        }
    
    async def _execute_task(self, task: Task, agent: Agent, strategy: str):
        """执行任务"""
        task.status = TaskStatus.EXECUTING
        task.assigned_agent = agent.agent_id
        task.decision = strategy
        
        # 更新agent状态
        agent.current_tasks.append(task.task_id)
        if len(agent.current_tasks) >= agent.max_concurrent:
            agent.status = AgentStatus.BUSY
        
        start_time = datetime.now()
        
        try:
            # 模拟执行
            result = await self._simulate_execution(task, agent)
            
            # 计算实际指标
            actual_latency = (datetime.now() - start_time).total_seconds() * 1000
            
            # 记录结果
            task.result = result
            task.actual_latency = actual_latency
            task.actual_cost = self._calculate_cost(task, strategy)
            
            # 更新统计
            self._update_stats(task, result, actual_latency)
            
            # 更新agent性能
            self._update_agent_performance(task, agent)
            
            # 处理反馈
            await self._process_feedback(task)
            
            task.status = TaskStatus.COMPLETED
            self.stats["completed_tasks"] += 1
            
            print(f"[Scheduler] Task completed: {task.task_id} "
                  f"(latency={actual_latency:.0f}ms, result={result['status']})")
            
            # 回调
            for callback in self.on_task_completed:
                try:
                    callback(task)
                except Exception as e:
                    print(f"[Scheduler] Callback error: {e}")
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.result = {"status": "error", "error": str(e)}
            self.stats["failed_tasks"] += 1
            
            print(f"[Scheduler] Task failed: {task.task_id} ({e})")
            
            for callback in self.on_task_failed:
                try:
                    callback(task)
                except Exception as e:
                    print(f"[Scheduler] Callback error: {e}")
        
        finally:
            # 清理agent状态
            if task.task_id in agent.current_tasks:
                agent.current_tasks.remove(task.task_id)
            if agent.status == AgentStatus.BUSY and len(agent.current_tasks) < agent.max_concurrent:
                agent.status = AgentStatus.IDLE
    
    async def _simulate_execution(self, task: Task, agent: Agent) -> Dict:
        """模拟执行"""
        import random
        
        # 基于预测成功率决定结果
        predicted = task.predicted_reliability if task.predicted_reliability else 0.8
        
        # 添加一些随机性
        actual_success_rate = predicted * (0.9 + random.random() * 0.2)
        
        # 模拟执行时间
        base_latency = task.predicted_latency if task.predicted_latency else 100
        actual_latency = base_latency * (0.8 + random.random() * 0.4)
        
        await asyncio.sleep(actual_latency / 1000)  # 转换为秒
        
        if random.random() < actual_success_rate:
            return {
                "status": "success",
                "output": f"Result for {task.task_id}",
                "confidence": actual_success_rate
            }
        else:
            return {
                "status": "failure",
                "error": "execution_failed",
                "confidence": actual_success_rate
            }
    
    async def _cloud_execute(self, task: Task):
        """云端执行"""
        task.status = TaskStatus.EXECUTING
        task.decision = "cloud"
        
        self.stats["cloud_calls"] += 1
        
        start_time = datetime.now()
        
        try:
            # 模拟云端调用
            await asyncio.sleep(1.0)  # 假设云端需要1秒
            
            result = {
                "status": "success",
                "output": f"Cloud result for {task.task_id}",
                "source": "cloud"
            }
            
            actual_latency = (datetime.now() - start_time).total_seconds() * 1000
            task.actual_latency = actual_latency
            task.actual_cost = self._calculate_cost(task, "cloud")
            task.result = result
            
            task.status = TaskStatus.COMPLETED
            self.stats["completed_tasks"] += 1
            
            print(f"[Scheduler] Cloud task completed: {task.task_id} "
                  f"(latency={actual_latency:.0f}ms)")
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.result = {"status": "error", "error": str(e)}
            self.stats["failed_tasks"] += 1
    
    def _reject_task(self, task: Task, reason: str):
        """拒绝任务"""
        task.status = TaskStatus.REJECTED
        task.result = {"status": "rejected", "reason": reason}
        self.stats["rejected_tasks"] += 1
        
        # 从队列移除
        if task in self.task_queue:
            self.task_queue.remove(task)
        
        print(f"[Scheduler] Task rejected: {task.task_id} ({reason})")
    
    # ==================== 辅助方法 ====================
    
    def _predict_success(self, task: Task) -> float:
        """预测成功率"""
        base = 0.8
        
        # 根据因素调整
        for factor, present in task.factors.items():
            if present:
                if factor in ["cached_data", "proper_validation"]:
                    base += 0.1
                elif factor in ["network_issue", "retry_needed"]:
                    base -= 0.2
        
        return max(0.1, min(0.99, base))
    
    def _calculate_cost(self, task: Task, strategy: str) -> float:
        """计算成本"""
        base_costs = {
            "local": 0.1,
            "collaborative": 0.3,
            "cloud": 1.0
        }
        
        base = base_costs.get(strategy, 0.2)
        
        # 根据复杂度调整
        base *= (0.5 + task.complexity * 0.5)
        
        return base
    
    def _can_use_cloud(self, task: Task) -> bool:
        """检查是否可以使用云端"""
        # 检查预算
        cloud_budget = self.config["budget_per_hour"] * self.config["cloud_budget_ratio"]
        if self.stats["total_cost"] >= cloud_budget:
            return False
        
        # 检查条件
        if task.priority < 5:
            return False
        
        return True
    
    def _update_pressure(self):
        """更新压力系统"""
        metrics = {
            "success_rate": self._get_success_rate(),
            "avg_latency": self._get_avg_latency(),
            "total_cost": self.stats["total_cost"],
            "budget": self.config["budget_per_hour"]
        }
        
        self.pressure_system.update(metrics)
    
    def _update_stats(self, task: Task, result: Dict, latency: int):
        """更新统计"""
        self.stats["total_cost"] += task.actual_cost
        
        if result["status"] == "success":
            self.stats["completed_tasks"] += 1
        else:
            self.stats["failed_tasks"] += 1
    
    def _update_agent_performance(self, task: Task, agent: Agent):
        """更新agent性能"""
        if task.result["status"] == "success":
            agent.success_count += 1
        else:
            agent.failure_count += 1
        
        # 更新平均延迟
        total = agent.success_count + agent.failure_count
        agent.avg_latency = (
            (agent.avg_latency * (total - 1) + task.actual_latency) / total
        )
    
    def _update_avg_decision_time(self, time_ms: float):
        """更新平均决策时间"""
        n = self.stats["total_tasks"]
        self.stats["avg_decision_time"] = (
            (self.stats["avg_decision_time"] * (n - 1) + time_ms) / n
        )
    
    async def _process_feedback(self, task: Task):
        """处理反馈"""
        feedback = {
            "task_id": task.task_id,
            "decision": task.decision,
            "actual_result": task.result["status"],
            "predicted_latency": task.predicted_latency,
            "actual_latency": task.actual_latency,
            "predicted_cost": task.predicted_cost,
            "actual_cost": task.actual_cost
        }
        
        # 发送到反馈协议
        await self.feedback_protocol.process(feedback)
    
    # ==================== 查询方法 ====================
    
    def get_stats(self) -> Dict:
        """获取统计"""
        total = self.stats["total_tasks"]
        completed = self.stats["completed_tasks"]
        
        return {
            "total_tasks": total,
            "completed": completed,
            "failed": self.stats["failed_tasks"],
            "rejected": self.stats["rejected_tasks"],
            "cloud_calls": self.stats["cloud_calls"],
            "success_rate": completed / total if total > 0 else 0,
            "avg_decision_time": self.stats["avg_decision_time"],
            "total_cost": self.stats["total_cost"],
            "queue_size": len(self.task_queue),
            "active_agents": len([a for a in self.agents.values() if a.status != AgentStatus.OFFLINE])
        }
    
    def _get_success_rate(self) -> float:
        """获取成功率"""
        total = self.stats["completed_tasks"] + self.stats["failed_tasks"]
        return self.stats["completed_tasks"] / total if total > 0 else 0
    
    def _get_avg_latency(self) -> float:
        """获取平均延迟"""
        return self.stats.get("avg_latency", 0)
    
    def get_agent_status(self) -> Dict:
        """获取agent状态"""
        return {
            agent_id: {
                "status": a.status.value,
                "load": a.get_load(),
                "success_rate": a.success_count / (a.success_count + a.failure_count + 0.001),
                "tasks": len(a.current_tasks)
            }
            for agent_id, a in self.agents.items()
        }
    
    def export_state(self, filepath: str):
        """导出状态"""
        state = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.get_stats(),
            "agents": self.get_agent_status(),
            "queue_size": len(self.task_queue)
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        print(f"[Scheduler] State exported to {filepath}")


# ==================== 工厂函数 ====================

def create_task(
    task_type: str,
    priority: int,
    deadline: int,
    complexity: float,
    factors: Dict[str, bool],
    payload: Any = None
) -> Task:
    """创建任务"""
    return Task(
        task_id=str(uuid.uuid4())[:8],
        task_type=TaskType(task_type),
        priority=priority,
        deadline=deadline,
        complexity=complexity,
        factors=factors,
        payload=payload
    )


def create_agent(
    agent_id: str,
    agent_type: str,
    capabilities: List[str],
    max_concurrent: int = 3
) -> Agent:
    """创建agent"""
    return Agent(
        agent_id=agent_id,
        agent_type=agent_type,
        capabilities=capabilities,
        max_concurrent=max_concurrent
    )


def create_scheduler(config: Dict = None) -> TaskScheduler:
    """创建调度器"""
    return TaskScheduler(config)


# ==================== 测试 ====================

async def test_scheduler():
    """测试调度器"""
    print("=" * 70)
    print("Task Scheduler Test")
    print("=" * 70)
    
    # 创建调度器
    scheduler = create_scheduler()
    
    # 注册agents
    scheduler.register_agent(create_agent("agent_001", "personal", ["light", "standard"]))
    scheduler.register_agent(create_agent("agent_002", "dev", ["standard", "complex"]))
    scheduler.register_agent(create_agent("agent_003", "work", ["standard", "complex", "critical"]))
    
    print(f"\nRegistered {len(scheduler.agents)} agents")
    
    # 提交任务
    tasks = [
        create_task("standard", 5, 500, 0.5, {"cached_data": True}),
        create_task("complex", 8, 1000, 0.8, {"proper_validation": True}),
        create_task("light", 3, 200, 0.2, {"cached_data": True}),
    ]
    
    for task in tasks:
        scheduler.submit_task(task)
    
    print(f"\nSubmitted {len(tasks)} tasks")
    
    # 运行一小段时间
    print("\nRunning scheduler for 2 seconds...")
    scheduler_task = asyncio.create_task(scheduler.run_scheduler())
    await asyncio.sleep(2)
    scheduler_task.cancel()
    
    # 打印统计
    print("\n" + "=" * 70)
    print("Scheduler Statistics")
    print("=" * 70)
    
    stats = scheduler.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 70)
    print("Agent Status")
    print("=" * 70)
    
    for agent_id, status in scheduler.get_agent_status().items():
        print(f"  {agent_id}: {status}")


if __name__ == "__main__":
    asyncio.run(test_scheduler())
