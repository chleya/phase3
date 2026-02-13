"""
Phase III: 反馈聚合器 (Feedback Aggregator)

核心组件：
- 汇总本地 + 云端执行结果
- 更新价值模型权重
- 触发演化机制
- 策略学习与优化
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
import statistics

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class FeedbackType(Enum):
    """反馈类型"""
    SUCCESS = "success"
    FAILURE = "failure"
    TIMEOUT = "timeout"
    PARTIAL = "partial"


@dataclass
class FeedbackItem:
    """反馈项"""
    feedback_id: str
    task_id: str
    
    # 执行信息
    execution_type: str  # local/collab/cloud
    agent_id: str
    duration_ms: int
    cost: float
    
    # 决策信息
    decision: str  # local/collab/cloud/reject
    predicted_reliability: float
    predicted_latency: int
    predicted_cost: float
    
    # 结果
    success: bool
    error: str = None
    
    # 上下文
    task_type: str
    factors: Dict[str, bool] = field(default_factory=dict)
    complexity: float = 0.5
    priority: int = 5
    
    # 时间戳
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class AggregatedMetrics:
    """聚合指标"""
    # 基础统计
    total_tasks: int = 0
    successful_tasks: int = 0
    
    # 执行类型统计
    local_count: int = 0
    collab_count: int = 0
    cloud_count: int = 0
    reject_count: int = 0
    
    # 性能统计
    avg_latency_ms: float = 0
    avg_cost: float = 0
    avg_reliability: float = 0
    
    # 预测准确性
    latency_error: float = 0
    cost_error: float = 0
    reliability_error: float = 0
    
    # 按任务类型
    by_type: Dict[str, Dict] = field(default_factory=dict)
    
    # 按执行类型
    by_execution: Dict[str, Dict] = field(default_factory=dict)


class FeedbackAggregator:
    """反馈聚合器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or self._default_config()
        
        # 状态
        self.feedback_history: List[FeedbackItem] = []
        self.pending_feedback: Dict[str, FeedbackItem] = {}
        
        # 聚合指标
        self.current_metrics = AggregatedMetrics()
        self.historical_metrics: List[AggregatedMetrics] = []
        
        # 演化控制器
        self.evolution_controller = EvolutionController()
        
        # Phase II 集成
        self._init_phase2_integration()
        
        # 统计
        self.stats = {
            "total_feedback": 0,
            "processed": 0,
            "evolution_triggers": 0,
            "weight_updates": 0
        }
        
        # 回调
        self.on_feedback_received: List[Callable] = []
        self.on_metrics_updated: List[Callable] = []
        self.on_evolution_triggered: List[Callable] = []
        self.on_weight_updated: List[Callable] = []
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            # 聚合配置
            "window_size": 100,           # 滑动窗口大小
            "min_samples": 10,            # 最少样本数
            
            # 阈值配置
            "latency_error_threshold": 0.3,    # 30%
            "cost_error_threshold": 0.3,         # 30%
            "reliability_threshold": 0.1,        # 10%
            
            # 演化配置
            "evolution_enabled": True,
            "evolution_interval": 300,     # 5分钟
            "evolution_threshold": 0.15,   # 指标下降15%触发
            
            # 权重调整配置
            "weight_adjustment_rate": 0.1,    # 10%
            "max_weight": 1.0,
            "min_weight": 0.1
        }
    
    def _init_phase2_integration(self):
        """初始化Phase II集成"""
        # Evo-Memory集成
        try:
            from evo_memory.phase1.pattern_library import PatternLibrary
            self.memory = PatternLibrary()
            self.has_memory = True
            print("[FeedbackAggregator] Memory module loaded")
        except ImportError:
            self.memory = None
            self.has_memory = False
            print("[FeedbackAggregator] Memory not available")
        
        # Evo-Outcome集成
        try:
            from enhanced_outcome import EnhancedEvoOutcome
            self.outcome = EnhancedEvoOutcome()
            self.has_outcome = True
            print("[FeedbackAggregator] Outcome module loaded")
        except ImportError:
            self.outcome = None
            self.has_outcome = False
            print("[FeedbackAggregator] Outcome not available")
        
        # Evo-DFA集成
        try:
            from evo_dfa_deep import DeepDFANetwork
            self.dfa = DeepDFANetwork([784, 512, 256, 10])
            self.has_dfa = True
            print("[FeedbackAggregator] DFA module loaded")
        except ImportError:
            self.dfa = None
            self.has_dfa = False
            print("[FeedbackAggregator] DFA not available")
        
        # 价值模型集成
        try:
            from VALUE_MODEL import VALUE_MODEL, PressureSystem
            self.value_model = VALUE_MODEL()
            self.pressure_system = PressureSystem()
            self.has_value_model = True
            print("[FeedbackAggregator] Value model loaded")
        except ImportError:
            self.value_model = None
            self.pressure_system = None
            self.has_value_model = False
            print("[FeedbackAggregator] Value model not available")
    
    # ==================== 反馈接收 ====================
    
    async def receive_feedback(
        self,
        task_id: str,
        execution_type: str,
        agent_id: str,
        duration_ms: int,
        cost: float,
        decision: str,
        predicted_reliability: float,
        predicted_latency: int,
        predicted_cost: float,
        success: bool,
        task_type: str,
        factors: Dict[str, bool],
        complexity: float,
        priority: int,
        error: str = None
    ) -> str:
        """
        接收反馈
        
        Returns:
            feedback_id: 反馈ID
        """
        feedback = FeedbackItem(
            feedback_id=str(uuid.uuid4())[:8],
            task_id=task_id,
            execution_type=execution_type,
            agent_id=agent_id,
            duration_ms=duration_ms,
            cost=cost,
            decision=decision,
            predicted_reliability=predicted_reliability,
            predicted_latency=predicted_latency,
            predicted_cost=predicted_cost,
            success=success,
            error=error,
            task_type=task_type,
            factors=factors,
            complexity=complexity,
            priority=priority
        )
        
        self.feedback_history.append(feedback)
        self.pending_feedback[feedback.feedback_id] = feedback
        self.stats["total_feedback"] += 1
        
        # 回调
        for callback in self.on_feedback_received:
            try:
                await callback(feedback)
            except Exception as e:
                print(f"[FeedbackAggregator] Callback error: {e}")
        
        # 异步处理
        asyncio.create_task(self._process_feedback(feedback))
        
        return feedback.feedback_id
    
    # ==================== 反馈处理 ====================
    
    async def _process_feedback(self, feedback: FeedbackItem):
        """处理反馈"""
        # 更新指标
        self._update_metrics(feedback)
        
        # 更新Phase II组件
        await self._update_phase2_components(feedback)
        
        # 检查演化触发
        should_evolve = self._check_evolution_trigger()
        
        if should_evolve:
            await self._trigger_evolution()
        
        # 清理
        if feedback.feedback_id in self.pending_feedback:
            del self.pending_feedback[feedback.feedback_id]
        
        self.stats["processed"] += 1
    
    def _update_metrics(self, feedback: FeedbackItem):
        """更新聚合指标"""
        self.current_metrics.total_tasks += 1
        
        if feedback.success:
            self.current_metrics.successful_tasks += 1
        
        # 更新执行类型计数
        if feedback.execution_type == "local":
            self.current_metrics.local_count += 1
        elif feedback.execution_type == "collab":
            self.current_metrics.collab_count += 1
        elif feedback.execution_type == "cloud":
            self.current_metrics.cloud_count += 1
        elif feedback.execution_type == "reject":
            self.current_metrics.reject_count += 1
        
        # 更新性能统计
        n = self.current_metrics.total_tasks
        
        # 平均延迟
        self.current_metrics.avg_latency_ms = (
            (self.current_metrics.avg_latency_ms * (n - 1) + feedback.duration_ms) / n
        )
        
        # 平均成本
        self.current_metrics.avg_cost = (
            (self.current_metrics.avg_cost * (n - 1) + feedback.cost) / n
        )
        
        # 平均可靠性
        self.current_metrics.avg_reliability = (
            (self.current_metrics.avg_reliability * (n - 1) +
             (feedback.success and feedback.predicted_reliability)) / n
        )
        
        # 计算预测误差
        self.current_metrics.latency_error = (
            (self.current_metrics.latency_error * (n - 1) +
             abs(feedback.duration_ms - feedback.predicted_latency) / max(1, feedback.predicted_latency)) / n
        )
        
        self.current_metrics.cost_error = (
            (self.current_metrics.cost_error * (n - 1) +
             abs(feedback.cost - feedback.predicted_cost) / max(0.1, feedback.predicted_cost)) / n
        )
        
        self.current_metrics.reliability_error = (
            (self.current_metrics.reliability_error * (n - 1) +
             abs(int(feedback.success) - feedback.predicted_reliability)) / n
        )
        
        # 按任务类型更新
        if feedback.task_type not in self.current_metrics.by_type:
            self.current_metrics.by_type[feedback.task_type] = {
                "count": 0, "success": 0, "avg_latency": 0, "avg_cost": 0
            }
        
        type_metrics = self.current_metrics.by_type[feedback.task_type]
        type_metrics["count"] += 1
        if feedback.success:
            type_metrics["success"] += 1
        type_metrics["avg_latency"] = (
            (type_metrics["avg_latency"] * (type_metrics["count"] - 1) + feedback.duration_ms) / type_metrics["count"]
        )
        type_metrics["avg_cost"] = (
            (type_metrics["avg_cost"] * (type_metrics["count"] - 1) + feedback.cost) / type_metrics["count"]
        )
        
        # 按执行类型更新
        if feedback.execution_type not in self.current_metrics.by_execution:
            self.current_metrics.by_execution[feedback.execution_type] = {
                "count": 0, "success": 0
            }
        
        exec_metrics = self.current_metrics.by_execution[feedback.execution_type]
        exec_metrics["count"] += 1
        if feedback.success:
            exec_metrics["success"] += 1
    
    async def _update_phase2_components(self, feedback: FeedbackItem):
        """更新Phase II组件"""
        # 更新Memory
        if self.has_memory:
            try:
                self.memory.store(
                    key=f"{feedback.task_type}_{feedback.execution_type}",
                    value={
                        "success": feedback.success,
                        "latency": feedback.duration_ms,
                        "cost": feedback.cost
                    }
                )
            except Exception as e:
                print(f"[FeedbackAggregator] Memory update error: {e}")
        
        # 更新Outcome
        if self.has_outcome:
            try:
                self.outcome.record(
                    task={"factors": feedback.factors},
                    result="success" if feedback.success else "failure"
                )
            except Exception as e:
                print(f"[FeedbackAggregator] Outcome update error: {e}")
    
    # ==================== 演化触发 ====================
    
    def _check_evolution_trigger(self) -> bool:
        """检查演化触发条件"""
        if not self.config["evolution_enabled"]:
            return False
        
        # 检查样本数量
        if self.current_metrics.total_tasks < self.config["min_samples"]:
            return False
        
        # 检查错误率
        error_rate = 1 - (self.current_metrics.successful_tasks / self.current_metrics.total_tasks)
        
        if error_rate > self.config["evolution_threshold"]:
            return True
        
        # 检查预测误差
        if (self.current_metrics.latency_error > self.config["latency_error_threshold"] or
            self.current_metrics.cost_error > self.config["cost_error_threshold"] or
            self.current_metrics.reliability_error > self.config["reliability_threshold"]):
            return True
        
        return False
    
    async def _trigger_evolution(self):
        """触发演化"""
        print(f"[FeedbackAggregator] Evolution triggered")
        
        self.stats["evolution_triggers"] += 1
        
        # 执行演化
        evolution_result = await self.evolution_controller.evolve(
            metrics=self.current_metrics,
            config=self.config
        )
        
        # 如果有权重更新
        if evolution_result.get("weights_updated"):
            self.stats["weight_updates"] += 1
            
            # 更新价值模型权重
            if self.has_value_model:
                new_weights = evolution_result.get("new_weights", {})
                if "reliability" in new_weights:
                    self.value_model.alpha = new_weights["reliability"]
                if "latency" in new_weights:
                    self.value_model.beta = new_weights["latency"]
                if "cost" in new_weights:
                    self.value_model.gamma = new_weights["cost"]
        
        # 保存历史指标
        self.historical_metrics.append(self.current_metrics)
        
        # 回调
        for callback in self.on_evolution_triggered:
            try:
                await callback(evolution_result)
            except Exception as e:
                print(f"[FeedbackAggregator] Evolution callback error: {e}")
        
        # 重置当前指标
        self.current_metrics = AggregatedMetrics()


