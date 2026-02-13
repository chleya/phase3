"""
Phase III: 本地执行器 (Local Executor)

核心组件：
- 单agent任务执行
- 执行状态跟踪
- 重试与超时管理
- 与Phase II组件集成
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json
import asyncio
import random

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, 'F:/skill/projects/Evo-Outcome')
sys.path.insert(0, 'F:/skill')


class ExecutionStatus(Enum):
    """执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


@dataclass
class ExecutionResult:
    """执行结果"""
    task_id: str
    status: ExecutionStatus
    agent_id: str
    
    # 性能指标
    start_time: datetime
    end_time: datetime
    latency_ms: int
    
    # 输出
    output: Any = None
    error: str = None
    
    # 重试信息
    retry_count: int = 0
    last_retry: datetime = None
    
    # 上下文
    factors: Dict[str, bool] = field(default_factory=dict)
    confidence: float = 0.0
    
    def __post_init__(self):
        if self.end_time is None:
            self.end_time = datetime.now()
        if self.last_retry is None and self.retry_count > 0:
            self.last_retry = datetime.now()


@dataclass
class ExecutionContext:
    """执行上下文"""
    task_id: str
    agent_id: str
    task_type: str
    factors: Dict[str, bool]
    complexity: float
    priority: int
    
    # 决策信息
    decision: str = "local"
    predicted_reliability: float = 0.85
    predicted_latency: int = 100
    predicted_cost: float = 0.1
    
    # 配置
    max_retries: int = 3
    timeout_ms: int = 5000
    enable_retry: bool = True


