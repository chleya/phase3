"""
Phase III: 决策协议 (Decision Protocol)

从DECISION_PROTOCOL.md移植的Python实现
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime
import random


class DecisionType(Enum):
    """决策类型"""
    LOCAL = "local"
    COLLAB = "collab"
    CLOUD = "cloud"
    REJECT = "reject"


@dataclass
class Decision:
    """决策结果"""
    task_id: str
    decision: DecisionType
    confidence: float
    
    # 预测指标
    reliability: float
    latency: float
    cost: float
    
    # 决策依据
    reason: str = ""
    factors: List[str] = field(default_factory=list)


class DecisionProtocol:
    """决策协议"""
    
    def __init__(self, value_model=None):
        self.value_model = value_model
    
    def make_decision(self, task: Dict) -> Decision:
        """
        做出决策
        
        Args:
            task: 任务信息
            
        Returns:
            Decision: 决策结果
        """
        factors = task.get("factors", {})
        complexity = task.get("complexity", 0.5)
        priority = task.get("priority", 5)
        
        # 计算价值
        if self.value_model:
            value = self.value_model.calculate_value(task)
        else:
            value = self._default_calculate(task)
        
        # 决策选择
        if value["reliability"] > 0.9 and value["cost"] < 0.3:
            return Decision(
                task_id=task.get("task_id", "unknown"),
                decision=DecisionType.LOCAL,
                confidence=value["reliability"],
                reliability=value["reliability"],
                latency=value["latency"],
                cost=value["cost"],
                reason="high_confidence_local"
            )
        
        if value["reliability"] > 0.7:
            return Decision(
                task_id=task.get("task_id", "unknown"),
                decision=DecisionType.COLLAB,
                confidence=value["reliability"] * 1.1,
                reliability=value["reliability"] * 1.05,
                latency=value["latency"] * 1.5,
                cost=value["cost"] * 1.3,
                reason="medium_confidence_collaborate"
            )
        
        if self._can_use_cloud(task):
            return Decision(
                task_id=task.get("task_id", "unknown"),
                decision=DecisionType.CLOUD,
                confidence=value["reliability"],
                reliability=min(0.99, value["reliability"] + 0.15),
                latency=min(2000, value["latency"] * 2),
                cost=value["cost"] * 2.0,
                reason="low_confidence_cloud"
            )
        
        return Decision(
            task_id=task.get("task_id", "unknown"),
            decision=DecisionType.REJECT,
            confidence=0.0,
            reliability=0.0,
            latency=0.0,
            cost=0.0,
            reason="no_viable_option"
        )
    
    def _default_calculate(self, task: Dict) -> Dict:
        """默认计算"""
        factors = task.get("factors", {})
        complexity = task.get("complexity", 0.5)
        
        reliability = 0.8
        if factors.get("cached_data"):
            reliability += 0.1
        if factors.get("network_issue"):
            reliability -= 0.3
        
        latency = 0.1 + complexity * 0.3
        cost = 0.1 + complexity * 0.3
        
        return {
            "reliability": reliability,
            "latency": latency,
            "cost": cost
        }
    
    def _can_use_cloud(self, task: Dict) -> bool:
        """检查是否可以使用云端"""
        if task.get("priority", 5) < 5:
            return False
        return task.get("complexity", 0) > 0.8


@dataclass
class Feedback:
    """反馈"""
    task_id: str
    decision: DecisionType
    success: bool
    actual_latency: float
    actual_cost: float


class FeedbackProtocol:
    """反馈协议"""
    
    def __init__(self):
        self.feedback_history: List[Feedback] = []
    
    def process_feedback(self, feedback: Feedback):
        """处理反馈"""
        self.feedback_history.append(feedback)
    
    def get_stats(self) -> Dict:
        """获取统计"""
        total = len(self.feedback_history)
        successful = sum(1 for f in self.feedback_history if f.success)
        
        return {
            "total": total,
            "successful": successful,
            "success_rate": successful / total if total > 0 else 0
        }


def create_decision_protocol(value_model=None) -> DecisionProtocol:
    """创建决策协议"""
    return DecisionProtocol(value_model)


def create_feedback_protocol() -> FeedbackProtocol:
    """创建反馈协议"""
    return FeedbackProtocol()


if __name__ == "__main__":
    # 简单测试
    from VALUE_MODEL import create_value_model
    
    model = create_value_model()
    protocol = create_decision_protocol(model)
    
    task = {
        "task_id": "test_001",
        "factors": {"cached_data": True},
        "complexity": 0.5,
        "priority": 7
    }
    
    decision = protocol.make_decision(task)
    print("Decision:", decision.decision.value)
    print("Confidence:", decision.confidence)
