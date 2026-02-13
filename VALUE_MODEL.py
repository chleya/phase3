"""
Phase III: 三目标价值模型 (Tri-Objective Value Model)

从VALUE_MODEL.md移植的Python实现
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import random


@dataclass
class PressureSystem:
    """压力调节系统"""
    
    def __init__(self):
        self.performance_pressure = 0.0
        self.latency_pressure = 0.0
        self.cost_pressure = 0.0
    
    def update(self, metrics: Dict):
        """根据当前指标更新压力"""
        # 性能压力
        if metrics.get('success_rate', 1.0) < 0.9:
            self.performance_pressure += 0.1
        else:
            self.performance_pressure = max(0, self.performance_pressure - 0.05)
        
        # 延迟压力
        if metrics.get('avg_latency', 0) > 200:
            self.latency_pressure += 0.15
        else:
            self.latency_pressure = max(0, self.latency_pressure - 0.05)
        
        # 成本压力
        if metrics.get('total_cost', 0) > metrics.get('budget', 100):
            self.cost_pressure += 0.2
        else:
            self.cost_pressure = max(0, self.cost_pressure - 0.1)
    
    def get_weights(self) -> Dict[str, float]:
        """获取当前权重"""
        return {
            "reliability": 1.0 + self.performance_pressure,
            "latency": 0.5 + self.latency_pressure,
            "cost": 0.3 + self.cost_pressure
        }


class VALUE_MODEL:
    """三目标价值模型"""
    
    def __init__(self):
        # 基础权重
        self.alpha = 1.0   # 可靠性权重
        self.beta = 0.5    # 延迟权重
        self.gamma = 0.3   # 成本权重
    
    def get_current_weights(self) -> Dict[str, float]:
        """获取当前权重"""
        return {
            "reliability": self.alpha,
            "latency": self.beta,
            "cost": self.gamma
        }
    
    def calculate_value(self, task: Dict, weights: Dict = None) -> Dict[str, float]:
        """
        计算任务价值
        
        Args:
            task: 任务信息
            weights: 可选的权重覆盖
            
        Returns:
            dict with reliability, latency, cost, total_value
        """
        if weights is None:
            weights = self.get_current_weights()
        
        factors = task.get("factors", {})
        
        # 计算可靠性
        reliability = self._calculate_reliability(factors, task)
        
        # 计算延迟
        latency = self._calculate_latency(task)
        
        # 计算成本
        cost = self._calculate_cost(task)
        
        # 总价值
        total_value = (
            weights["reliability"] * reliability +
            weights["latency"] * (1 - latency) +
            weights["cost"] * (1 - cost)
        )
        
        return {
            "reliability": reliability,
            "latency": latency,
            "cost": cost,
            "total_value": total_value
        }
    
    def _calculate_reliability(self, factors: Dict, task: Dict) -> float:
        """计算可靠性"""
        # 基础可靠性
        reliability = 0.85
        
        # 正向因素
        if factors.get("cached_data"):
            reliability *= 1.15
        if factors.get("proper_validation"):
            reliability *= 1.15
        if factors.get("validation_passed"):
            reliability *= 1.15
        if factors.get("type_check"):
            reliability *= 1.10
        if factors.get("value_check"):
            reliability *= 1.10
        
        # 负向因素
        if factors.get("retry_needed"):
            reliability *= 0.70
        if factors.get("timeout"):
            reliability *= 0.70
        if factors.get("network_issue"):
            reliability *= 0.70
        if factors.get("memory_limit"):
            reliability *= 0.80
        if factors.get("data_too_large"):
            reliability *= 0.85
        
        # 任务复杂度调整
        complexity = task.get("complexity", 0.5)
        reliability *= (1.1 - complexity * 0.2)
        
        return max(0.1, min(0.99, reliability))
    
    def _calculate_latency(self, task: Dict) -> float:
        """计算延迟 (归一化到0-1)"""
        base = 0.1  # 100ms
        
        # 复杂度加成
        complexity = task.get("complexity", 0.5)
        base += complexity * 0.3
        
        # 优先级加成
        priority = task.get("priority", 5)
        base += (priority / 10) * 0.2
        
        # 因素调整
        factors = task.get("factors", {})
        if factors.get("cached_data"):
            base *= 0.5
        if factors.get("network_issue"):
            base *= 2.0
        
        return min(1.0, base)
    
    def _calculate_cost(self, task: Dict) -> float:
        """计算成本 (归一化到0-1)"""
        base = 0.1
        
        # 复杂度加成
        complexity = task.get("complexity", 0.5)
        base += complexity * 0.3
        
        # 优先级加成
        priority = task.get("priority", 5)
        base += (priority / 10) * 0.2
        
        return min(1.0, base)
    
    def should_use_cloud(self, task: Dict) -> tuple:
        """
        判断是否应该使用云端
        
        Returns:
            (should_use: bool, reason: str, confidence: float)
        """
        factors = task.get("factors", {})
        confidence = task.get("confidence", 0.5)
        
        # 检查置信度阈值
        if confidence >= 0.5:
            return False, "local_sufficient", confidence
        
        # 检查复杂度
        complexity = task.get("complexity", 0.5)
        if complexity < 0.7:
            return False, "too_simple_for_cloud", complexity
        
        # 检查紧急程度
        deadline = task.get("deadline_ms", 5000)
        if deadline < 1000:
            return False, "deadline_too_tight", deadline / 1000
        
        # 正向条件
        if task.get("require_high_reliability"):
            return True, "high_reliability_required", 0.15
        
        if complexity > 0.9:
            return True, "high_complexity", complexity
        
        if task.get("retry_count", 0) >= 3:
            return True, "local_retry_exhausted", 0.3
        
        return False, "no_cloud_trigger", 0.0


def create_value_model() -> VALUE_MODEL:
    """创建价值模型实例"""
    return VALUE_MODEL()


def create_pressure_system() -> PressureSystem:
    """创建压力系统实例"""
    return PressureSystem()


if __name__ == "__main__":
    # 简单测试
    model = create_value_model()
    
    task = {
        "factors": {"cached_data": True, "proper_validation": True},
        "complexity": 0.5,
        "priority": 7
    }
    
    value = model.calculate_value(task)
    print("Task Value:", value)
