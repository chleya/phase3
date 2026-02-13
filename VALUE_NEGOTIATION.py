"""
Phase III: 价值协商模块 (Value Negotiation Module)

核心组件：
- Agent间价值协商
- 协作任务分配
- 奖励分配
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json
import asyncio
from collections import defaultdict
import random

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class NegotiationState(Enum):
    """协商状态"""
    IDLE = "idle"
    NEGOTIATING = "negotiating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BidStatus(Enum):
    """投标状态"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


@dataclass
class NegotiationRequest:
    """协商请求"""
    request_id: str
    task_id: str
    requester: str
    task_type: str
    task_complexity: float
    deadline: int                    # ms
    offered_reward: float
    required_capabilities: List[str]
    
    # 任务详情
    factors: Dict[str, bool]
    priority: int
    
    # 时间戳
    created_at: datetime
    expires_at: datetime
    
    def __post_init__(self):
        if self.expires_at is None:
            self.expires_at = self.created_at + timedelta(milliseconds=self.deadline)


@dataclass
class Bid:
    """投标"""
    bid_id: str
    request_id: str
    bidder: str
    committed_latency: int
    committed_cost: float
    confidence: float
    
    # 条件
    conditions: Dict[str, Any] = field(default_factory=dict)
    
    # 状态
    status: BidStatus = BidStatus.PENDING
    
    # 时间戳
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


@dataclass
class NegotiationSession:
    """协商会话"""
    session_id: str
    request: NegotiationRequest
    state: NegotiationState
    
    # 参与者
    initiator: str
    participants: List[str] = field(default_factory=list)
    
    # 投标
    bids: List[Bid] = field(default_factory=list)
    
    # 结果
    selected_bids: List[Bid] = field(default_factory=list)
    total_cost: float = 0.0
    guaranteed_latency: int = 0
    
    # 统计
    negotiation_time: float = 0.0
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


