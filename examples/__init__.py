"""
Phase III 使用示例

Usage Examples:
    python3 examples/01_basic_task.py
    python3 examples/02_collaboration.py
    python3 examples/03_cloud_fallback.py
    python3 examples/04_value_negotiation.py
"""

# ============================================================================
# 示例1: 基础任务执行
# ============================================================================

"""
文件: examples/01_basic_task.py

功能: 演示如何创建任务、决策、执行并获取结果
"""

import asyncio
from pathlib import Path

# 添加模块路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from VALUE_MODEL import VALUE_MODEL
from DECISION_PROTOCOL import DecisionProtocol
from LOCAL_EXECUTOR import LocalExecutor


async def demo_basic_task():
    """基础任务执行演示"""
    
    print("=" * 60)
    print("示例1: 基础任务执行")
    print("=" * 60)
    
    # 1. 初始化组件
    print("\n[1] 初始化组件...")
    vm = VALUE_MODEL(
        reliability_weight=1.2,
        latency_weight=0.4,
        cost_weight=0.3
    )
    dp = DecisionProtocol(vm)
    executor = LocalExecutor(agent_id="demo_agent")
    print("  ✓ 组件初始化完成")
    
    # 2. 定义任务
    print("\n[2] 定义任务...")
    task = {
        "task_id": "demo_001",
        "type": "text_processing",
        "data": {
            "text": "Hello, Phase III!",
            "operation": "sentiment_analysis"
        },
        "priority": 7,
        "timeout_ms": 5000,
        "complexity": 0.5,
        "factors": {
            "cached_data": True,  # 缓存命中
            "proper_validation": True
        }
    }
    print(f"  ✓ 任务已创建: {task['task_id']}")
    print(f"    - 类型: {task['type']}")
    print(f"    - 优先级: {task['priority']}")
    print(f"    - 复杂度: {task['complexity']}")
    
    # 3. 价值计算
    print("\n[3] 计算任务价值...")
    value = vm.calculate_value(task)
    print(f"  ✓ 总价值: {value['total_value']:.3f}")
    print(f"    - 可靠性得分: {value['components']['reliability_score']:.3f}")
    print(f"    - 延迟得分: {value['components']['latency_score']:.3f}")
    print(f"    - 成本得分: {value['components']['cost_score']:.3f}")
    
    # 4. 决策
    print("\n[4] 做出执行决策...")
    decision = dp.make_decision(task)
    print(f"  ✓ 决策结果: {decision['decision']}")
    print(f"    - 置信度: {decision['confidence']:.1%}")
    print(f"    - 预估延迟: {decision['estimated_metrics']['latency_ms']}ms")
    print(f"    - 预估成功率: {decision['estimated_metrics']['success_rate']:.1%}")
    print(f"    - 预估成本: ${decision['estimated_metrics']['cost']:.3f}")
    
    # 5. 执行
    print("\n[5] 执行任务...")
    result = await executor.execute(task)
    print(f"  ✓ 执行完成")
    print(f"    - 成功: {result['success']}")
    print(f"    - 延迟: {result['latency_ms']}ms")
    print(f"    - 成本: ${result['cost']:.3f}")
    
    if result['success']:
        print(f"    - 结果: {result['result']}")
    
    print("\n" + "=" * 60)
    print("示例1 完成")
    print("=" * 60)
    
    return result


# ============================================================================
# 示例2: 协作执行
# ============================================================================

"""
文件: examples/02_collaboration.py

功能: 演示多Agent协作执行复杂任务
"""

import asyncio
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from VALUE_MODEL import VALUE_MODEL
from DECISION_PROTOCOL import DecisionProtocol
from COLLABORATIVE_EXECUTOR import CollaborativeExecutor


