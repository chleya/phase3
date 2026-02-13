"""
Phase III: 协作执行器 (Collaborative Executor)

核心组件：
- 多agent协作执行
- 任务分解与分配
- 投标/竞价机制
- 资源协调与同步
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json
import asyncio
import random
from collections import defaultdict

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class CollaborationStatus(Enum):
    """协作状态"""
    PLANNING = "planning"
    NEGOTIATING = "negotiating"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class SubTaskStatus(Enum):
    """子任务状态"""
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class SubTask:
    """子任务"""
    subtask_id: str
    parent_task_id: str
    task_type: str
    assigned_agent: str
    
    # 配置
    priority: int
    timeout_ms: int
    dependencies: List[str] = field(default_factory=list)
    
    # 状态
    status: SubTaskStatus = SubTaskStatus.PENDING
    result: Any = None
    error: str = None
    latency_ms: int = 0
    
    # 时间戳
    assigned_at: datetime = None
    started_at: datetime = None
    completed_at: datetime = None
    
    def __post_init__(self):
        if self.assigned_at is None:
            self.assigned_at = datetime.now()


@dataclass
class CollaborationResult:
    """协作结果"""
    task_id: str
    status: CollaborationStatus
    
    # 子任务
    subtasks: List[SubTask]
    completed_subtasks: int = 0
    failed_subtasks: int = 0
    
    # 性能指标
    start_time: datetime
    end_time: datetime = None
    total_latency_ms: int = 0
    
    # 聚合结果
    aggregated_output: Any = None
    errors: List[str] = field(default_factory=list)
    
    # 资源消耗
    total_cost: float = 0.0
    agent_costs: Dict[str, float] = field(default_factory=dict)
    
    # 协作元数据
    negotiation_rounds: int = 0
    agents_involved: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if self.end_time is None:
            self.end_time = datetime.now()
        self.total_latency_ms = (self.end_time - self.start_time).total_seconds() * 1000


@dataclass
class CollaborationContext:
    """协作上下文"""
    task_id: str
    task_type: str
    factors: Dict[str, bool]
    complexity: float
    priority: int
    
    # 协作配置
    min_agents: int = 2
    max_agents: int = 4
    enable_competition: bool = True
    
    # 策略
    decomposition_strategy: str = "horizontal"  # horizontal/vertical/hybrid
    aggregation_strategy: str = "sequential"   # sequential/parallel/voting
    
    # 约束
    deadline_ms: int = 2000
    budget: float = 1.0
    reliability_target: float = 0.95


class CollaborativeExecutor:
    """协作执行器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or self._default_config()
        
        # 状态
        self.active_collaborations: Dict[str, CollaborationResult] = {}
        self.collaboration_history: List[CollaborationResult] = []
        
        # 资源管理
        self.available_agents: Dict[str, Dict] = {}
        self.agent_loads: Dict[str, float] = defaultdict(float)
        
        # Phase II 集成
        self._init_phase2_integration()
        
        # 统计
        self.stats = {
            "total_collaborations": 0,
            "successful": 0,
            "failed": 0,
            "partial": 0,
            "avg_latency": 0,
            "avg_agents": 0,
            "avg_cost": 0
        }
        
        # 回调
        self.on_planned: List[Callable] = []
        self.on_started: List[Callable] = []
        self.on_completed: List[Callable] = []
        self.on_failed: List[Callable] = []
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "default_timeout": 10000,      # ms
            "negotiation_timeout": 2000,   # ms
            "subtask_timeout": 3000,       # ms
            "max_subtasks": 10,
            "competition_enabled": True,
            "cost_weight": 0.3,
            "latency_weight": 0.3,
            "reliability_weight": 0.4,
            "aggregation_timeout": 500,     # ms
        }
    
    def _init_phase2_integration(self):
        """初始化Phase II集成"""
        # 价值模型集成
        try:
            from VALUE_MODEL import VALUE_MODEL
            self.value_model = VALUE_MODEL()
            self.has_value_model = True
            print("[CollaborativeExecutor] Value model loaded")
        except ImportError:
            self.value_model = None
            self.has_value_model = False
            print("[CollaborativeExecutor] Value model not available")
        
        # 协商模块集成
        try:
            from VALUE_NEGOTIATION import ValueNegotiation
            self.negotiation = ValueNegotiation()
            self.has_negotiation = True
            print("[CollaborativeExecutor] Negotiation module loaded")
        except ImportError:
            self.negotiation = None
            self.has_negotiation = False
            print("[CollaborativeExecutor] Negotiation not available")
    
    # ==================== Agent管理 ====================
    
    def register_agent(self, agent_id: str, capabilities: List[str], reliability: float = 0.85):
        """注册agent"""
        self.available_agents[agent_id] = {
            "capabilities": capabilities,
            "reliability": reliability,
            "avg_latency": 100,
            "cost": 0.1
        }
        self.agent_loads[agent_id] = 0.0
        print(f"[CollaborativeExecutor] Agent registered: {agent_id}")
    
    def unregister_agent(self, agent_id: str):
        """注销agent"""
        if agent_id in self.available_agents:
            del self.available_agents[agent_id]
        print(f"[CollaborativeExecutor] Agent unregistered: {agent_id}")
    
    def update_agent_load(self, agent_id: str, load: float):
        """更新agent负载"""
        self.agent_loads[agent_id] = min(1.0, load)
    
    def get_available_agents(self, required_caps: List[str]) -> List[Dict]:
        """获取可用agent"""
        available = []
        
        for agent_id, info in self.available_agents.items():
            # 检查能力
            if not all(cap in info["capabilities"] for cap in required_caps):
                continue
            
            # 检查负载
            if self.agent_loads[agent_id] >= 0.9:
                continue
            
            # 计算分数
            score = self._calculate_agent_score(agent_id, info)
            
            available.append({
                "agent_id": agent_id,
                **info,
                "score": score,
                "load": self.agent_loads[agent_id]
            })
        
        # 按分数排序
        available.sort(key=lambda x: -x["score"])
        return available
    
    def _calculate_agent_score(self, agent_id: str, info: Dict) -> float:
        """计算agent分数"""
        reliability = info.get("reliability", 0.85)
        latency = info.get("avg_latency", 100)
        cost = info.get("cost", 0.1)
        
        # 归一化
        reliability_norm = reliability
        latency_norm = 1.0 - min(1.0, latency / 500)
        cost_norm = 1.0 - min(1.0, cost / 0.5)
        
        # 加权分数
        score = (
            reliability_norm * self.config["reliability_weight"] +
            latency_norm * self.config["latency_weight"] +
            cost_norm * self.config["cost_weight"]
        )
        
        return score
    
    # ==================== 协作执行 ====================
    
    async def execute(
        self,
        context: CollaborationContext
    ) -> CollaborationResult:
        """
        执行协作任务
        
        Args:
            context: 协作上下文
            
        Returns:
            CollaborationResult: 协作结果
        """
        print(f"[CollaborativeExecutor] Starting: {context.task_id} "
              f"(type={context.task_type}, agents={context.min_agents}-{context.max_agents})")
        
        # 创建结果对象
        result = CollaborationResult(
            task_id=context.task_id,
            status=CollaborationStatus.PLANNING,
            subtasks=[],
            start_time=datetime.now()
        )
        
        self.active_collaborations[context.task_id] = result
        self.stats["total_collaborations"] += 1
        
        try:
            # Step 1: 任务分解
            subtasks = await self._decompose_task(context, result)
            result.subtasks = subtasks
            
            # 回调：计划完成
            for callback in self.on_planned:
                await callback(result, context)
            
            if not subtasks:
                result.status = CollaborationStatus.FAILED
                result.errors.append("decomposition_failed")
                return result
            
            result.status = CollaborationStatus.NEGOTIATING
            
            # Step 2: 协商分配
            if self.config["competition_enabled"] and self.has_negotiation:
                await self._negotiate_assign(subtasks, context, result)
            else:
                await self._simple_assign(subtasks, context, result)
            
            if not any(t.status == SubTaskStatus.ASSIGNED for t in subtasks):
                result.status = CollaborationStatus.FAILED
                result.errors.append("assignment_failed")
                return result
            
            # Step 3: 并行执行
            result.status = CollaborationStatus.EXECUTING
            
            # 回调：开始执行
            for callback in self.on_started:
                await callback(result, context)
            
            await self._execute_subtasks(subtasks, context, result)
            
            # Step 4: 结果聚合
            await self._aggregate_results(subtasks, context, result)
            
            # 判断最终状态
            completed = sum(1 for t in subtasks if t.status == SubTaskStatus.COMPLETED)
            failed = sum(1 for t in subtasks if t.status == SubTaskStatus.FAILED)
            
            result.completed_subtasks = completed
            result.failed_subtasks = failed
            
            if failed == 0:
                result.status = CollaborationStatus.COMPLETED
                self.stats["successful"] += 1
                print(f"[CollaborativeExecutor] Success: {context.task_id}")
            elif completed > failed:
                result.status = CollaborationStatus.PARTIAL
                self.stats["partial"] += 1
                print(f"[CollaborativeExecutor] Partial: {context.task_id}")
            else:
                result.status = CollaborationStatus.FAILED
                self.stats["failed"] += 1
                print(f"[CollaborativeExecutor] Failed: {context.task_id}")
            
            # 回调
            if result.status == CollaborationStatus.COMPLETED:
                for callback in self.on_completed:
                    await callback(result, context)
            else:
                for callback in self.on_failed:
                    await callback(result, context)
        
        except Exception as e:
            result.status = CollaborationStatus.FAILED
            result.errors.append(str(e))
            self.stats["failed"] += 1
            print(f"[CollaborativeExecutor] Error: {context.task_id} ({e})")
        
        finally:
            # 清理
            if context.task_id in self.active_collaborations:
                del self.active_collaborations[context.task_id]
            
            result.end_time = datetime.now()
            result.total_latency_ms = (result.end_time - result.start_time).total_seconds() * 1000
            
            self.collaboration_history.append(result)
            self._update_stats(result)
        
        return result
    
    # ==================== 任务分解 ====================
    
    async def _decompose_task(
        self,
        context: CollaborationContext,
        result: CollaborationResult
    ) -> List[SubTask]:
        """分解任务为子任务"""
        subtasks = []
        
        if context.decomposition_strategy == "horizontal":
            # 水平分解：多个相同类型的子任务
            num_subtasks = min(
                context.max_agents,
                context.min_agents + int(context.complexity * 2)
            )
            
            for i in range(num_subtasks):
                subtask = SubTask(
                    subtask_id=f"{context.task_id}_sub_{i+1}",
                    parent_task_id=context.task_id,
                    task_type=context.task_type,
                    assigned_agent="",  # 待分配
                    priority=context.priority,
                    timeout_ms=context.deadline_ms // num_subtasks
                )
                subtasks.append(subtask)
        
        elif context.decomposition_strategy == "vertical":
            # 垂直分解：流水线式的子任务
            stages = ["preprocess", "process", "postprocess"]
            
            for i, stage in enumerate(stages):
                subtask = SubTask(
                    subtask_id=f"{context.task_id}_stage_{i+1}",
                    parent_task_id=context.task_id,
                    task_type=f"{context.task_type}_{stage}",
                    assigned_agent="",
                    priority=context.priority,
                    timeout_ms=context.deadline_ms // len(stages),
                    dependencies=[f"{context.task_id}_stage_{i}"] if i > 0 else []
                )
                subtasks.append(subtask)
        
        else:  # hybrid
            # 混合分解
            num_subtasks = max(context.min_agents, int(context.complexity * 3))
            
            for i in range(num_subtasks):
                stage = i % 3  # preprocess/process/postprocess
                stage_names = ["preprocess", "process", "postprocess"]
                
                subtask = SubTask(
                    subtask_id=f"{context.task_id}_h_{i+1}",
                    parent_task_id=context.task_id,
                    task_type=f"{context.task_type}_{stage_names[stage]}",
                    assigned_agent="",
                    priority=max(1, context.priority - i % 2),
                    timeout_ms=context.deadline_ms // num_subtasks
                )
                subtasks.append(subtask)
        
        print(f"[CollaborativeExecutor] Decomposed: {context.task_id} -> {len(subtasks)} subtasks")
        
        return subtasks
    
    # ==================== 任务分配 ====================
    
    async def _negotiate_assign(
        self,
        subtasks: List[SubTask],
        context: CollaborationContext,
        result: CollaborationResult
    ):
        """协商分配"""
        # 收集agents
        required_caps = list(set(t.task_type for t in subtasks))
        available = self.get_available_agents(required_caps)
        
        if len(available) < context.min_agents:
            # 降级为简单分配
            await self._simple_assign(subtasks, context, result)
            return
        
        # 创建协商请求
        if self.has_negotiation:
            negotiation_id = self.negotiation.create_negotiation_request(
                task_id=context.task_id,
                requester="collaborative_executor",
                task_type=context.task_type,
                complexity=context.complexity,
                deadline=context.deadline_ms,
                factors=context.factors,
                priority=context.priority
            )
            
            # 开始协商
            session = await self.negotiation.start_negotiation(negotiation_id)
            
            # 根据协商结果分配
            for i, subtask in enumerate(subtasks):
                if i < len(session.selected_bids):
                    agent_id = session.selected_bids[i % len(session.selected_bids)].bidder
                    subtask.assigned_agent = agent_id
                    subtask.status = SubTaskStatus.ASSIGNED
                    result.agents_involved.append(agent_id)
                    
                    # 更新负载
                    self.update_agent_load(agent_id, self.agent_loads[agent_id] + 0.2)
            
            result.negotiation_rounds = 1
            result.total_cost = session.total_cost
            
            for agent_id in set(result.agents_involved):
                result.agent_costs[agent_id] = result.total_cost / len(set(result.agents_involved))
    
    async def _simple_assign(
        self,
        subtasks: List[SubTask],
        context: CollaborationContext,
        result: CollaborationResult
    ):
        """简单分配"""
        required_caps = list(set(t.task_type for t in subtasks))
        available = self.get_available_agents(required_caps)
        
        if not available:
            print(f"[CollaborativeExecutor] No available agents for {context.task_id}")
            return
        
        # 按优先级分配
        for i, subtask in enumerate(subtasks):
            agent = available[i % len(available)]
            subtask.assigned_agent = agent["agent_id"]
            subtask.status = SubTaskStatus.ASSIGNED
            
            result.agents_involved.append(agent["agent_id"])
            
            # 更新负载
            self.update_agent_load(agent["agent_id"], self.agent_loads[agent["agent_id"]] + 0.25)
            
            # 估算成本
            result.agent_costs[agent["agent_id"]] = (
                result.agent_costs.get(agent["agent_id"], 0) + agent["cost"]
            )
        
        # 总成本
        result.total_cost = sum(result.agent_costs.values())
    
    # ==================== 子任务执行 ====================
    
    async def _execute_subtasks(
        self,
        subtasks: List[SubTask],
        context: CollaborationContext,
        result: CollaborationResult
    ):
        """执行所有子任务"""
        # 检查依赖关系
        ready_tasks = [t for t in subtasks if self._are_dependencies_ready(t, subtasks)]
        
        # 并行执行所有就绪任务
        if context.aggregation_strategy == "parallel":
            tasks = [self._execute_single(t, context) for t in ready_tasks]
            await asyncio.gather(*tasks)
        
        # 递归处理依赖
        for subtask in subtasks:
            if subtask.status == SubTaskStatus.PENDING:
                subtasks_copy = subtasks.copy()
                await self._execute_subtasks([subtask], context, result)
        
        # 对于顺序聚合，等待所有完成
        if context.aggregation_strategy == "sequential":
            for subtask in subtasks:
                if subtask.status == SubTaskStatus.ASSIGNED:
                    await self._execute_single(subtask, context)
    
    def _are_dependencies_ready(self, subtask: SubTask, all_subtasks: List[SubTask]) -> bool:
        """检查依赖是否就绪"""
        for dep_id in subtask.dependencies:
            dep = next((t for t in all_subtasks if t.subtask_id == dep_id), None)
            if dep and dep.status != SubTaskStatus.COMPLETED:
                return False
        return True
    
    async def _execute_single(
        self,
        subtask: SubTask,
        context: CollaborationContext
    ):
        """执行单个子任务"""
        subtask.status = SubTaskStatus.RUNNING
        subtask.started_at = datetime.now()
        
        print(f"[CollaborativeExecutor] Executing: {subtask.subtask_id} "
              f"(agent={subtask.assigned_agent})")
        
        # 模拟执行
        await asyncio.sleep(random.uniform(0.1, 0.5))
        
        # 模拟结果
        success_prob = 0.8 + (context.priority * 0.02)
        
        if random.random() < success_prob:
            subtask.status = SubTaskStatus.COMPLETED
            subtask.result = {"status": "success", "subtask": subtask.subtask_id}
        else:
            subtask.status = SubTaskStatus.FAILED
            subtask.error = "execution_failed"
        
        subtask.completed_at = datetime.now()
        subtask.latency_ms = (
            (subtask.completed_at - subtask.started_at).total_seconds() * 1000
        )
    
    # ==================== 结果聚合 ====================
    
    async def _aggregate_results(
        self,
        subtasks: List[SubTask],
        context: CollaborationContext,
        result: CollaborationResult
    ):
        """聚合子任务结果"""
        completed = [t for t in subtasks if t.status == SubTaskStatus.COMPLETED]
        failed = [t for t in subtasks if t.status == SubTaskStatus.FAILED]
        
        if context.aggregation_strategy == "voting":
            # 投票聚合
            votes = {}
            for subtask in completed:
                vote = subtask.result.get("output", {})
                for k, v in vote.items():
                    votes[k] = votes.get(k, []) + [v]
            
            # 选择多数
            result.aggregated_output = {
                k: max(set(v), key=v.count) if isinstance(v[0], str) else sum(v) / len(v)
                for k, v in votes.items()
            }
        
        elif context.aggregation_strategy == "sequential":
            # 顺序聚合：组合输出
            result.aggregated_output = {
                "outputs": [t.result for t in completed],
                "combined": len(completed)
            }
        
        else:  # parallel
            # 并行聚合：取最优
            if completed:
                best = max(completed, key=lambda t: t.latency_ms)
                result.aggregated_output = best.result
        
        # 收集错误
        result.errors = [t.error for t in failed if t.error]
    
    # ==================== 统计与查询 ====================
    
    def _update_stats(self, result: CollaborationResult):
        """更新统计"""
        n = self.stats["total_collaborations"]
        
        if result.status == CollaborationStatus.COMPLETED:
            self.stats["avg_latency"] = (
                (self.stats["avg_latency"] * (self.stats["successful"] - 1) +
                 result.total_latency_ms) / max(1, self.stats["successful"])
            )
        
        self.stats["avg_agents"] = (
            (self.stats["avg_agents"] * (n - 1) + len(result.agents_involved)) / n
        )
        
        self.stats["avg_cost"] = (
            (self.stats["avg_cost"] * (n - 1) + result.total_cost) / n
        )
    
    def get_stats(self) -> Dict:
        """获取统计"""
        total = self.stats["total_collaborations"]
        successful = self.stats["successful"]
        
        return {
            "total": total,
            "successful": successful,
            "failed": self.stats["failed"],
            "partial": self.stats["partial"],
            "success_rate": successful / total if total > 0 else 0,
            "avg_latency_ms": self.stats["avg_latency"],
            "avg_agents": self.stats["avg_agents"],
            "avg_cost": self.stats["avg_cost"],
            "active_collaborations": len(self.active_collaborations)
        }
    
    def get_active_collaborations(self) -> List[Dict]:
        """获取活动协作"""
        return [
            {
                "task_id": task_id,
                "status": result.status.value,
                "progress": f"{result.completed_subtasks}/{len(result.subtasks)}",
                "latency_ms": (datetime.now() - result.start_time).total_seconds() * 1000
            }
            for task_id, result in self.active_collaborations.items()
        ]
    
    def export_state(self, filepath: str):
        """导出状态"""
        state = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.get_stats(),
            "history_count": len(self.collaboration_history),
            "registered_agents": len(self.available_agents)
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        print(f"[CollaborativeExecutor] State exported to {filepath}")