# ==================== 演化控制器 ====================

class EvolutionController:
    """演化控制器"""
    
    async def evolve(self, metrics: AggregatedMetrics, config: Dict) -> Dict:
        """执行演化"""
        result = {
            "triggered": True,
            "timestamp": datetime.now().isoformat(),
            "metrics_summary": {
                "success_rate": metrics.successful_tasks / metrics.total_tasks if metrics.total_tasks > 0 else 0,
                "latency_error": metrics.latency_error,
                "cost_error": metrics.cost_error
            },
            "actions_taken": []
        }
        
        # 分析问题
        problems = []
        
        if metrics.latency_error > config["latency_error_threshold"]:
            problems.append("latency_prediction")
        
        if metrics.cost_error > config["cost_error_threshold"]:
            problems.append("cost_prediction")
        
        if metrics.reliability_error > config["reliability_threshold"]:
            problems.append("reliability_prediction")
        
        # 执行修复
        for problem in problems:
            action = await self._fix_problem(problem, metrics, config)
            if action:
                result["actions_taken"].append(action)
        
        # 计算新的权重
        new_weights = self._calculate_new_weights(metrics, config)
        
        if new_weights:
            result["weights_updated"] = True
            result["new_weights"] = new_weights
        
        return result
    
    async def _fix_problem(self, problem: str, metrics: AggregatedMetrics, config: Dict) -> Optional[Dict]:
        """修复问题"""
        if problem == "latency_prediction":
            # 调整延迟相关参数
            return {
                "action": "adjusted_latency_model",
                "details": {
                    "previous_error": metrics.latency_error,
                    "threshold": config["latency_error_threshold"]
                }
            }
        
        elif problem == "cost_prediction":
            return {
                "action": "adjusted_cost_model",
                "details": {
                    "previous_error": metrics.cost_error
                }
            }
        
        elif problem == "reliability_prediction":
            return {
                "action": "adjusted_reliability_model",
                "details": {
                    "previous_error": metrics.reliability_error
                }
            }
        
        return None
    
    def _calculate_new_weights(self, metrics: AggregatedMetrics, config: Dict) -> Optional[Dict]:
        """计算新权重"""
        if not metrics.by_type:
            return None
        
        # 分析哪种执行类型最有效
        exec_stats = []
        for exec_type, stats in metrics.by_execution.items():
            if stats["count"] > 0:
                success_rate = stats["success"] / stats["count"]
                exec_stats.append((exec_type, success_rate))
        
        if not exec_stats:
            return None
        
        # 排序
        exec_stats.sort(key=lambda x: -x[1])
        best_type = exec_stats[0][0]
        
        # 调整权重以偏好最佳类型
        adjustment_rate = config["weight_adjustment_rate"]
        
        return {
            "best_execution_type": best_type,
            "reliability": self._adjust_weight(1.0, adjustment_rate if best_type == "cloud" else -adjustment_rate),
            "latency": self._adjust_weight(0.5, adjustment_rate if best_type == "local" else -adjustment_rate),
            "cost": self._adjust_weight(0.3, adjustment_rate if best_type == "cheap" else -adjustment_rate)
        }
    
    def _adjust_weight(self, base: float, delta: float, min_w: float = 0.1, max_w: float = 1.0) -> float:
        """调整权重"""
        return max(min_w, min(max_w, base + delta))