async def demo_collaboration():
    """协作执行演示"""
    
    print("=" * 60)
    print("示例2: 多Agent协作执行")
    print("=" * 60)
    
    # 1. 初始化
    print("\n[1] 初始化协作环境...")
    vm = VALUE_MODEL()
    dp = DecisionProtocol(vm)
    
    # 定义协作Agent
    agents = [
        "text_processor",    # 文本处理Agent
        "data_analyzer",     # 数据分析Agent
        "result_synthesizer" # 结果综合Agent
    ]
    
    executor = CollaborativeExecutor(agents=agents)
    print(f"  ✓ 协作组已创建: {len(agents)} Agent")
    for agent in agents:
        print(f"    - {agent}")
    
    # 2. 定义复杂任务
    print("\n[2] 定义复杂任务...")
    task = {
        "task_id": "complex_001",
        "type": "multi_step_analysis",
        "data": {
            "input_data": {
                "text": "这是一段需要分析的文本，包含多种信息...",
                "dataset": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
            },
            "operations": [
                "extract_keywords",
                "sentiment_analysis",
                "statistical_summary"
            ]
        },
        "priority": 8,
        "complexity": 0.8,
        "factors": {}
    }
    print(f"  ✓ 任务已创建: {task['task_id']}")
    print(f"    - 操作步骤: {len(task['data']['operations'])}")
    
    # 3. 决策
    print("\n[3] 决策...")
    decision = dp.make_decision(task)
    print(f"  ✓ 决策结果: {decision['decision']}")
    print(f"    - 置信度: {decision['confidence']:.1%}")
    
    # 4. 协作执行
    print("\n[4] 开始协作执行...")
    result = await executor.execute(task)
    
    print(f"  ✓ 协作完成")
    print(f"    - 成功: {result['success']}")
    print(f"    - 参与Agent数: {len(result['sub_results'])}")
    print(f"    - 总延迟: {result['latency_ms']}ms")
    print(f"    - 总成本: ${result['cost']:.3f}")
    
    # 显示子结果
    print("\n[5] 子任务结果:")
    for sub in result['sub_results']:
        print(f"    - {sub['agent_id']}: {'✓' if sub['success'] else '✗'}")
    
    print("\n" + "=" * 60)
    print("示例2 完成")
    print("=" * 60)
    
    return result


# ============================================================================
# 示例3: 云端回退
# ============================================================================

"""
文件: examples/03_cloud_fallback.py

功能: 演示当本地执行失败时如何回退到云端
"""

import asyncio
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from VALUE_MODEL import VALUE_MODEL
from DECISION_PROTOCOL import DecisionProtocol
from LOCAL_EXECUTOR import LocalExecutor
from CLOUD_GATEWAY import CloudGateway


async def demo_cloud_fallback():
    """云端回退演示"""
    
    print("=" * 60)
    print("示例3: 云端回退")
    print("=" * 60)
    
    # 1. 初始化
    print("\n[1] 初始化环境...")
    vm = VALUE_MODEL()
    dp = DecisionProtocol(vm)
    local = LocalExecutor()
    cloud = CloudGateway(provider="auto")
    print("  ✓ 初始化完成")
    
    # 2. 定义困难任务
    print("\n[2] 定义困难任务...")
    task = {
        "task_id": "hard_task_001",
        "type": "complex_reasoning",
        "data": {
            "prompt": "请分析以下复杂的哲学问题并给出深入的分析...",
            "max_tokens": 2000
        },
        "priority": 9,
        "complexity": 0.95,  # 高复杂度
        "factors": {
            "network_issue": True  # 模拟网络问题
        }
    }
    print(f"  ✓ 任务已创建")
    print(f"    - 复杂度: {task['complexity']}")
    
    # 3. 决策
    print("\n[3] 决策...")
    decision = dp.make_decision(task)
    print(f"  ✓ 决策结果: {decision['decision']}")
    print(f"    - 备选方案: {decision['alternative']}")
    
    # 4. 尝试本地执行
    print("\n[4] 尝试本地执行...")
    local_result = await local.execute(task)
    
    if local_result['success']:
        print(f"  ✓ 本地执行成功")
        print(f"    - 延迟: {local_result['latency_ms']}ms")
        print(f"    - 成本: ${local_result['cost']:.3f}")
    else:
        print(f"  ✗ 本地执行失败")
        print(f"    - 原因: {local_result.get('error', 'Unknown')}")
        
        # 5. 回退到云端
        print("\n[5] 回退到云端...")
        cloud_result = await cloud.execute(task)
        
        if cloud_result['success']:
            print(f"  ✓ 云端执行成功")
            print(f"    - 提供商: {cloud_result['provider']}")
            print(f"    - 模型: {cloud_result['model']}")
            print(f"    - 延迟: {cloud_result['latency_ms']}ms")
            print(f"    - 成本: ${cloud_result['cost_usd']:.3f}")
        else:
            print(f"  ✗ 云端执行也失败")
    
    print("\n" + "=" * 60)
    print("示例3 完成")
    print("=" * 60)


