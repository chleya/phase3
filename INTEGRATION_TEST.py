"""
Phase III: 集成测试 - 端云协同流程

测试流程：
LOCAL_EXECUTOR / COLLABORATIVE_EXECUTOR → CLOUD_GATEWAY → FEEDBACK_AGGREGATOR
"""

import asyncio
import random
import os
import sys
from datetime import datetime

# 添加phase3到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


async def test_end_to_end():
    """端到端测试"""
    print("=" * 70)
    print("Phase III Integration Test - End-to-End Cloud Collaboration")
    print("=" * 70)
    
    # 导入组件
    from TASK_SCHEDULER import TaskScheduler, create_task, create_agent
    from LOCAL_EXECUTOR import LocalExecutor, ExecutionContext, create_local_executor
    from COLLABORATIVE_EXECUTOR import CollaborativeExecutor, CollaborationContext, create_collaborative_executor
    from CLOUD_GATEWAY import CloudGateway, create_cloud_gateway
    from FEEDBACK_AGGREGATOR import FeedbackAggregator, create_feedback_aggregator
    
    print("\n[1/6] Initializing components...")
    
    # 创建组件
    scheduler = TaskScheduler()
    local_executor = create_local_executor()
    collab_executor = create_collaborative_executor()
    cloud_gateway = create_cloud_gateway()
    feedback_aggregator = create_feedback_aggregator()
    
    print("  ✓ All components initialized")
    
    # ==================== 注册Agent ====================
    print("\n[2/6] Registering agents...")
    
    # 注册agents到调度器
    scheduler.register_agent(create_agent("agent_personal", "personal", ["light", "standard", "cached"]))
    scheduler.register_agent(create_agent("agent_dev", "dev", ["standard", "complex"]))
    scheduler.register_agent(create_agent("agent_work", "work", ["standard", "complex", "critical"]))
    scheduler.register_agent(create_agent("agent_research", "research", ["exploration", "complex"]))
    
    # 注册agents到协作执行器
    collab_executor.register_agent("agent_personal", ["light", "standard", "cached"], reliability=0.9)
    collab_executor.register_agent("agent_dev", ["standard", "complex"], reliability=0.85)
    collab_executor.register_agent("agent_work", ["standard", "complex", "critical"], reliability=0.95)
    
    print(f"  ✓ Registered {len(scheduler.agents)} agents to scheduler")
    print(f"  ✓ Registered {len(collab_executor.available_agents)} agents to collab executor")
    
    # ==================== 模拟执行流程 ====================
    print("\n[3/6] Simulating execution flow...")
    
    execution_log = []
    
    # 测试1: 本地执行
    print("\n  Test 1: Local Execution")
    
    for i in range(5):
        context = ExecutionContext(
            task_id=f"local_{i+1:02d}",
            agent_id=f"agent_{random.choice(['personal', 'dev', 'work'])}",
            task_type="standard",
            factors={"cached_data": True, "proper_validation": True},
            complexity=0.5,
            priority=random.randint(3, 8),
            predicted_reliability=0.9,
            predicted_latency=100,
            predicted_cost=0.1,
            max_retries=2,
            timeout_ms=1000
        )
        
        result = await local_executor.execute(context)
        
        # 发送反馈
        await feedback_aggregator.receive_feedback(
            task_id=result.task_id,
            execution_type="local",
            agent_id=result.agent_id,
            duration_ms=result.latency_ms,
            cost=result.actual_cost,
            decision="local",
            predicted_reliability=context.predicted_reliability,
            predicted_latency=context.predicted_latency,
            predicted_cost=context.predicted_cost,
            success=result.status.value == "success",
            task_type=context.task_type,
            factors=context.factors,
            complexity=context.complexity,
            priority=context.priority
        )
        
        execution_log.append({
            "type": "local",
            "task": result.task_id,
            "success": result.status.value == "success",
            "latency": result.latency_ms
        })
    
    print(f"    Completed: {len([l for l in execution_log if l['type'] == 'local'])} local tasks")
    
    # 测试2: 协作执行
    print("\n  Test 2: Collaborative Execution")
    
    for i in range(3):
        context = CollaborationContext(
            task_id=f"collab_{i+1:02d}",
            task_type="complex",
            factors={"proper_validation": True},
            complexity=0.8,
            priority=random.randint(5, 10),
            min_agents=2,
            max_agents=3,
            deadline_ms=2000
        )
        
        result = await collab_executor.execute(context)
        
        # 发送反馈
        await feedback_aggregator.receive_feedback(
            task_id=result.task_id,
            execution_type="collab",
            agent_id=",".join(result.agents_involved),
            duration_ms=result.total_latency_ms,
            cost=result.total_cost,
            decision="collaborative",
            predicted_reliability=0.85,
            predicted_latency=500,
            predicted_cost=0.3,
            success=result.status.value in ["completed", "partial"],
            task_type=context.task_type,
            factors=context.factors,
            complexity=context.complexity,
            priority=context.priority
        )
        
        execution_log.append({
            "type": "collab",
            "task": result.task_id,
            "success": result.status.value in ["completed", "partial"],
            "latency": result.total_latency_ms
        })
    
    print(f"    Completed: {len([l for l in execution_log if l['type'] == 'collab'])} collab tasks")
    
    # 测试3: 云端执行
    print("\n  Test 3: Cloud Execution")
    
    for i in range(3):
        # 检查是否应该使用云端
        should_use, reason, confidence = cloud_gateway.should_use_cloud({
            "complexity": 0.9,
            "priority": 8,
            "confidence": 0.4,
            "deadline_ms": 3000
        })
        
        if should_use:
            result = await cloud_gateway.execute(
                task_id=f"cloud_{i+1:02d}",
                task_type="complex_analysis",
                payload={"data": f"batch_{i}"},
                priority=8,
                context={"complexity": 0.9, "priority": 8}
            )
            
            await feedback_aggregator.receive_feedback(
                task_id=result.task_id,
                execution_type="cloud",
                agent_id="cloud_service",
                duration_ms=result.latency_ms,
                cost=result.cost,
                decision="cloud",
                predicted_reliability=0.95,
                predicted_latency=1000,
                predicted_cost=1.0,
                success=result.success,
                task_type="complex_analysis",
                factors={"high_complexity": True},
                complexity=0.9,
                priority=8
            )
            
            execution_log.append({
                "type": "cloud",
                "task": result.task_id,
                "success": result.success,
                "latency": result.latency_ms
            })
        else:
            print(f"    Skipped: cloud_{i+1:02d} ({reason})")
    
    print(f"    Executed: {len([l for l in execution_log if l['type'] == 'cloud'])} cloud tasks")
    
    # 等待反馈处理
    await asyncio.sleep(0.5)
    
    # ==================== 统计与分析 ====================
    print("\n[4/6] Statistics Analysis")
    
    total = len(execution_log)
    successful = sum(1 for l in execution_log if l["success"])
    
    print(f"\n  Execution Summary:")
    print(f"    Total Tasks: {total}")
    print(f"    Successful: {successful} ({successful/total:.1%})")
    print(f"    Failed: {total - successful} ({(total-successful)/total:.1%})")
    
    # 按类型统计
    print(f"\n  By Type:")
    for exec_type in ["local", "collab", "cloud"]:
        type_tasks = [l for l in execution_log if l["type"] == exec_type]
        if type_tasks:
            type_success = sum(1 for l in type_tasks if l["success"])
            avg_latency = sum(l["latency"] for l in type_tasks) / len(type_tasks)
            print(f"    {exec_type.capitalize()}: {type_success}/{len(type_tasks)} "
                  f"(avg latency: {avg_latency:.0f}ms)")
    
    # ==================== 组件状态 ====================
    print("\n[5/6] Component Status")
    
    # 调度器统计
    scheduler_stats = scheduler.get_stats()
    print(f"\n  Task Scheduler:")
    print(f"    Queue Size: {scheduler_stats['queue_size']}")
    print(f"    Active Agents: {scheduler_stats['active_agents']}")
    
    # 本地执行器统计
    local_stats = local_executor.get_stats()
    print(f"\n  Local Executor:")
    print(f"    Total: {local_stats['total']}")
    print(f"    Success Rate: {local_stats['success_rate']:.1%}")
    print(f"    Avg Latency: {local_stats['avg_latency_ms']:.0f}ms")
    
    # 云端网关统计
    cloud_stats = cloud_gateway.get_stats()
    print(f"\n  Cloud Gateway:")
    print(f"    Total: {cloud_stats['total_tasks']}")
    print(f"    Success Rate: {cloud_stats['success_rate']:.1%}")
    print(f"    Budget Usage: {cloud_stats['current_budget_usage']:.2f}")
    
    # 反馈聚合器统计
    feedback_stats = feedback_aggregator.get_stats()
    print(f"\n  Feedback Aggregator:")
    print(f"    Total Feedback: {feedback_stats['total_feedback']}")
    print(f"    Evolution Triggers: {feedback_stats['evolution_triggers']}")
    
    # ==================== 端云协同评估 ====================
    print("\n[6/6] End-to-End Assessment")
    
    print("\n  Cloud Collaboration Metrics:")
    
    # 1. 协作成功率
    collab_success = sum(1 for l in execution_log if l["success"])
    collab_rate = collab_success / total
    print(f"    Collaboration Success Rate: {collab_rate:.1%}")
    
    # 2. 成本效率
    total_cost = local_stats["total_cost"] + cloud_stats["total_cost"]
    cost_efficiency = collab_success / max(1, total_cost)
    print(f"    Cost Efficiency: {cost_efficiency:.1f} success per cost unit")
    
    # 3. 延迟满意度
    avg_latency = sum(l["latency"] for l in execution_log) / total
    latency_satisfaction = 1.0 if avg_latency < 200 else 0.5 if avg_latency < 500 else 0.2
    print(f"    Avg Latency: {avg_latency:.0f}ms")
    print(f"    Latency Satisfaction: {'High' if latency_satisfaction > 0.7 else 'Medium' if latency_satisfaction > 0.4 else 'Low'}")
    
    # 4. 演化能力
    evolution_score = feedback_stats["evolution_triggers"] / max(1, feedback_stats["total_feedback"]) * 100
    print(f"    Evolution Activity: {evolution_score:.1f}%")
    
    # 总体评估
    print("\n" + "=" * 70)
    print("FINAL ASSESSMENT")
    print("=" * 70)
    
    targets = {
        "success_rate": 0.90,
        "cost_efficiency": 0.5,
        "latency_threshold": 500,
        "evolution_active": True
    }
    
    checks = {
        "Success Rate ≥ 90%": collab_rate >= targets["success_rate"],
        "Cost Efficiency": cost_efficiency > targets["cost_efficiency"],
        "Avg Latency < 500ms": avg_latency < targets["latency_threshold"],
        "Evolution Active": feedback_stats["evolution_triggers"] > 0
    }
    
    all_passed = all(checks.values())
    
    print("\n  Target Checks:")
    for check, passed in checks.items():
        symbol = "[PASS]" if passed else "[FAIL]"
        print(f"    {symbol} {check}")
    
    if all_passed:
        print(f"\n{'=' * 70}")
        print(f"SUCCESS: End-to-End Cloud Collaboration Validated")
        print(f"{'=' * 70}")
    else:
        print(f"\n{'=' * 70}")
        print(f"NEEDS IMPROVEMENT: Some targets not met")
        print(f"{'=' * 70}")
    
    return {
        "success": all_passed,
        "total_tasks": total,
        "success_rate": collab_rate,
        "avg_latency": avg_latency,
        "cost": total_cost,
        "evolution_triggers": feedback_stats["evolution_triggers"]
    }


# ==================== 快速测试 ====================

async def quick_test():
    """快速测试"""
    print("\n[Quick Test Mode]")
    result = await test_end_to_end()
    return result


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        result = asyncio.run(quick_test())
    else:
        result = asyncio.run(test_end_to_end())