# ==================== 统计与查询 ====================

def get_stats(self) -> Dict:
    """获取统计"""
    total = self.current_metrics.total_tasks
    successful = self.current_metrics.successful_tasks
    
    return {
        "total_feedback": self.stats["total_feedback"],
        "processed": self.stats["processed"],
        "pending": len(self.pending_feedback),
        
        # 聚合指标
        "total_tasks": total,
        "successful": successful,
        "success_rate": successful / total if total > 0 else 0,
        "avg_latency_ms": self.current_metrics.avg_latency_ms,
        "avg_cost": self.current_metrics.avg_cost,
        
        # 预测误差
        "latency_error": self.current_metrics.latency_error,
        "cost_error": self.current_metrics.cost_error,
        "reliability_error": self.current_metrics.reliability_error,
        
        # 执行分布
        "local_count": self.current_metrics.local_count,
        "collab_count": self.current_metrics.collab_count,
        "cloud_count": self.current_metrics.cloud_count,
        "reject_count": self.current_metrics.reject_count,
        
        # 演化统计
        "evolution_triggers": self.stats["evolution_triggers"],
        "weight_updates": self.stats["weight_updates"]
    }


# ==================== 工厂函数 ====================

def create_feedback_aggregator(config: Dict = None) -> FeedbackAggregator:
    """创建反馈聚合器"""
    return FeedbackAggregator(config)