# ==================== 工厂函数 ====================

def create_collaborative_executor(config: Dict = None) -> CollaborativeExecutor:
    """创建协作执行器"""
    return CollaborativeExecutor(config)


# ==================== 测试 ====================

async def test_collaborative_executor():
    """测试协作执行器"""
    print("=" * 70)
    print("Collaborative Executor Test")
    print("=" * 70)
    
    # 创建执行器
    executor = create_collaborative_executor()
    
    # 注册agents
    executor.register_agent("agent_001", ["standard", "cached"], reliability=0.9)
    executor.register_agent("agent_002", ["standard", "complex"], reliability=0.85)
    executor.register_agent("agent_003", ["complex", "full"], reliability=0.8)
    executor.register_agent("agent_004", ["cached"], reliability=0.95)
    
    print(f"\nRegistered {len(executor.available_agents)} agents")
    
    # 测试1: 水平分解
    print("\nTest 1: Horizontal decomposition")
    context1 = CollaborationContext(
        task_id="collab_001",
        task_type="standard",
        factors={"cached_data": True},
        complexity=0.6,
        priority=7,
        min_agents=2,
        max_agents=3,
        decomposition_strategy="horizontal",
        aggregation_strategy="parallel",
        deadline_ms=2000
    )
    
    result1 = await executor.execute(context1)
    
    print(f"\nResult:")
    print(f"  Status: {result1.status.value}")
    print(f"  Subtasks: {result1.completed_subtasks}/{len(result1.subtasks)}")
    print(f"  Latency: {result1.total_latency_ms:.0f}ms")
    print(f"  Cost: {result1.total_cost:.2f}")
    print(f"  Agents: {result1.agents_involved}")
    
    # 测试2: 垂直分解
    print("\nTest 2: Vertical decomposition")
    context2 = CollaborationContext(
        task_id="collab_002",
        task_type="complex",
        factors={"proper_validation": True},
        complexity=0.9,
        priority=9,
        min_agents=2,
        max_agents=4,
        decomposition_strategy="vertical",
        aggregation_strategy="sequential",
        deadline_ms=3000
    )
    
    result2 = await executor.execute(context2)
    
    print(f"\nResult:")
    print(f"  Status: {result2.status.value}")
    print(f"  Subtasks: {result2.completed_subtasks}/{len(result2.subtasks)}")
    print(f"  Latency: {result2.total_latency_ms:.0f}ms")
    
    # 打印统计
    print("\n" + "=" * 70)
    print("Statistics")
    print("=" * 70)
    
    stats = executor.get_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2f}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_collaborative_executor())
