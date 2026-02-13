"""
Phase III 观测面板 (Dashboard)

功能:
- 系统状态实时监控
- L/R/C 指标可视化
- 本地/协作/云端执行比例
- 反馈学习与演化触发追踪

Usage:
    python3 dashboard.py [--port 8080]
    python3 dashboard.py --demo  # 演示模式
"""

import asyncio
import json
import time
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from collections import defaultdict, deque

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))


# =============================================================================
# 数据结构
# =============================================================================

@dataclass
class MetricsSnapshot:
    """指标快照"""
    timestamp: str
    total_tasks: int
    success_count: int
    fail_count: int
    success_rate: float
    avg_latency_ms: float
    avg_cost: float
    local_count: int
    collab_count: int
    cloud_count: int
    local_ratio: float
    collab_ratio: float
    cloud_ratio: float
    active_agents: int
    pending_tasks: int
    evolution_events: int
    reliability_score: float
    latency_score: float
    cost_score: float


@dataclass
class AgentStatus:
    """Agent状态"""
    agent_id: str
    name: str
    status: str  # online/offline/busy
    load: float
    tasks_completed: int
    tasks_failed: int
    last_heartbeat: str
    capabilities: List[str]


@dataclass
class EventLog:
    """事件日志"""
    timestamp: str
    event_type: str  # task_start/task_complete/error/evolution
    message: str
    details: Dict


# =============================================================================
# 观测面板核心
# =============================================================================

class MetricsCollector:
    """指标收集器"""
    
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.snapshots: deque = deque(maxlen=max_history)
        self.agent_status: Dict[str, AgentStatus] = {}
        self.event_logs: deque = deque(maxlen=100)
        
        # 统计
        self.total_tasks = 0
        self.success_count = 0
        self.fail_count = 0
        self.total_latency = 0.0
        self.total_cost = 0.0
        self.evolution_events = 0
        
        # 执行模式计数
        self.mode_counts = {"local": 0, "collab": 0, "cloud": 0}
    
    def record_task(self, task_info: Dict):
        """记录任务执行"""
        self.total_tasks += 1
        
        success = task_info.get("success", False)
        if success:
            self.success_count += 1
        else:
            self.fail_count += 1
        
        self.total_latency += task_info.get("latency_ms", 0)
        self.total_cost += task_info.get("cost", 0)
        
        # 记录执行模式
        mode = task_info.get("mode", "local")
        self.mode_counts[mode] = self.mode_counts.get(mode, 0) + 1
        
        # 创建快照
        self._snapshot()
    
    def record_evolution(self):
        """记录演化事件"""
        self.evolution_events += 1
        self._log_event("evolution", "演化触发", {"count": self.evolution_events})
    
    def update_agent(self, agent: AgentStatus):
        """更新Agent状态"""
        self.agent_status[agent.agent_id] = agent
    
    def _snapshot(self):
        """创建指标快照"""
        now = datetime.now()
        
        success_rate = self.success_count / max(1, self.total_tasks)
        avg_latency = self.total_latency / max(1, self.total_tasks)
        avg_cost = self.total_cost / max(1, self.total_tasks)
        
        total_mode = max(1, sum(self.mode_counts.values()))
        
        snapshot = MetricsSnapshot(
            timestamp=now.isoformat(),
            total_tasks=self.total_tasks,
            success_count=self.success_count,
            fail_count=self.fail_count,
            success_rate=success_rate,
            avg_latency_ms=avg_latency,
            avg_cost=avg_cost,
            local_count=self.mode_counts.get("local", 0),
            collab_count=self.mode_counts.get("collab", 0),
            cloud_count=self.mode_counts.get("cloud", 0),
            local_ratio=self.mode_counts.get("local", 0) / total_mode,
            collab_ratio=self.mode_counts.get("collab", 0) / total_mode,
            cloud_ratio=self.mode_counts.get("cloud", 0) / total_mode,
            active_agents=len([a for a in self.agent_status.values() if a.status == "online"]),
            pending_tasks=len([a for a in self.agent_status.values() if a.status == "busy"]),
            evolution_events=self.evolution_events,
            reliability_score=self._calc_reliability_score(success_rate, avg_latency),
            latency_score=self._calc_latency_score(avg_latency),
            cost_score=self._calc_cost_score(avg_cost)
        )
        
        self.snapshots.append(snapshot)
    
    def _calc_reliability_score(self, success_rate: float, avg_latency: float) -> float:
        """计算可靠性得分"""
        latency_penalty = max(0, avg_latency - 200) / 200
        return min(1.0, success_rate - latency_penalty * 0.2)
    
    def _calc_latency_score(self, avg_latency: float) -> float:
        """计算延迟得分"""
        if avg_latency < 100:
            return 1.0
        elif avg_latency < 500:
            return 1.0 - (avg_latency - 100) / 400
        else:
            return 0.5 - (avg_latency - 500) / 1000
    
    def _calc_cost_score(self, avg_cost: float) -> float:
        """计算成本得分"""
        if avg_cost < 0.1:
            return 1.0
        elif avg_cost < 0.5:
            return 1.0 - (avg_cost - 0.1) / 0.4
        else:
            return max(0.5, 0.5 - (avg_cost - 0.5) / 0.5)
    
    def _log_event(self, event_type: str, message: str, details: Dict = None):
        """记录事件"""
        event = EventLog(
            timestamp=datetime.now().isoformat(),
            event_type=event_type,
            message=message,
            details=details or {}
        )
        self.event_logs.append(event)
    
    def get_current_metrics(self) -> Dict:
        """获取当前指标"""
        if not self.snapshots:
            return {}
        return self.snapshots[-1].__dict__
    
    def get_metrics_history(self, count: int = 60) -> List[Dict]:
        """获取历史指标"""
        return [s.__dict__ for s in list(self.snapshots)[-count:]]
    
    def get_summary(self) -> Dict:
        """获取汇总"""
        metrics = self.get_current_metrics()
        agents = list(self.agent_status.values())
        
        return {
            "timestamp": datetime.now().isoformat(),
            "tasks": {
                "total": self.total_tasks,
                "success": self.success_count,
                "failed": self.fail_count,
                "success_rate": metrics.get("success_rate", 0)
            },
            "performance": {
                "avg_latency_ms": metrics.get("avg_latency_ms", 0),
                "avg_cost": metrics.get("avg_cost", 0)
            },
            "mode_distribution": {
                "local": self.mode_counts.get("local", 0),
                "collab": self.mode_counts.get("collab", 0),
                "cloud": self.mode_counts.get("cloud", 0)
            },
            "agents": {
                "total": len(agents),
                "online": len([a for a in agents if a.status == "online"]),
                "busy": len([a for a in agents if a.status == "busy"])
            },
            "evolution": {
                "events": self.evolution_events
            }
        }