class LocalExecutor:
    """本地执行器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or self._default_config()
        
        # 状态
        self.active_executions: Dict[str, ExecutionResult] = {}
        self.execution_history: List[ExecutionResult] = []
        
        # Phase II 组件集成
        self._init_phase2_components()
        
        # 统计
        self.stats = {
            "total_executions": 0,
            "successful": 0,
            "failed": 0,
            "timeout": 0,
            "retries": 0,
            "avg_latency": 0,
            "avg_confidence": 0
        }
        
        # 回调
        self.on_success: List[Callable] = []
        self.on_failure: List[Callable] = []
        self.on_retry: List[Callable] = []
        self.on_timeout: List[Callable] = []
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "default_timeout": 5000,      # ms
            "max_retries": 3,
            "retry_delay": 100,         # ms
            "retry_backoff": 2.0,        # 指数退避
            "enable_confidence": True,    # 使用置信度
            "min_confidence_threshold": 0.3,
            "latency_sla": 200,          # SLA延迟 (ms)
            "cost_per_execution": 0.1,   # 每次执行成本
        }
    
    def _init_phase2_components(self):
        """初始化Phase II组件"""
        # 尝试导入Evo-Outcome组件
        try:
            from enhanced_outcome import EnhancedEvoOutcome
            self.outcome_module = EnhancedEvoOutcome()
            self.has_outcome = True
            print("[LocalExecutor] Evo-Outcome module loaded")
        except ImportError:
            self.outcome_module = None
            self.has_outcome = False
            print("[LocalExecutor] Evo-Outcome not available, using default")
        
        # 尝试导入Memory组件
        try:
            from evo_memory.phase1.pattern_library import PatternLibrary
            self.memory_module = PatternLibrary()
            self.has_memory = True
            print("[LocalExecutor] Memory module loaded")
        except ImportError:
            self.memory_module = None
            self.has_memory = False
            print("[LocalExecutor] Memory not available")
    
    # ==================== 执行接口 ====================
    
    async def execute(
        self,
        context: ExecutionContext,
        task_func: Callable = None
    ) -> ExecutionResult:
        """
        执行任务
        
        Args:
            context: 执行上下文
            task_func: 可选的任务函数
            
        Returns:
            ExecutionResult: 执行结果
        """
        # 创建结果对象
        result = ExecutionResult(
            task_id=context.task_id,
            status=ExecutionStatus.RUNNING,
            agent_id=context.agent_id,
            start_time=datetime.now(),
            end_time=datetime.now(),
            latency_ms=0,
            factors=context.factors,
            confidence=context.predicted_reliability
        )
        
        self.active_executions[context.task_id] = result
        self.stats["total_executions"] += 1
        
        print(f"[LocalExecutor] Starting: {context.task_id} "
              f"(type={context.task_type}, agent={context.agent_id})")
        
        # 预测执行
        if self.has_outcome and self.config["enable_confidence"]:
            should_execute, predicted_rate, msg = self.outcome_module.should_execute(context.factors)
            result.confidence = predicted_rate
            
            if not should_execute:
                print(f"[LocalExecutor] Skipped: {context.task_id} ({msg})")
                result.status = ExecutionStatus.FAILED
                result.error = f"confidence_too_low: {msg}"
                await self._handle_failure(result, context)
                return result
        
        # 执行重试循环
        retry_count = 0
        last_error = None
        
        while retry_count <= context.max_retries:
            try:
                # 检查超时
                if self._check_timeout(context, result):
                    result.status = ExecutionStatus.TIMEOUT
                    result.error = "timeout_exceeded"
                    self.stats["timeout"] += 1
                    await self._handle_timeout(result, context)
                    break
                
                # 执行任务
                if task_func:
                    # 使用提供的任务函数
                    output = await self._run_task_func(task_func, context)
                    result.output = output
                else:
                    # 使用默认执行逻辑
                    output = await self._default_execute(context)
                    result.output = output
                
                # 执行成功
                result.status = ExecutionStatus.SUCCESS
                result.end_time = datetime.now()
                result.latency_ms = (result.end_time - result.start_time).total_seconds() * 1000
                
                self.stats["successful"] += 1
                self._update_avg_latency(result.latency_ms)
                
                print(f"[LocalExecutor] Success: {context.task_id} "
                      f"(latency={result.latency_ms:.0f}ms)")
                
                await self._handle_success(result, context)
                break
                
            except asyncio.TimeoutError:
                last_error = "timeout"
                result.retry_count = retry_count + 1
                self.stats["retries"] += 1
                
                if retry_count < context.max_retries:
                    await self._handle_retry(result, context, retry_count)
                    retry_count += 1
                    await asyncio.sleep(self.config["retry_delay"] * (self.config["retry_backoff"] ** retry_count))
                else:
                    result.status = ExecutionStatus.TIMEOUT
                    result.error = "max_retries_exceeded"
                    self.stats["failed"] += 1
                    
            except Exception as e:
                last_error = str(e)
                result.error = e
                result.retry_count = retry_count + 1
                self.stats["retries"] += 1
                
                if retry_count < context.max_retries and self.config["enable_retry"]:
                    await self._handle_retry(result, context, retry_count)
                    retry_count += 1
                    await asyncio.sleep(self.config["retry_delay"] * (self.config["retry_backoff"] ** retry_count))
                else:
                    result.status = ExecutionStatus.FAILED
                    self.stats["failed"] += 1
                    await self._handle_failure(result, context)
        
        # 清理
        if context.task_id in self.active_executions:
            del self.active_executions[context.task_id]
        
        self.execution_history.append(result)
        
        return result
    
    async def _run_task_func(self, task_func: Callable, context: ExecutionContext) -> Any:
        """运行任务函数"""
        if asyncio.iscoroutinefunction(task_func):
            return await task_func(context)
        else:
            return task_func(context)
    
    async def _default_execute(self, context: ExecutionContext) -> Dict:
        """默认执行逻辑"""
        # 基于Phase II的Evo-Outcome分析执行
        # 使用模拟的执行时间
        base_time = context.predicted_latency
        
        # 根据因素调整
        if context.factors.get("cached_data"):
            base_time *= 0.5  # 缓存命中快
        if context.factors.get("network_issue"):
            base_time *= 2.0  # 网络问题慢
        
        # 添加随机性
        actual_time = base_time * (0.8 + random.random() * 0.4)
        await asyncio.sleep(actual_time / 1000)
        
        # 根据因素决定结果
        success_prob = context.predicted_reliability
        
        if random.random() < success_prob:
            return {
                "status": "success",
                "latency": actual_time,
                "confidence": success_prob
            }
        else:
            raise Exception(f"Execution failed with probability {1-success_prob:.0%}")
    
    # ==================== 超时检查 ====================
    
    def _check_timeout(self, context: ExecutionContext, result: ExecutionResult) -> bool:
        """检查是否超时"""
        elapsed = (datetime.now() - result.start_time).total_seconds() * 1000
        return elapsed > context.timeout_ms
    
    # ==================== 回调处理 ====================
    
    async def _handle_success(self, result: ExecutionResult, context: ExecutionContext):
        """处理成功"""
        # 更新Memory
        if self.has_memory:
            await self._update_memory(context, result)
        
        # 回调
        for callback in self.on_success:
            try:
                await callback(result, context)
            except Exception as e:
                print(f"[LocalExecutor] Success callback error: {e}")
    
    async def _handle_failure(self, result: ExecutionResult, context: ExecutionContext):
        """处理失败"""
        # 更新Memory失败记录
        if self.has_memory:
            await self._update_memory_failure(context, result)
        
        # 回调
        for callback in self.on_failure:
            try:
                await callback(result, context)
            except Exception as e:
                print(f"[LocalExecutor] Failure callback error: {e}")
    
    async def _handle_retry(self, result: ExecutionResult, context: ExecutionContext, retry_count: int):
        """处理重试"""
        result.last_retry = datetime.now()
        result.retry_count = retry_count
        
        print(f"[LocalExecutor] Retrying: {context.task_id} "
              f"(attempt {retry_count + 1}/{context.max_retries + 1})")
        
        # 回调
        for callback in self.on_retry:
            try:
                await callback(result, context, retry_count)
            except Exception as e:
                print(f"[LocalExecutor] Retry callback error: {e}")
    
    async def _handle_timeout(self, result: ExecutionResult, context: ExecutionContext):
        """处理超时"""
        print(f"[LocalExecutor] Timeout: {context.task_id} "
              f"(>{context.timeout_ms}ms)")
        
        # 回调
        for callback in self.on_timeout:
            try:
                await callback(result, context)
            except Exception as e:
                print(f"[LocalExecutor] Timeout callback error: {e}")
    
    # ==================== Memory集成 ====================
    
    async def _update_memory(self, context: ExecutionContext, result: ExecutionResult):
        """更新Memory"""
        try:
            if self.memory_module:
                self.memory_module.store(
                    key=f"{context.task_type}_{context.agent_id}",
                    value={
                        "success": True,
                        "latency": result.latency_ms,
                        "confidence": result.confidence,
                        "factors": context.factors
                    }
                )
        except Exception as e:
            print(f"[LocalExecutor] Memory update error: {e}")
    
    async def _update_memory_failure(self, context: ExecutionContext, result: ExecutionResult):
        """更新Memory失败"""
        try:
            if self.memory_module:
                self.memory_module.store(
                    key=f"{context.task_type}_{context.agent_id}_fail",
                    value={
                        "success": False,
                        "error": result.error,
                        "retry_count": result.retry_count,
                        "factors": context.factors
                    }
                )
        except Exception as e:
            print(f"[LocalExecutor] Memory failure update error: {e}")
    
    # ==================== 统计与查询 ====================
    
    def _update_avg_latency(self, latency: float):
        """更新平均延迟"""
        n = self.stats["total_executions"]
        self.stats["avg_latency"] = (
            (self.stats["avg_latency"] * (n - 1) + latency) / n
        )
    
    def get_stats(self) -> Dict:
        """获取统计"""
        total = self.stats["total_executions"]
        successful = self.stats["successful"]
        
        return {
            "total": total,
            "successful": successful,
            "failed": self.stats["failed"],
            "timeout": self.stats["timeout"],
            "retries": self.stats["retries"],
            "success_rate": successful / total if total > 0 else 0,
            "avg_latency_ms": self.stats["avg_latency"],
            "sla_compliance": self._get_sla_compliance()
        }
    
    def _get_sla_compliance(self) -> float:
        """获取SLA合规率"""
        compliant = sum(
            1 for r in self.execution_history
            if r.status == ExecutionStatus.SUCCESS and r.latency_ms <= self.config["latency_sla"]
        )
        total = len(self.execution_history)
        return compliant / total if total > 0 else 0
    
    def get_active_executions(self) -> List[Dict]:
        """获取活动执行"""
        return [
            {
                "task_id": task_id,
                "status": result.status.value,
                "latency_ms": (datetime.now() - result.start_time).total_seconds() * 1000
            }
            for task_id, result in self.active_executions.items()
        ]
    
    def get_history(self, limit: int = 100) -> List[Dict]:
        """获取执行历史"""
        return [
            {
                "task_id": r.task_id,
                "status": r.status.value,
                "latency_ms": r.latency_ms,
                "success": r.status == ExecutionStatus.SUCCESS,
                "retry_count": r.retry_count,
                "timestamp": r.start_time.isoformat()
            }
            for r in self.execution_history[-limit:]
        ]
    
    def export_state(self, filepath: str):
        """导出状态"""
        state = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.get_stats(),
            "history_count": len(self.execution_history)
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        print(f"[LocalExecutor] State exported to {filepath}")


# ==================== 工厂函数 ====================

def create_local_executor(config: Dict = None) -> LocalExecutor:
    """创建本地执行器"""
    return LocalExecutor(config)


# ==================== 测试 ====================

async def test_local_executor():
    """测试本地执行器"""
    print("=" * 70)
    print("Local Executor Test")
    print("=" * 70)
    
    # 创建执行器
    executor = create_local_executor()
    
    # 注册回调
    async def on_success(result, context):
        print(f"  [Callback] Success: {result.task_id}")
    
    async def on_failure(result, context):
        print(f"  [Callback] Failed: {result.task_id}")
    
    executor.on_success.append(on_success)
    executor.on_failure.append(on_failure)
    
    # 创建执行上下文
    context = ExecutionContext(
        task_id="test_001",
        agent_id="agent_001",
        task_type="standard",
        factors={"cached_data": True, "proper_validation": True},
        complexity=0.5,
        priority=5,
        predicted_reliability=0.9,
        predicted_latency=100,
        max_retries=2,
        timeout_ms=1000
    )
    
    # 执行
    print("\nTest 1: Standard task")
    result = await executor.execute(context)
    
    print(f"\nResult:")
    print(f"  Status: {result.status.value}")
    print(f"  Latency: {result.latency_ms:.0f}ms")
    print(f"  Retries: {result.retry_count}")
    
    # 测试高风险任务
    print("\nTest 2: High-risk task")
    context2 = ExecutionContext(
        task_id="test_002",
        agent_id="agent_001",
        task_type="complex",
        factors={"network_issue": True, "retry_needed": True},
        complexity=0.9,
        priority=3,
        predicted_reliability=0.4,
        predicted_latency=500,
        max_retries=3,
        timeout_ms=2000
    )
    
    result2 = await executor.execute(context2)
    
    print(f"\nResult:")
    print(f"  Status: {result2.status.value}")
    print(f"  Retries: {result2.retry_count}")
    print(f"  Error: {result2.error}")
    
    # 打印统计
    print("\n" + "=" * 70)
    print("Statistics")
    print("=" * 70)
    
    stats = executor.get_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2%}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_local_executor())