# ==================== 测试 ====================

async def test_feedback_aggregator():
    """测试反馈聚合器"""
    print("=" * 70)
    print("Feedback Aggregator Test")
    print("=" * 70)
    
    # 创建聚合器
    aggregator = create_feedback_aggregator()
    
    # 注册回调
    async def on_metrics_updated(metrics):
        print(f"  [Callback] Metrics updated: success_rate={metrics.successful_tasks/metrics.total_tasks:.1%}")
    
    async def on_evolution_triggered(result):
        print(f"  [Callback] Evolution triggered: {result['action']}")
    
    aggregator.on_metrics_updated.append(on_metrics_updated)
    aggregator.on_evolution_triggered.append(on_evolution_triggered)
    
    # 模拟反馈
    print("\nSimulating feedback...")
    
    for i in range(20):
        feedback_id = await aggregator.receive_feedback(
            task_id=f"task_{i+1:03d}",
            execution_type=random.choice(["local", "collab", "cloud"]),
            agent_id=f"agent_{random.randint(1, 4)}",
            duration_ms=random.randint(50, 2000),
            cost=random.uniform(0.1, 2.0),
            decision=random.choice(["local", "collab", "cloud"]),
            predicted_reliability=0.8 + random.random() * 0.15,
            predicted_latency=random.randint(100, 500),
            predicted_cost=random.uniform(0.1, 1.0),
            success=random.random() > 0.2,
            task_type=random.choice(["standard", "complex", "light"]),
            factors={"cached_data": random.random() > 0.5},
            complexity=random.uniform(0.3, 0.9),
            priority=random.randint(1, 10)
        )
        
        if (i + 1) % 5 == 0:
            print(f"  Feedback {i+1}: {feedback_id}")
    
    # 等待处理
    await asyncio.sleep(0.5)
    
    # 打印统计
    print("\n" + "=" * 70)
    print("Statistics")
    print("=" * 70)
    
    stats = aggregator.get_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2%}")
        else:
            print(f"  {key}: {value}")
    
    # 打印执行分布
    print("\nExecution Distribution:")
    total = stats["total_tasks"]
    print(f"  Local: {stats['local_count']} ({stats['local_count']/total:.1%})")
    print(f"  Collab: {stats['collab_count']} ({stats['collab_count']/total:.1%})")
    print(f"  Cloud: {stats['cloud_count']} ({stats['cloud_count']/total:.1%})")


if __name__ == "__main__":
    asyncio.run(test_feedback_aggregator())