class ValueNegotiation:
    """价值协商模块"""
    
    def __init__(self, config: Dict = None):
        self.config = config or self._default_config()
        
        # 状态
        self.pending_requests: Dict[str, NegotiationRequest] = {}
        self.active_sessions: Dict[str, NegotiationSession] = {}
        self.bid_history: List[Dict] = []
        
        # Agent能力注册
        self.agent_capabilities: Dict[str, List[str]] = {}
        self.agent_availability: Dict[str, float] = {}  # 负载率
        self.agent_success_rates: Dict[str, float] = {}
        
        # 统计
        self.stats = {
            "total_requests": 0,
            "successful_negotiations": 0,
            "failed_negotiations": 0,
            "avg_negotiation_time": 0,
            "avg_participants": 0,
            "total_rewards_distributed": 0.0
        }
        
        # 回调
        self.on_negotiation_complete: List[callable] = []
        self.on_bid_received: List[callable] = []
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "negotiation_timeout": 5000,      # ms
            "min_participants": 2,            # 最少参与者
            "max_participants": 5,            # 最多参与者
            "reward_decay": 0.8,              # 奖励衰减
            "confidence_threshold": 0.6,      # 置信度阈值
            "cost_weight": 0.3,              # 成本权重
            "latency_weight": 0.3,           # 延迟权重
            "reliability_weight": 0.4,       # 可靠性权重
        }
    
    # ==================== Agent管理 ====================
    
    def register_agent(self, agent_id: str, capabilities: List[str]):
        """注册agent能力"""
        self.agent_capabilities[agent_id] = capabilities
        self.agent_availability[agent_id] = 1.0  # 100%可用
        self.agent_success_rates[agent_id] = 0.8  # 默认80%成功率
        print(f"[Negotiation] Agent registered: {agent_id}")
    
    def unregister_agent(self, agent_id: str):
        """注销agent"""
        if agent_id in self.agent_capabilities:
            del self.agent_capabilities[agent_id]
        if agent_id in self.agent_availability:
            del self.agent_availability[agent_id]
        print(f"[Negotiation] Agent unregistered: {agent_id}")
    
    def update_agent_status(self, agent_id: str, load: float, success_rate: float):
        """更新agent状态"""
        self.agent_availability[agent_id] = 1.0 - min(1.0, load)
        self.agent_success_rates[agent_id] = success_rate
    
    def get_suitable_agents(self, capabilities: List[str]) -> List[str]:
        """获取符合条件的agent"""
        suitable = []
        
        for agent_id, agent_caps in self.agent_capabilities.items():
            # 检查能力匹配
            if all(cap in agent_caps for cap in capabilities):
                # 检查可用性
                if self.agent_availability.get(agent_id, 0) > 0.3:
                    suitable.append(agent_id)
        
        return suitable
    
    # ==================== 协商发起 ====================
    
    def create_negotiation_request(
        self,
        task_id: str,
        requester: str,
        task_type: str,
        complexity: float,
        deadline: int,
        factors: Dict[str, bool],
        priority: int
    ) -> str:
        """创建协商请求"""
        # 计算奖励
        reward = self._calculate_reward(complexity, priority, deadline)
        
        # 确定所需能力
        required = self._determine_required_capabilities(task_type, factors)
        
        request = NegotiationRequest(
            request_id=str(uuid.uuid4())[:8],
            task_id=task_id,
            requester=requester,
            task_type=task_type,
            task_complexity=complexity,
            deadline=deadline,
            offered_reward=reward,
            required_capabilities=required,
            factors=factors,
            priority=priority,
            created_at=datetime.now()
        )
        
        self.pending_requests[request.request_id] = request
        self.stats["total_requests"] += 1
        
        print(f"[Negotiation] Request created: {request.request_id} "
              f"(reward={reward}, deadline={deadline}ms)")
        
        return request.request_id
    
    def _calculate_reward(self, complexity: float, priority: int, deadline: int) -> float:
        """计算奖励"""
        base = 1.0
        
        # 复杂度加成
        base += complexity * 0.5
        
        # 优先级加成
        base += priority * 0.1
        
        # 紧急程度加成 (deadline越短，奖励越高)
        if deadline < 500:
            base += 0.3
        elif deadline < 1000:
            base += 0.1
        
        return base
    
    def _determine_required_capabilities(self, task_type: str, factors: Dict) -> List[str]:
        """确定所需能力"""
        capabilities = [task_type]
        
        # 根据因素添加额外能力
        if factors.get("network_issue"):
            capabilities.append("network_resilient")
        if factors.get("memory_intensive"):
            capabilities.append("memory_large")
        if factors.get("compute_heavy"):
            capabilities.append("compute_capable")
        
        return capabilities
    
    # ==================== Agent投标 ====================
    
    async def request_bids(self, request_id: str) -> List[Bid]:
        """请求投标"""
        if request_id not in self.pending_requests:
            return []
        
        request = self.pending_requests[request_id]
        
        # 获取符合条件的agent
        suitable_agents = self.get_suitable_agents(request.required_capabilities)
        
        # 发送投标请求
        bids = []
        for agent_id in suitable_agents:
            bid = await self._request_bid_from_agent(agent_id, request)
            if bid:
                bids.append(bid)
        
        return bids
    
    async def _request_bid_from_agent(self, agent_id: str, request: NegotiationRequest) -> Optional[Bid]:
        """向单个agent请求投标"""
        # 模拟agent考虑
        await asyncio.sleep(random.uniform(0.01, 0.05))  # 10-50ms考虑时间
        
        # Agent决定是否投标
        success_rate = self.agent_success_rates.get(agent_id, 0.8)
        availability = self.agent_availability.get(agent_id, 1.0)
        
        # 基于成功率和可用性决定是否投标
        if success_rate * availability < 0.3:
            return None
        
        # 计算投标
        confidence = success_rate * availability
        
        # 延迟承诺
        base_latency = request.deadline * 0.8
        latency = int(base_latency / (1 + success_rate * 0.5))
        
        # 成本
        cost = request.offered_reward * 0.6
        
        bid = Bid(
            bid_id=str(uuid.uuid4())[:8],
            request_id=request.request_id,
            bidder=agent_id,
            committed_latency=latency,
            committed_cost=cost,
            confidence=confidence
        )
        
        print(f"[Negotiation] Bid received: {bid.bid_id} from {agent_id} "
              f"(latency={latency}ms, cost={cost:.2f}, conf={confidence:.2f})")
        
        self.bid_history.append({
            "bid_id": bid.bid_id,
            "agent": agent_id,
            "confidence": confidence,
            "accepted": False
        })
        
        return bid
    
    def submit_bid(self, bid: Bid):
        """提交投标"""
        if bid.request_id not in self.active_sessions:
            return False
        
        session = self.active_sessions[bid.request_id]
        session.bids.append(bid)
        
        # 回调
        for callback in self.on_bid_received:
            try:
                callback(bid)
            except Exception as e:
                print(f"[Negotiation] Callback error: {e}")
        
        return True
    
    # ==================== 协商执行 ====================
    
    async def start_negotiation(self, request_id: str) -> NegotiationSession:
        """开始协商"""
        if request_id not in self.pending_requests:
            raise ValueError(f"Request not found: {request_id}")
        
        request = self.pending_requests[request_id]
        
        # 创建会话
        session = NegotiationSession(
            session_id=str(uuid.uuid4())[:8],
            request=request,
            state=NegotiationState.NEGOTIATING,
            initiator=request.requester
        )
        
        self.active_sessions[request_id] = session
        
        # 获取投标
        bids = await self.request_bids(request_id)
        session.bids = bids
        
        # 选择最佳投标
        selected = self._select_best_bids(bids, request)
        session.selected_bids = selected
        
        # 计算协商结果
        if len(selected) > 0:
            session.total_cost = sum(b.committed_cost for b in selected)
            session.guaranteed_latency = max(b.committed_latency for b in selected)
            session.state = NegotiationState.COMPLETED
            self.stats["successful_negotiations"] += 1
        else:
            session.state = NegotiationState.FAILED
            self.stats["failed_negotiations"] += 1
        
        # 计算协商时间
        session.negotiation_time = (
            (datetime.now() - session.created_at).total_seconds() * 1000
        )
        
        # 更新统计
        self._update_stats(session)
        
        print(f"[Negotiation] Session {session.session_id} completed: "
              f"{session.state.value}, participants={len(selected)}, "
              f"time={session.negotiation_time:.0f}ms")
        
        # 回调
        for callback in self.on_negotiation_complete:
            try:
                callback(session)
            except Exception as e:
                print(f"[Negotiation] Callback error: {e}")
        
        # 清理
        del self.pending_requests[request_id]
        
        return session
    
    def _select_best_bids(self, bids: List[Bid], request: NegotiationRequest) -> List[Bid]:
        """选择最佳投标"""
        if not bids:
            return []
        
        # 按置信度过滤
        qualified = [
            b for b in bids
            if b.confidence >= self.config["confidence_threshold"]
        ]
        
        if not qualified:
            # 放宽条件
            qualified = bids
        
        # 按成本+延迟排序
        scored = []
        for bid in qualified:
            score = self._calculate_bid_score(bid, request)
            scored.append((bid, score))
        
        scored.sort(key=lambda x: -x[1])
        
        # 选择前N个
        max_participants = min(
            self.config["max_participants"],
            len(scored),
            request.priority + 1  # 优先级决定参与人数
        )
        
        selected = [bid for bid, _ in scored[:max_participants]]
        
        return selected
    
    def _calculate_bid_score(self, bid: Bid, request: NegotiationRequest) -> float:
        """计算投标分数"""
        # 成本分数 (越低越好)
        cost_score = 1.0 - (bid.committed_cost / request.offered_reward)
        
        # 延迟分数 (越低越好)
        latency_score = 1.0 - (bid.committed_latency / request.deadline)
        
        # 置信度分数
        confidence_score = bid.confidence
        
        # 综合分数
        score = (
            cost_score * self.config["cost_weight"] +
            latency_score * self.config["latency_weight"] +
            confidence_score * self.config["reliability_weight"]
        )
        
        return score
    
    # ==================== 奖励分配 ====================
    
    def distribute_rewards(self, session: NegotiationSession, task_success: bool) -> Dict[str, float]:
        """分配奖励"""
        if task_success:
            # 成功：按贡献分配
            total_reward = session.request.offered_reward
            
            # 标记接受
            for bid in session.selected_bids:
                for hist in self.bid_history:
                    if hist["bid_id"] == bid.bid_id:
                        hist["accepted"] = True
                        break
            
            # 计算分配
            if len(session.selected_bids) > 0:
                # 执行者获得60%，协作者分剩余
                executor_share = total_reward * 0.6
                collaborator_share = (total_reward - executor_share) / (len(session.selected_bids) - 1)
                
                allocations = {
                    session.selected_bids[0].bidder: executor_share
                }
                
                for bid in session.selected_bids[1:]:
                    allocations[bid.bidder] = collaborator_share
                
                # 衰减因子
                for bidder in allocations:
                    allocations[bidder] *= self.config["reward_decay"]
                
                self.stats["total_rewards_distributed"] += total_reward
                
                return allocations
        else:
            # 失败：少量奖励给尝试者
            return {}
    
    # ==================== 统计与查询 ====================
    
    def _update_stats(self, session: NegotiationSession):
        """更新统计"""
        n = self.stats["successful_negotiations"] + self.stats["failed_negotiations"]
        if n > 0:
            self.stats["avg_negotiation_time"] = (
                (self.stats["avg_negotiation_time"] * (n - 1) + session.negotiation_time) / n
            )
        
        if session.state == NegotiationState.COMPLETED:
            self.stats["avg_participants"] = (
                (self.stats["avg_participants"] * (self.stats["successful_negotiations"] - 1) +
                 len(session.selected_bids)) / max(1, self.stats["successful_negotiations"])
            )
    
    def get_stats(self) -> Dict:
        """获取统计"""
        total = self.stats["total_requests"]
        successful = self.stats["successful_negotiations"]
        
        return {
            "total_requests": total,
            "successful": successful,
            "failed": self.stats["failed_negotiations"],
            "success_rate": successful / total if total > 0 else 0,
            "avg_negotiation_time": self.stats["avg_negotiation_time"],
            "avg_participants": self.stats["avg_participants"],
            "total_rewards": self.stats["total_rewards_distributed"],
            "active_sessions": len(self.active_sessions),
            "pending_requests": len(self.pending_requests)
        }
    
    def get_session_status(self, request_id: str) -> Optional[Dict]:
        """获取会话状态"""
        if request_id in self.active_sessions:
            session = self.active_sessions[request_id]
            return {
                "session_id": session.session_id,
                "state": session.state.value,
                "participants": len(session.bids),
                "selected": len(session.selected_bids),
                "total_cost": session.total_cost,
                "guaranteed_latency": session.guaranteed_latency
            }
        return None
    
    def export_history(self, filepath: str):
        """导出历史"""
        with open(filepath, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "stats": self.get_stats(),
                "bid_history": self.bid_history
            }, f, indent=2)
        print(f"[Negotiation] History exported to {filepath}")


