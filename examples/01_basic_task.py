"""
示例1: 基础任务执行

功能: 演示如何创建任务、决策、执行并获取结果
"""

import asyncio
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from VALUE_MODEL import VALUE_MODEL
from DECISION_PROTOCOL import DecisionProtocol
from LOCAL_EXECUTOR import LocalExecutor


async def main():
    print("=" * 60)
    print("示例1: 基础任务执行")
    print("=" * 60)
    
    # 1. 初始化组件
    print("\n[1] 初始化组件...")
    vm = VALUE_MODEL(reliability_weight=1.2, latency_weight=0.4, cost_weight=0.3)
    dp = DecisionProtocol(vm)
    executor = LocalExecutor(agent_id="demo_agent")
    print("  OK")
    
    # 2. 定义任务
    print("\n[2] 定义任务...")
    task = {
        "task_id": "demo_001",
        "type": "text_processing",
        "data": {"text": "Hello, Phase III!", "operation": "sentiment"},
        "priority": 7,
        "timeout_ms": 5000,
        "complexity": 0.5,
        "factors": {"cached_data": True, "proper_validation": True}
    }
    print(f"  OK: {task['task_id']}")
    
    # 3. 价值计算
    print("\n[3] 计算任务价值...")
    value = vm.calculate_value(task)
    print(f"  总价值: {value['total_value']:.3f}")
    
    # 4. 决策
    print("\n[4] 做出执行决策...")
    decision = dp.make_decision(task)
    print(f"  决策: {decision['decision']} (置信度: {decision['confidence']:.1%})")
    
    # 5. 执行
    print("\n[5] 执行任务...")
    result = await executor.execute(task)
    print(f"  成功: {result['success']}, 延迟: {result['latency_ms']}ms, 成本: ${result['cost']:.3f}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