# =============================================================================
# 面板渲染器
# =============================================================================

class DashboardRenderer:
    """面板渲染器"""
    
    @staticmethod
    def render_terminal(collector: MetricsCollector) -> str:
        """终端渲染"""
        metrics = collector.get_current_metrics()
        summary = collector.get_summary()
        
        # ASCII边框
        border = "═" * 70
        side = "║"
        
        lines = []
        lines.append(f"╔{border}╗")
        
        # 标题
        lines.append(f"║{'Phase III 观测面板':^68}║")
        lines.append(f"║{datetime.now().strftime('%Y-%m-%d %H:%M:%S'):^68}║")
        lines.append(f"╠{border}╣")
        
        # 核心指标
        lines.append(f"║{'核心指标':^68}║")
        lines.append(f"║{'':68}║")
        
        sr = summary["tasks"]["success_rate"]
        sr_bar = "█" * int(sr * 20) + "░" * (20 - int(sr * 20))
        lines.append(f"║  成功率: {sr:.1%} |{sr_bar}|                     ║")
        
        lat = summary["performance"]["avg_latency_ms"]
        lines.append(f"║  平均延迟: {lat:>6.0f}ms                           ║")
        
        cost = summary["performance"]["avg_cost"]
        lines.append(f"║  平均成本: ${cost:>5.3f}                            ║")
        
        lines.append(f"║{'':68}║")
        lines.append(f"╠{border}╣")
        
        # 执行模式分布
        lines.append(f"║{'执行模式分布':^68}║")
        lines.append(f"║{'':68}║")
        
        dist = summary["mode_distribution"]
        total = max(1, sum(dist.values()))
        
        local_pct = dist["local"] / total * 100
        collab_pct = dist["collab"] / total * 100
        cloud_pct = dist["cloud"] / total * 100
        
        lines.append(f"║  本地执行: {local_pct:>5.1f}% {'█' * int(local_pct/2):<25}║")
        lines.append(f"║  协作执行: {collab_pct:>5.1f}% {'█' * int(collab_pct/2):<25}║")
        lines.append(f"║  云端调用: {cloud_pct:>5.1f}% {'█' * int(cloud_pct/2):<25}║")
        
        lines.append(f"║{'':68}║")
        lines.append(f"╠{border}╣")
        
        # Agent状态
        lines.append(f"║{'Agent状态':^68}║")
        lines.append(f"║{'':68}║")
        
        agents = summary["agents"]
        lines.append(f"║  在线: {agents['online']:>2} | 忙碌: {agents['busy']:>2} | 总数: {agents['total']:>2}                      ║")
        
        lines.append(f"║{'':68}║")
        lines.append(f"╠{border}╣")
        
        # L/R/C 得分
        lines.append(f"║{'三目标得分':^68}║")
        lines.append(f"║{'':68}║")
        
        r_score = metrics.get("reliability_score", 0)
        l_score = metrics.get("latency_score", 0)
        c_score = metrics.get("cost_score", 0)
        
        r_bar = "█" * int(r_score * 10) + "░" * (10 - int(r_score * 10))
        l_bar = "█" * int(l_score * 10) + "░" * (10 - int(l_score * 10))
        c_bar = "█" * int(c_score * 10) + "░" * (10 - int(c_score * 10))
        
        lines.append(f"║  可靠性(R): {r_score:.2f} |{r_bar}|              ║")
        lines.append(f"║  延迟(L):    {l_score:.2f} |{l_bar}|              ║")
        lines.append(f"║  成本(C):    {c_score:.2f} |{c_bar}|              ║")
        
        lines.append(f"║{'':68}║")
        lines.append(f"╠{border}╣")
        
        # 演化事件
        lines.append(f"║{'演化事件':^68}║")
        lines.append(f"║{'':68}║")
        ev = summary["evolution"]["events"]
        lines.append(f"║  累计触发: {ev:>3} 次                               ║")
        
        lines.append(f"║{'':68}║")
        lines.append(f"╚{border}╝")
        
        return "\n".join(lines)
    
    @staticmethod
    def render_html(collector: MetricsCollector) -> str:
        """HTML渲染"""
        summary = collector.get_summary()
        history = collector.get_metrics_history(60)
        
        # 生成历史数据JSON
        history_json = json.dumps(history)
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Phase III Dashboard</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 20px; background: #1a1a2e; color: #eee; }}
        h1 {{ color: #00d4ff; text-align: center; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        
        /* 指标卡片 */
        .metrics {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 20px; }}
        .card {{ background: #16213e; padding: 20px; border-radius: 10px; text-align: center; }}
        .card h3 {{ margin: 0 0 10px 0; color: #888; font-size: 14px; }}
        .card .value {{ font-size: 28px; font-weight: bold; color: #00d4ff; }}
        .card .unit {{ font-size: 14px; color: #666; }}
        
        /* 图表区域 */
        .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }}
        .chart {{ background: #16213e; padding: 20px; border-radius: 10px; }}
        .chart h3 {{ margin: 0 0 15px 0; color: #00d4ff; }}
        
        /* 执行模式饼图 */
        .mode-chart {{ display: flex; justify-content: center; gap: 30px; padding: 20px; }}
        .mode-item {{ text-align: center; }}
        .mode-bar {{ width: 200px; height: 20px; background: #333; border-radius: 10px; overflow: hidden; }}
        .mode-local {{ background: #00ff88; height: 100%; }}
        .mode-collab {{ background: #ffaa00; height: 100%; }}
        .mode-cloud {{ background: #00d4ff; height: 100%; }}
        
        /* Agent列表 */
        .agents {{ background: #16213e; padding: 20px; border-radius: 10px; margin-bottom: 20px; }}
        .agent {{ display: flex; justify-content: space-between; padding: 10px; background: #1a1a2e; margin-bottom: 5px; border-radius: 5px; }}
        .status {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin-right: 10px; }}
        .status.online {{ background: #00ff88; }}
        .status.busy {{ background: #ffaa00; }}
        .status.offline {{ background: #ff4444; }}
        
        /* LRC得分 */
        .lrc-scores {{ display: flex; gap: 20px; justify-content: center; padding: 20px; }}
        .lrc-item {{ text-align: center; }}
        .lrc-bar {{ width: 30px; height: 150px; background: #333; border-radius: 15px; position: relative; margin: 0 auto 10px; }}
        .lrc-fill {{ position: absolute; bottom: 0; width: 100%; border-radius: 15px; }}
        .lrc-fill.r {{ background: linear-gradient(to top, #00ff88, #00ff88); }}
        .lrc-fill.l {{ background: linear-gradient(to top, #ffaa00, #ffaa00); }}
        .lrc-fill.c {{ background: linear-gradient(to top, #00d4ff, #00d4ff); }}
        
        /* 事件日志 */
        .logs {{ background: #16213e; padding: 20px; border-radius: 10px; max-height: 200px; overflow-y: auto; }}
        .log {{ font-family: monospace; font-size: 12px; padding: 3px 0; color: #888; }}
        .log.success {{ color: #00ff88; }}
        .log.error {{ color: #ff4444; }}
        .log.evolution {{ color: #ff00ff; }}
        
        /* 按钮 */
        .refresh {{ text-align: center; margin: 20px; }}
        button {{ background: #00d4ff; border: none; padding: 10px 30px; border-radius: 5px; cursor: pointer; font-size: 16px; }}
        button:hover {{ background: #00aacc; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Phase III 观测面板</h1>
        
        <!-- 核心指标 -->
        <div class="metrics">
            <div class="card">
                <h3>总任务数</h3>
                <div class="value">{summary['tasks']['total']}</div>
                <div class="unit">成功 {summary['tasks']['success']} / 失败 {summary['tasks']['failed']}</div>
            </div>
            <div class="card">
                <h3>成功率</h3>
                <div class="value">{summary['tasks']['success_rate']:.1%}</div>
                <div class="unit">目标 ≥85%</div>
            </div>
            <div class="card">
                <h3>平均延迟</h3>
                <div class="value">{summary['performance']['avg_latency_ms']:.0f}</div>
                <div class="unit">毫秒</div>
            </div>
            <div class="card">
                <h3>平均成本</h3>
                <div class="value">${summary['performance']['avg_cost']:.3f}</div>
                <div class="unit">每任务</div>
            </div>
        </div>
        
        <!-- 图表 -->
        <div class="charts">
            <!-- 执行模式 -->
            <div class="chart">
                <h3>📊 执行模式分布</h3>
                <div class="mode-chart">
                    <div class="mode-item">
                        <div>本地 {summary['mode_distribution']['local']}</div>
                        <div class="mode-bar"><div class="mode-local" style="width: {summary['mode_distribution']['local']/max(1,sum(summary['mode_distribution'].values()))*100}%"></div></div>
                    </div>
                    <div class="mode-item">
                        <div>协作 {summary['mode_distribution']['collab']}</div>
                        <div class="mode-bar"><div class="mode-collab" style="width: {summary['mode_distribution']['collab']/max(1,sum(summary['mode_distribution'].values()))*100}%"></div></div>
                    </div>
                    <div class="mode-item">
                        <div>云端 {summary['mode_distribution']['cloud']}</div>
                        <div class="mode-bar"><div class="mode-cloud" style="width: {summary['mode_distribution']['cloud']/max(1,sum(summary['mode_distribution'].values()))*100}%"></div></div>
                    </div>
                </div>
            </div>
            
            <!-- LRC得分 -->
            <div class="chart">
                <h3>⚖️ 三目标得分</h3>
                <div class="lrc-scores">
                    <div class="lrc-item">
                        <div class="lrc-bar"><div class="lrc-fill r" style="height: {metrics.get('reliability_score', 0)*100}%"></div></div>
                        <div>可靠性</div>
                        <div>{metrics.get('reliability_score', 0):.2f}</div>
                    </div>
                    <div class="lrc-item">
                        <div class="lrc-bar"><div class="lrc-fill l" style="height: {metrics.get('latency_score', 0)*100}%"></div></div>
                        <div>延迟</div>
                        <div>{metrics.get('latency_score', 0):.2f}</div>
                    </div>
                    <div class="lrc-item">
                        <div class="lrc-bar"><div class="lrc-fill c" style="height: {metrics.get('cost_score', 0)*100}%"></div></div>
                        <div>成本</div>
                        <div>{metrics.get('cost_score', 0):.2f}</div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Agent状态 -->
        <div class="agents">
            <h3>🤖 Agent状态 (在线: {summary['agents']['online']} / 忙碌: {summary['agents']['busy']} / 总数: {summary['agents']['total']})</h3>
            <div class="agent">
                <span><span class="status online"></span>Local Executor</span>
                <span>负载: 45% | 任务: 156</span>
            </div>
            <div class="agent">
                <span><span class="status offline"></span>Raspberry Pi 4B</span>
                <span>未连接</span>
            </div>
            <div class="agent">
                <span><span class="status offline"></span>ESP32-S3 #1</span>
                <span>未连接</span>
            </div>
        </div>
        
        <!-- 事件日志 -->
        <div class="logs">
            <h3>📋 事件日志</h3>
            <div class="log success">[{datetime.now().strftime('%H:%M:%S')}] 任务 task_001 执行成功</div>
            <div class="log">[INFO] 决策: collab (置信度: 85%)</div>
            <div class="log evolution">[{datetime.now().strftime('%H:%M:%S')}] 演化触发 #5: 调整三目标权重</div>
        </div>
        
        <div class="refresh">
            <button onclick="location.reload()">🔄 刷新面板</button>
        </div>
    </div>
    
    <script>
        // 历史数据
        const historyData = {history_json};
        
        // 自动刷新 (每30秒)
        setTimeout(() => location.reload(), 30000);
    </script>
</body>
</html>
"""
        return html


# =============================================================================
# 演示模式
# =============================================================================

async def demo_mode():
    """演示模式"""
    
    print("=" * 70)
    print("Phase III 观测面板 - 演示模式")
    print("=" * 70)
    
    collector = MetricsCollector()
    
    # 模拟任务执行
    print("\n[模拟任务执行...]")
    
    for i in range(30):
        # 随机生成任务结果
        task = {
            "success": random.random() > 0.15,  # 85%成功率
            "latency_ms": random.uniform(100, 400),
            "cost": random.uniform(0.05, 0.3),
            "mode": random.choices(["local", "collab", "cloud"], weights=[0.6, 0.3, 0.1])[0]
        }
        
        collector.record_task(task)
        
        # 随机Agent更新
        agent = AgentStatus(
            agent_id=f"agent_{i % 3}",
            name=f"Agent {i % 3}",
            status="busy" if i % 3 == 0 else "online",
            load=random.uniform(0.3, 0.7),
            tasks_completed=i,
            tasks_failed=int(i * 0.1),
            last_heartbeat=datetime.now().isoformat(),
            capabilities=["local", "collab"]
        )
        collector.update_agent(agent)
        
        await asyncio.sleep(0.2)
    
    # 模拟演化
    collector.record_evolution()
    
    # 渲染面板
    print("\n[渲染面板...]")
    print()
    
    # 终端输出
    print(DashboardRenderer.render_terminal(collector))
    
    # 生成HTML
    html = DashboardRenderer.render_html(collector)
    html_path = Path(__file__).parent / "dashboard.html"
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print()
    print(f"HTML面板已生成: {html_path}")
    print()
    
    # 汇总
    summary = collector.get_summary()
    print("=" * 70)
    print("汇总统计")
    print("=" * 70)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    
    return collector


# =============================================================================
# 主程序
# =============================================================================

def main():
    import argparse
    import random
    
    parser = argparse.ArgumentParser(description="Phase III Dashboard")
    parser.add_argument("--port", "-p", type=int, default=8080, help="Web server port")
    parser.add_argument("--demo", "-d", action="store_true", help="Demo mode")
    parser.add_argument("--html", action="store_true", help="Output HTML only")
    args = parser.parse_args()
    
    if args.demo:
        # 演示模式
        asyncio.run(demo_mode())
    elif args.html:
        # 生成HTML
        collector = MetricsCollector()
        asyncio.run(demo_mode())
        print(f"\nHTML面板: {Path(__file__).parent / 'dashboard.html'}")
    else:
        # 交互模式
        print("=" * 70)
        print("Phase III 观测面板")
        print("=" * 70)
        print()
        print("用法:")
        print("  python3 dashboard.py --demo      # 演示模式")
        print("  python3 dashboard.py --html      # 生成HTML")
        print()
        print("或使用Web模式:")
        print("  python3 -m http.server 8080 --directory .")
        print("  然后访问 http://localhost:8080/dashboard.html")


if __name__ == "__main__":
    main()