# ============================================================================
# 示例4: 价值协商
# ============================================================================

"""
文件: examples/04_value_negotiation.py

功能: 演示Agent间如何进行价值协商和奖励分配
"""

import asyncio
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from VALUE_NEGOTIATION import ValueNegotiation


async def demo_value_negotiation():
    """价值协商演示"""
    
    print("=" * 60)
    print("示例4: 价值协商与奖励分配")
    print("=" * 60)
    
    # 1. 初始化
    print("\n[1] 初始化协商环境...")
    agents = ["agent_alpha", "agent_beta", "agent_gamma"]
    negotiation = ValueNegotiation(agents=agents)
    print(f"  ✓ 协商组已创建: {len(agents)} Agent")
    
    # 2. 任务
    print("\n[2] 创建协作任务...")
    task = {
        "task_id": "negotiation_001",
        "type": "team_analysis",
        "complexity": 0.7,
        "estimated_effort": 1.5  # 预估工作量
    }
    print(f"  ✓ 任务已创建: {task['task_id']}")
    
    # 3. Agent投标
    print("\n[3] Agent投标...")
    bids = {}
    for agent in agents:
        bid = negotiation.bid(task, agent)
        bids[agent] = bid
        print(f"    - {agent}: ${bid:.2f}")
    
    # 4. 执行任务（模拟）
    print("\n[4] 执行任务...")
    sub_results = [
        {"agent_id": "agent_alpha", "success": True, "contribution": 0.5},
        {"agent_id": "agent_beta", "success": True, "contribution": 0.3},
        {"agent_id": "agent_gamma", "success": True, "contribution": 0.2}
    ]
    print("  ✓ 所有Agent完成各自工作")
    
    # 5. 分配奖励
    print("\n[5] 分配奖励...")
    allocation = negotiation.allocate_reward(task, {"sub_results": sub_results})
    print(f"  ✓ 总奖励: ${allocation['total_reward']:.2f}")
    print("  分配详情:")
    for agent, share in allocation['allocations'].items():
        amount = allocation['total_reward'] * share
        print(f"    - {agent}: {share:.0%} (${amount:.2f})")
    
    # 6. 查询余额
    print("\n[6] Agent信用余额:")
    for agent in agents:
        balance = negotiation.get_credit_balance(agent)
        print(f"    - {agent}: ${balance:.2f}")
    
    print("\n" + "=" * 60)
    print("示例4 完成")
    print("=" * 60)


# ============================================================================
# 主程序
# ============================================================================

async def main():
    """运行所有示例"""
    
    print("\n")
    print("#" * 60)
    print("# Phase III 使用示例")
    print("#" * 60)
    print()
    
    examples = [
        ("基础任务执行", demo_basic_task),
        ("协作执行", demo_collaboration),
        ("云端回退", demo_cloud_fallback),
        ("价值协商", demo_value_negotiation),
    ]
    
    for i, (name, func) in enumerate(examples, 1):
        print(f"\n{'=' * 60}")
        print(f"[{i}/{len(examples)}] {name}")
        print(f"{'=' * 60}")
        
        try:
            await func()
        except Exception as e:
            print(f"\n⚠️  示例{1}执行出错: {e}")
            import traceback
            traceback.print_exc()
        
        print()
    
    print("\n")
    print("#" * 60)
    print("# 所有示例运行完成")
    print("#" * 60)
    print()


if __name__ == "__main__":
    asyncio.run(main())
