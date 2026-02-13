#!/usr/bin/env python3
#===============================================================================
# Phase III 设备连接检查脚本 (check_devices.py)
#
# 功能:
#   - 检查Agent与本地/云端的网络与硬件状态
#   - 输出可用Agent列表、状态、IP/端口
#   - 验证各模块连通性
#
# 用法:
#   python3 check_devices.py [--verbose]
#
#===============================================================================

import asyncio
import json
import socket
import time
import sys
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# 添加Phase3目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

#===============================================================================
# 配置
#===============================================================================

DEFAULT_PORTS = {
    "local_executor": 8001,
    "collab_executor": 8002,
    "cloud_gateway": 8003,
    "task_scheduler": 8000,
    "value_model": 8004,
}

TIMEOUT_SECONDS = 3

#===============================================================================
# 数据结构
#===============================================================================

class DeviceStatus(Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"

@dataclass
class AgentInfo:
    """Agent信息"""
    agent_id: str
    name: str
    status: DeviceStatus
    ip: Optional[str]
    port: int
    load: float
    capabilities: List[str]
    last_heartbeat: Optional[datetime]
    response_time_ms: Optional[float]
    error: Optional[str]

@dataclass
class NetworkCheck:
    """网络检查结果"""
    target: str
    host: str
    port: int
    reachable: bool
    response_time_ms: float
    error: Optional[str]

#===============================================================================
# 检查类
#===============================================================================

class DeviceChecker:
    """设备连接检查器"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.agents: List[AgentInfo] = []
        self.checks: List[NetworkCheck] = []
    
    def log(self, message: str):
        """日志输出"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def check_port(self, host: str, port: int, timeout: int = TIMEOUT_SECONDS) -> Tuple[bool, float, Optional[str]]:
        """
        检查端口是否可达
        
        Returns:
            (是否可达, 响应时间ms, 错误信息)
        """
        start_time = time.time()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            
            elapsed = (time.time() - start_time) * 1000
            
            if result == 0:
                return True, elapsed, None
            else:
                return False, elapsed, f"Connection refused (code: {result})"
                
        except socket.timeout:
            elapsed = (time.time() - start_time) * 1000
            return False, elapsed, "Connection timeout"
            
        except Exception as e:
            elapsed = (time.time() - start_time) * 1000
            return False, elapsed, str(e)
    
    def check_localhost_ports(self) -> List[NetworkCheck]:
        """检查本地端口"""
        self.log("检查本地端口...")
        
        checks = []
        for name, port in DEFAULT_PORTS.items():
            reachable, rt, error = self.check_port("127.0.0.1", port)
            check = NetworkCheck(
                target=name,
                host="127.0.0.1",
                port=port,
                reachable=reachable,
                response_time_ms=rt,
                error=error
            )
            checks.append(check)
            
            if reachable:
                self.log(f"  [OK] {name}:127.0.0.1:{port} ({rt:.1f}ms)")
            else:
                self.log(f"  [--] {name}:127.0.0.1:{port} - {error or 'unreachable'}")
        
        return checks
    
    def scan_local_network(self) -> List[str]:
        """扫描本地网络"""
        self.log("扫描本地网络...")
        
        # 获取本机IP
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except:
            local_ip = "192.168.1.1"
        
        self.log(f"  本机IP: {local_ip}")
        
        # 扫描常见IP段
        network_base = ".".join(local_ip.split(".")[:3])
        found_ips = []
        
        # 扫描前16个IP
        for i in range(1, 17):
            ip = f"{network_base}.{i}"
            if ip == local_ip:
                continue
            
            try:
                reachable, _, _ = self.check_port(ip, 22, timeout=0.5)
                if reachable:
                    found_ips.append(ip)
                    self.log(f"  [FOUND] {ip} (SSH open)")
            except:
                pass
        
        if found_ips:
            self.log(f"  找到 {len(found_ips)} 个在线设备")
        else:
            self.log("  未发现其他设备")
        
        return found_ips
    
    def discover_agents(self) -> List[AgentInfo]:
        """发现可用Agent"""
        self.log("发现Agent...")
        
        # 本地Agent
        local_agents = [
            AgentInfo(
                agent_id="local_001",
                name="Local Executor",
                status=DeviceStatus.ONLINE if self._check_agent("local") else DeviceStatus.UNKNOWN,
                ip="127.0.0.1",
                port=DEFAULT_PORTS["local_executor"],
                load=0.0,
                capabilities=["local_execution", "task_processing"],
                last_heartbeat=datetime.now() if self._check_agent("local") else None,
                response_time_ms=self._measure_response("local") if self._check_agent("local") else None,
                error=None
            )
        ]
        
        # 远程Agent配置（需要实际配置）
        remote_agents = [
            AgentInfo(
                agent_id="raspberry_001",
                name="Raspberry Pi 4B",
                status=DeviceStatus.UNKNOWN,
                ip="192.168.1.100",
                port=8001,
                load=0.0,
                capabilities=["local_execution", "collab_execution", "cloud_fallback"],
                last_heartbeat=None,
                response_time_ms=None,
                error="Not configured"
            ),
            AgentInfo(
                agent_id="raspberry_zero_001",
                name="Raspberry Pi Zero 2W",
                status=DeviceStatus.UNKNOWN,
                ip="192.168.1.101",
                port=8001,
                load=0.0,
                capabilities=["local_execution"],
                last_heartbeat=None,
                response_time_ms=None,
                error="Not configured"
            ),
            AgentInfo(
                agent_id="esp32_001",
                name="ESP32-S3 #1",
                status=DeviceStatus.UNKNOWN,
                ip="192.168.1.102",
                port=80,
                load=0.0,
                capabilities=["iot_control", "sensor_data"],
                last_heartbeat=None,
                response_time_ms=None,
                error="Not configured"
            ),
            AgentInfo(
                agent_id="esp32_002",
                name="ESP32-S3 #2",
                status=DeviceStatus.UNKNOWN,
                ip="192.168.1.103",
                port=80,
                load=0.0,
                capabilities=["iot_control", "sensor_data"],
                last_heartbeat=None,
                response_time_ms=None,
                error="Not configured"
            )
        ]
        
        agents = local_agents + remote_agents
        
        for agent in agents:
            if agent.status == DeviceStatus.UNKNOWN and agent.ip:
                reachable, rt, _ = self.check_port(agent.ip, agent.port, timeout=1)
                if reachable:
                    agent.status = DeviceStatus.ONLINE
                    agent.response_time_ms = rt
                    agent.load = self._get_agent_load(agent.ip)
        
        return agents
    
    def _check_agent(self, agent_type: str) -> bool:
        """检查Agent是否运行"""
        port = DEFAULT_PORTS.get(f"{agent_type}_executor", 8001)
        reachable, _, _ = self.check_port("127.0.0.1", port, timeout=1)
        return reachable
    
    def _measure_response(self, agent_type: str) -> float:
        """测量响应时间"""
        port = DEFAULT_PORTS.get(f"{agent_type}_executor", 8001)
        reachable, rt, _ = self.check_port("127.0.0.1", port, timeout=1)
        return rt if reachable else 0
    
    def _get_agent_load(self, ip: str) -> float:
        """获取Agent负载（模拟值）"""
        import random
        return random.uniform(0.1, 0.6)
    
    def check_cloud_connectivity(self) -> List[NetworkCheck]:
        """检查云端连接"""
        self.log("检查云端连接...")
        
        cloud_targets = [
            ("openai_api", "api.openai.com", 443),
            ("anthropic_api", "api.anthropic.com", 443),
            ("cloudflare_dns", "1.1.1.1", 53),
            ("google_dns", "8.8.8.8", 53),
        ]
        
        checks = []
        for name, host, port in cloud_targets:
            reachable, rt, error = self.check_port(host, port, timeout=2)
            check = NetworkCheck(
                target=name,
                host=host,
                port=port,
                reachable=reachable,
                response_time_ms=rt,
                error=error
            )
            checks.append(check)
            
            symbol = "[OK]" if reachable else "[--]"
            self.log(f"  {symbol} {name} ({host}:{port})")
        
        return checks
    
    def check_network_speed(self) -> Dict:
        """检查网络速度"""
        self.log("测试网络速度...")
        
        test_hosts = [
            ("114 DNS", "114.114.114.114", 53),
            ("Cloudflare", "1.1.1.1", 53),
            ("Google", "8.8.8.8", 53),
        ]
        
        results = {}
        for name, host, port in test_hosts:
            reachable, rt, _ = self.check_port(host, port, timeout=2)
            results[name] = {
                "reachable": reachable,
                "latency_ms": round(rt, 1) if reachable else None
            }
            if reachable:
                self.log(f"  [OK] {name}: {rt:.1f}ms")
            else:
                self.log(f"  [--] {name}: unreachable")
        
        return results
    
    def generate_report(self) -> Dict:
        """生成检查报告"""
        self.log("生成检查报告...")
        
        # 执行所有检查
        self.checks = self.check_localhost_ports()
        agents = self.discover_agents()
        cloud_checks = self.check_cloud_connectivity()
        speed_tests = self.check_network_speed()
        
        # 汇总
        report = {
            "timestamp": datetime.now().isoformat(),
            "local_ports": {
                check.target: {
                    "reachable": check.reachable,
                    "latency_ms": round(check.response_time_ms, 1) if check.reachable else None
                }
                for check in self.checks
            },
            "agents": [
                {
                    "agent_id": a.agent_id,
                    "name": a.name,
                    "status": a.status.value,
                    "ip": a.ip,
                    "port": a.port,
                    "load": round(a.load, 2),
                    "capabilities": a.capabilities,
                    "latency_ms": round(a.response_time_ms, 1) if a.response_time_ms else None
                }
                for a in agents
            ],
            "cloud_connectivity": {
                check.target: {
                    "reachable": check.reachable,
                    "latency_ms": round(check.response_time_ms, 1) if check.reachable else None
                }
                for check in cloud_checks
            },
            "network_speed": {
                name: {
                    "reachable": v["reachable"],
                    "latency_ms": v["latency_ms"]
                }
                for name, v in speed_tests.items()
            },
            "summary": {
                "total_agents": len(agents),
                "online_agents": sum(1 for a in agents if a.status == DeviceStatus.ONLINE),
                "offline_agents": sum(1 for a in agents if a.status == DeviceStatus.OFFLINE),
                "cloud_reachable": sum(1 for c in cloud_checks if c.reachable),
                "network_status": "good" if sum(1 for v in speed_tests.values() if v.get("latency_ms", 0) < 100) >= 2 else "slow"
            }
        }
        
        return report
    
    def print_summary(self, report: Dict):
        """打印汇总"""
        summary = report["summary"]
        
        print()
        print("=" * 70)
        print("DEVICE CHECK SUMMARY")
        print("=" * 70)
        
        print()
        print("[Agent Status]")
        print(f"  Total:  {summary['total_agents']}")
        print(f"  Online: {summary['online_agents']}")
        print(f"  Offline: {summary['offline_agents']}")
        
        print()
        print("[Agent List]")
        for agent in report["agents"]:
            symbol = "[ON]" if agent["status"] == "online" else "[OFF]"
            latency = f"{agent['latency_ms']}ms" if agent["latency_ms"] else "N/A"
            print(f"  {symbol} {agent['name']:<20} {agent['ip']:<15} {latency}")
        
        print()
        print("[Cloud Connectivity]")
        cloud_ok = sum(1 for c in report["cloud_connectivity"].values() if c["reachable"])
        print(f"  Reachable: {cloud_ok}/4")
        
        print()
        print("[Network Status]")
        print(f"  Overall: {summary['network_status'].upper()}")
        
        print()
        print("=" * 70)
    
    def save_report(self, report: Dict, filename: str = "device_report.json"):
        """保存报告"""
        report_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"Report saved: {report_path}")


#===============================================================================
# 主程序
#===============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase III Device Connection Checker")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--output", "-o", type=str, default="device_report.json", 
                        help="Output filename")
    args = parser.parse_args()
    
    print()
    print("=" * 70)
    print("Phase III Device Connection Checker")
    print("=" * 70)
    print()
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 创建检查器
    checker = DeviceChecker(verbose=args.verbose)
    
    # 生成报告
    report = checker.generate_report()
    
    # 打印汇总
    checker.print_summary(report)
    
    # 保存报告
    checker.save_report(report, args.output)
    
    print()
    print("Check complete.")


if __name__ == "__main__":
    main()
