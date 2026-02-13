"""
示例2: 协作执行

功能: 演示多Agent协作执行复杂任务
"""

import asyncio
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from COLLABORATIVE_EXECUTOR import CollaborativeExecutor


async def main():
    print("=" * 60)
    print("示例2: 多Agent协作执行")
    print("=" * 60)
    
    # 1. 初始化
    print("\n[1] 初始化协作环境...")
    agents = ["text_processor", "data_analyzer", "synthesizer"]
    executor = CollaborativeExecutor(agents=agents)
    print(f"  OK: {len(agents)} agents")
    
    # 2. 定义复杂任务
    print("\n[2] 定义复杂任务...")
    task = {
        "task_id": "complex_001",
        "type": "multi_step_analysis",
        "data": {
            "text": "需要深度分析的文本...",
            "operations": ["extract", "analyze", "summarize"]
        },
        "priority": 8,
        "complexity": 0.8
    }
    print(f"  OK: {task['task_id']}")
    
    # 3. 协作执行
    print("\n[3] 开始协作执行...")
    result = await executor.execute(task)
    print(f"  成功: {result['success']}")
    print(f"  参与Agent: {len(result['sub_results'])}")
    print(f"  总延迟: {result['latency_ms']}ms")
    print(f"  总成本: ${result['cost']:.3f}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
