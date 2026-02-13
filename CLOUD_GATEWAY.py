"""
Phase III: 云端网关 (Cloud Gateway)

核心组件：
- 高代价/高延迟任务处理
- 云端资源管理
- 与本地执行器协同
- 成本控制与预算管理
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


class CloudStatus(Enum):
    """云端状态"""
    IDLE = "idle"
    PROCESSING = "processing"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


@dataclass
class CloudTask:
    """云端任务"""
    task_id: str
    original_task_id: str
    
    # 配置
    task_type: str
    payload: Any
    priority: int
    
    # 云端配置
    cloud_service: str = "default"
    timeout_ms: int = 10000
    retry_count: int = 1
    
    # 状态
    status: str = "pending"
    started_at: datetime = None
    completed_at: datetime = None
    result: Any = None
    error: str = None
    
    # 成本
    estimated_cost: float = 1.0
    actual_cost: float = 0.0
    
    # 性能指标
    latency_ms: int = 0
    
    def __post_init__(self):
        if self.started_at is None:
            self.started_at = datetime.now()


@dataclass
class CloudConfig:
    """云端配置"""
    # 服务配置
    cloud_services: Dict[str, Dict] = field(default_factory=dict)
    default_service: str = "default"
    
    # 成本配置
    base_cost: float = 1.0
    cost_multiplier: float = 1.0
    budget_per_hour: float = 100.0
    
    # 延迟配置
    base_latency_ms: int = 1000
    latency_variance: float = 0.2
    
    # 策略配置
    min_confidence_threshold: float = 0.5
    max_cloud_ratio: float = 0.3
    fallback_enabled: bool = True
    
    # 质量配置
    reliability_boost: float = 0.15
    max_retries: int = 2


@dataclass
class CloudResult:
    """云端执行结果"""
    task_id: str
    success: bool
    
    # 性能指标
    latency_ms: int
    cost: float
    
    # 输出
    output: Any = None
    error: str = None
    
    # 元数据
    service: str = "default"
    retries: int = 0
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class CloudGateway:
    """云端网关"""
    
    def __init__(self, config: Dict = None):
        self.config = config or self._default_config()
        
        # 状态
        self.status = CloudStatus.IDLE
        self.active_tasks: Dict[str, CloudTask] = {}
        self.task_history: List[CloudTask] = []
        
        # 服务管理
        self._init_cloud_services()
        
        # 预算管理
        self.budget = self.config["budget_per_hour"]
        self.hourly_usage: List[Dict] = []
        self.daily_usage: List[Dict] = []
        
        # 统计
        self.stats = {
            "total_tasks": 0,
            "successful": 0,
            "failed": 0,
            "avg_latency": 0,
            "avg_cost": 0,
            "total_cost": 0.0,
            "cloud_ratio": 0.0
        }
        
        # 回调
        self.on_task_received: List[Callable] = []
        self.on_task_completed: List[Callable] = []
        self.on_task_failed: List[Callable] = []
        self.on_budget_alert: List[Callable] = []
        self.on_error: List[Callable] = []
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "cloud_services": {
                "default": {
                    "endpoint": "https://cloud.example.com/api",
                    "timeout": 10000,
                    "reliability": 0.95,
                    "cost_per_request": 1.0
                },
                "fast": {
                    "endpoint": "https://fast.example.com/api",
                    "timeout": 5000,
                    "reliability": 0.98,
                    "cost_per_request": 2.0
                },
                "cheap": {
                    "endpoint": "https://cheap.example.com/api",
                    "timeout": 20000,
                    "reliability": 0.90,
                    "cost_per_request": 0.5
                }
            },
            "default_service": "default",
            "base_cost": 1.0,
            "cost_multiplier": 1.0,
            "budget_per_hour": 100.0,
            "base_latency_ms": 1000,
            "latency_variance": 0.2,
            "min_confidence_threshold": 0.5,
            "max_cloud_ratio": 0.3,
            "fallback_enabled": True,
            "reliability_boost": 0.15,
            "max_retries": 2
        }
    
    def _init_cloud_services(self):
        """初始化云端服务"""
        for service_name, service_config in self.config["cloud_services"].items():
            print(f"[CloudGateway] Service initialized: {service_name}")
    
    # ==================== 预算管理 ====================
    
    def update_budget(self):
        """更新预算"""
        now = datetime.now()
        
        # 重置小时预算
        if self.hourly_usage:
            last_hour = self.hourly_usage[-1]
            if last_hour["hour"] != now.hour:
                self.hourly_usage.append({
                    "hour": now.hour,
                    "date": now.date(),
                    "cost": 0.0,
                    "tasks": 0
                })
        else:
            self.hourly_usage.append({
                "hour": now.hour,
                "date": now.date(),
                "cost": 0.0,
                "tasks": 0
            })
        
        # 检查预算
        current_hour_usage = self.hourly_usage[-1]
        if current_hour_usage["cost"] >= self.budget:
            self._trigger_budget_alert()
    
    def _trigger_budget_alert(self):
        """触发预算警告"""
        for callback in self.on_budget_alert:
            try:
                callback(self.hourly_usage[-1])
            except Exception as e:
                print(f"[CloudGateway] Budget alert callback error: {e}")
    
    def can_afford(self, estimated_cost: float) -> bool:
        """检查是否能负担"""
        current_usage = self.hourly_usage[-1] if self.hourly_usage else {"cost": 0}
        return (current_usage.get("cost", 0) + estimated_cost) <= self.budget
    
    # ==================== 云端调用条件 ====================
    
    def should_use_cloud(self, task_context: Dict) -> tuple:
        """
        判断是否应该使用云端
        
        Returns:
            (should_use: bool, reason: str, confidence: float)
        """
        factors = task_context.get("factors", {})
        
        # 检查预算
        estimated = self._estimate_cost(task_context)
        if not self.can_afford(estimated):
            return False, "budget_exceeded", 0.0
        
        # 检查置信度阈值
        confidence = task_context.get("confidence", 0.5)
        if confidence >= self.config["min_confidence_threshold"]:
            return False, "local_sufficient", confidence
        
        # 检查任务复杂度
        complexity = task_context.get("complexity", 0.5)
        if complexity < 0.7:
            return False, "too_simple_for_cloud", complexity
        
        # 检查紧急程度
        deadline = task_context.get("deadline_ms", 5000)
        if deadline < self.config["base_latency_ms"]:
            return False, "deadline_too_tight", deadline / self.config["base_latency_ms"]
        
        # 检查云端比例
        if self._get_cloud_ratio() >= self.config["max_cloud_ratio"]:
            return False, "cloud_ratio_exceeded", self._get_cloud_ratio()
        
        # 正向条件
        if task_context.get("require_high_reliability"):
            return True, "high_reliability_required", self.config["reliability_boost"]
        
        if task_context.get("complexity", 0) > 0.9:
            return True, "high_complexity", complexity
        
        if task_context.get("retry_count", 0) >= 3:
            return True, "local_retry_exhausted", 0.3
        
        return False, "no_cloud_trigger", 0.0
    
    def _get_cloud_ratio(self) -> float:
        """获取云端使用比例"""
        total = self.stats["total_tasks"]
        if total == 0:
            return 0.0
        return 1.0 - (self.stats["successful"] / total)
    
    # ==================== 成本估算 ====================
    
    def _estimate_cost(self, task_context: Dict) -> float:
        """估算成本"""
        base = self.config["base_cost"]
        
        # 复杂度加成
        complexity = task_context.get("complexity", 0.5)
        base *= (0.5 + complexity)
        
        # 优先级加成
        priority = task_context.get("priority", 5)
        base *= (0.8 + priority * 0.04)
        
        # 服务选择
        service = task_context.get("cloud_service", "default")
        if service in self.config["cloud_services"]:
            service_config = self.config["cloud_services"][service]
            base *= service_config.get("cost_per_request", 1.0)
        
        return base * self.config["cost_multiplier"]
    
    # ==================== 延迟估算 ====================
    
    def _estimate_latency(self, service: str = "default") -> int:
        """估算延迟"""
        base = self.config["base_latency_ms"]
        
        if service in self.config["cloud_services"]:
            service_config = self.config["cloud_services"][service]
            base = service_config.get("timeout", base)
        
        # 添加随机波动
        variance = random.uniform(-self.config["latency_variance"], self.config["latency_variance"])
        latency = int(base * (1 + variance))
        
        return max(500, latency)
    
    # ==================== 任务执行 ====================
    
    async def execute(
        self,
        task_id: str,
        task_type: str,
        payload: Any,
        priority: int = 5,
        cloud_service: str = None,
        timeout_ms: int = None,
        context: Dict = None
    ) -> CloudResult:
        """
        执行云端任务
        
        Args:
            task_id: 任务ID
            task_type: 任务类型
            payload: 任务载荷
            priority: 优先级
            cloud_service: 云端服务
            timeout_ms: 超时时间
            context: 上下文
            
        Returns:
            CloudResult: 执行结果
        """
        # 选择服务
        service = cloud_service or self.config["default_service"]
        timeout = timeout_ms or self.config["cloud_services"].get(service, {}).get("timeout", 10000)
        
        # 创建任务
        cloud_task = CloudTask(
            task_id=task_id,
            original_task_id=context.get("original_id", task_id) if context else task_id,
            task_type=task_type,
            payload=payload,
            priority=priority,
            cloud_service=service,
            timeout_ms=timeout
        )
        
        # 估算成本
        estimated_cost = self._estimate_cost(context or {})
        cloud_task.estimated_cost = estimated_cost
        
        # 检查预算
        if not self.can_afford(estimated_cost):
            result = CloudResult(
                task_id=task_id,
                success=False,
                latency_ms=0,
                cost=0.0,
                error="budget_exceeded",
                service=service
            )
            self.stats["failed"] += 1
            return result
        
        # 更新状态
        self.status = CloudStatus.PROCESSING
        self.active_tasks[cloud_task.task_id] = cloud_task
        self.stats["total_tasks"] += 1
        
        # 更新预算
        self.update_budget()
        
        # 回调
        for callback in self.on_task_received:
            try:
                await callback(cloud_task)
            except Exception as e:
                print(f"[CloudGateway] Task received callback error: {e}")
        
        print(f"[CloudGateway] Executing: {task_id} (service={service}, est_cost={estimated_cost:.2f})")
        
        # 执行重试循环
        retries = 0
        last_error = None
        
        while retries <= self.config["max_retries"]:
            try:
                # 执行云端调用
                result = await self._execute_cloud_call(
                    cloud_task, service, timeout
                )
                
                # 成功
                self.status = CloudStatus.IDLE
                self.stats["successful"] += 1
                self._update_usage(result.cost)
                
                print(f"[CloudGateway] Success: {task_id} "
                      f"(latency={result.latency_ms}ms, cost={result.cost:.2f})")
                
                # 回调
                for callback in self.on_task_completed:
                    try:
                        await callback(result)
                    except Exception as e:
                        print(f"[CloudGateway] Completed callback error: {e}")
                
                # 清理
                del self.active_tasks[cloud_task.task_id]
                self.task_history.append(cloud_task)
                
                return result
                
            except Exception as e:
                last_error = str(e)
                retries += 1
                
                if retries <= self.config["max_retries"]:
                    print(f"[CloudGateway] Retry {retries}: {task_id} ({e})")
                    await asyncio.sleep(0.5 * retries)  # 退避
                else:
                    # 失败
                    self.status = CloudStatus.ERROR
                    self.stats["failed"] += 1
                    
                    result = CloudResult(
                        task_id=task_id,
                        success=False,
                        latency_ms=self._estimate_latency(service),
                        cost=estimated_cost,
                        error=last_error,
                        service=service,
                        retries=retries
                    )
                    
                    # 回调
                    for callback in self.on_task_failed:
                        try:
                            await callback(result)
                        except Exception as e:
                            print(f"[CloudGateway] Failed callback error: {e}")
                    
                    # 清理
                    if cloud_task.task_id in self.active_tasks:
                        del self.active_tasks[cloud_task.task_id]
                    
                    return result
        
        return CloudResult(
            task_id=task_id,
            success=False,
            latency_ms=self._estimate_latency(service),
            cost=estimated_cost,
            error=last_error,
            service=service
        )
    
    async def _execute_cloud_call(
        self,
        task: CloudTask,
        service: str,
        timeout_ms: int
    ) -> CloudResult:
        """执行实际的云端调用"""
        start = datetime.now()
        
        # 模拟云端执行
        # 实际实现中，这里会调用真实的云端API
        await asyncio.sleep(task.timeout_ms / 1000 * 0.3)  # 模拟延迟
        
        # 模拟结果
        success_prob = self.config["cloud_services"].get(service, {}).get("reliability", 0.95)
        
        if random.random() < success_prob:
            # 成功
            latency = (datetime.now() - start).total_seconds() * 1000
            actual_cost = task.estimated_cost * (0.9 + random.random() * 0.2)
            
            return CloudResult(
                task_id=task.task_id,
                success=True,
                latency_ms=int(latency),
                cost=actual_cost,
                output={"status": "success", "service": service},
                service=service
            )
        else:
            # 失败
            raise Exception(f"cloud_service_error: {service}")
    
    def _update_usage(self, cost: float):
        """更新使用量"""
        if self.hourly_usage:
            self.hourly_usage[-1]["cost"] += cost
            self.hourly_usage[-1]["tasks"] += 1
        
        self.stats["total_cost"] += cost
        
        # 更新平均
        n = self.stats["successful"]
        if n > 0:
            self.stats["avg_cost"] = self.stats["total_cost"] / n
    
    # ==================== 服务管理 ====================
    
    def add_service(self, name: str, config: Dict):
        """添加云端服务"""
        self.config["cloud_services"][name] = config
        print(f"[CloudGateway] Service added: {name}")
    
    def remove_service(self, name: str):
        """移除云端服务"""
        if name in self.config["cloud_services"]:
            del self.config["cloud_services"][name]
            print(f"[CloudGateway] Service removed: {name}")
    
    def get_service_status(self) -> Dict:
        """获取服务状态"""
        return {
            name: {
                "status": "available" if random.random() > 0.05 else "degraded",
                "reliability": config.get("reliability", 0.95),
                "cost": config.get("cost_per_request", 1.0)
            }
            for name, config in self.config["cloud_services"].items()
        }
    
    # ==================== 统计与查询 ====================
    
    def get_stats(self) -> Dict:
        """获取统计"""
        total = self.stats["total_tasks"]
        successful = self.stats["successful"]
        
        return {
            "total_tasks": total,
            "successful": successful,
            "failed": self.stats["failed"],
            "success_rate": successful / total if total > 0 else 0,
            "avg_latency_ms": self.stats["avg_latency"],
            "avg_cost": self.stats["avg_cost"],
            "total_cost": self.stats["total_cost"],
            "current_budget_usage": self.hourly_usage[-1]["cost"] if self.hourly_usage else 0,
            "budget_remaining": self.budget - (self.hourly_usage[-1]["cost"] if self.hourly_usage else 0),
            "active_tasks": len(self.active_tasks),
            "status": self.status.value
        }
    
    def get_active_tasks(self) -> List[Dict]:
        """获取活动任务"""
        return [
            {
                "task_id": task.task_id,
                "type": task.task_type,
                "service": task.cloud_service,
                "status": task.status,
                "duration_ms": (datetime.now() - task.started_at).total_seconds() * 1000
            }
            for task in self.active_tasks.values()
        ]
    
    def export_state(self, filepath: str):
        """导出状态"""
        state = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.get_stats(),
            "services": len(self.config["cloud_services"]),
            "history_count": len(self.task_history)
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        print(f"[CloudGateway] State exported to {filepath}")


# ==================== 工厂函数 ====================

def create_cloud_gateway(config: Dict = None) -> CloudGateway:
    """创建云端网关"""
    return CloudGateway(config)


# ==================== 测试 ====================

async def test_cloud_gateway():
    """测试云端网关"""
    print("=" * 70)
    print("Cloud Gateway Test")
    print("=" * 70)
    
    # 创建网关
    gateway = create_cloud_gateway()
    
    # 注册回调
    async def on_completed(result):
        print(f"  [Callback] Completed: {result.task_id}")
    
    async def on_failed(result):
        print(f"  [Callback] Failed: {result.task_id}")
    
    gateway.on_task_completed.append(on_completed)
    gateway.on_task_failed.append(on_failed)
    
    # 测试1: 正常调用
    print("\nTest 1: Normal cloud call")
    result1 = await gateway.execute(
        task_id="cloud_001",
        task_type="complex_analysis",
        payload={"data": "sample"},
        priority=7
    )
    
    print(f"\nResult:")
    print(f"  Success: {result1.success}")
    print(f"  Latency: {result1.latency_ms}ms")
    print(f"  Cost: {result1.cost:.2f}")
    
    # 测试2: 高优先级
    print("\nTest 2: High-priority call")
    result2 = await gateway.execute(
        task_id="cloud_002",
        task_type="critical_processing",
        payload={"urgent": True},
        priority=10,
        cloud_service="fast"
    )
    
    print(f"\nResult:")
    print(f"  Success: {result2.success}")
    print(f"  Latency: {result2.latency_ms}ms")
    print(f"  Cost: {result2.cost:.2f}")
    
    # 测试3: 成本敏感
    print("\nTest 3: Cost-sensitive call")
    result3 = await gateway.execute(
        task_id="cloud_003",
        task_type="batch_processing",
        payload={"batch": True},
        priority=3,
        cloud_service="cheap"
    )
    
    print(f"\nResult:")
    print(f"  Success: {result3.success}")
    print(f"  Cost: {result3.cost:.2f}")
    
    # 打印统计
    print("\n" + "=" * 70)
    print("Statistics")
    print("=" * 70)
    
    stats = gateway.get_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2f}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_cloud_gateway())