# ==================== 工厂函数 ====================

def create_negotiation_module(config: Dict = None) -> ValueNegotiation:
    """创建协商模块"""
    return ValueNegotiation(config)


# ==================== 测试 ====================

async def test_negotiation():
    """测试协商模块"""
    print("=" * 70)
    print("Value Negotiation Test")
    print("=" * 70)
    
    # 创建模块
    negotiation = create_negotiation_module()
    
    # 注册agents
    negotiation.register_agent("agent_001", ["standard", "complex"])
    negotiation.register_agent("agent_002", ["standard"])
    negotiation.register_agent("agent_003", ["complex", "critical"])
    
    # 更新状态
    negotiation.update_agent_status("agent_001", 0.2, 0.9)
    negotiation.update_agent_status("agent_002", 0.3, 0.85)
    negotiation.update_agent_status("agent_003", 0.5, 0.75)
    
    print(f"\nRegistered {len(negotiation.agent_capabilities)} agents")
    
    # 创建协商请求
    request_id = negotiation.create_negotiation_request(
        task_id="task_001",
        requester="scheduler",
        task_type="complex",
        complexity=0.8,
        deadline=1000,
        factors={"proper_validation": True},
        priority=7
    )
    
    print(f"\nNegotiation request: {request_id}")
    
    # 开始协商
    print("\nStarting negotiation...")
    session = await negotiation.start_negotiation(request_id)
    
    print(f"\nNegotiation result:")
    print(f"  State: {session.state.value}")
    print(f"  Participants: {len(session.bids)}")
    print(f"  Selected: {len(session.selected_bids)}")
    print(f"  Cost: {session.total_cost:.2f}")
    print(f"  Latency: {session.guaranteed_latency}ms")
    print(f"  Time: {session.negotiation_time:.0f}ms")
    
    # 分配奖励
    allocations = negotiation.distribute_rewards(session, task_success=True)
    print(f"\nReward distribution:")
    for agent, reward in allocations.items():
        print(f"  {agent}: {reward:.2f}")
    
    # 打印统计
    print("\n" + "=" * 70)
    print("Statistics")
    print("=" * 70)
    
    stats = negotiation.get_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.2f}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_negotiation())
