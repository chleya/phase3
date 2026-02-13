#!/bin/bash
#===============================================================================
# Phase III 部署脚本 (deploy.sh)
#
# 功能:
#   - 自动配置本地/协作/云端执行环境
#   - 加载 Phase III 优化配置
#   - 启动各模块并初始化日志
#
# 用法:
#   chmod +x deploy.sh
#   ./deploy.sh [--mode all|local|cloud|check]
#
#===============================================================================

set -e  # 遇错即停

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置路径
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PHASE3_DIR="${SCRIPT_DIR}"
CONFIG_FILE="${PHASE3_DIR}/optimized_config.json"
LOG_DIR="${PHASE3_DIR}/logs"
PID_DIR="${PHASE3_DIR}/pids"

# 默认模式
MODE="all"

#===============================================================================
# 辅助函数
#===============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $(date '+%H:%M:%S') - $1"
}

#-------------------------------------------------------------------------------
# 检查Python环境
#-------------------------------------------------------------------------------
check_python() {
    log_info "检查Python环境..."
    
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 未安装，请先安装 Python 3.8+"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
    log_success "Python版本: ${PYTHON_VERSION}"
    
    # 检查必需模块
    REQUIRED_MODULES=("asyncio" "json" "datetime" "uuid")
    for module in "${REQUIRED_MODULES[@]}"; do
        if python3 -c "import ${module}" 2>/dev/null; then
            log_success "模块 ${module}: OK"
        else
            log_warn "模块 ${module}: 未找到 (可能需要安装)"
        fi
    done
}

#-------------------------------------------------------------------------------
# 创建目录结构
#-------------------------------------------------------------------------------
setup_directories() {
    log_info "创建目录结构..."
    
    mkdir -p "${LOG_DIR}"
    mkdir -p "${PID_DIR}"
    mkdir -p "${PHASE3_DIR}/data"
    mkdir -p "${PHASE3_DIR}/cache"
    
    log_success "目录创建完成:"
    echo "  - LOG_DIR:   ${LOG_DIR}"
    echo "  - PID_DIR:   ${PID_DIR}"
    echo "  - DATA_DIR:  ${PHASE3_DIR}/data"
    echo "  - CACHE_DIR: ${PHASE3_DIR}/cache"
}

#-------------------------------------------------------------------------------
# 加载优化配置
#-------------------------------------------------------------------------------
load_config() {
    log_info "加载优化配置..."
    
    if [ ! -f "${CONFIG_FILE}" ]; then
        log_warn "配置文件不存在，使用默认配置"
        create_default_config
        return
    fi
    
    # 检查配置语法
    if ! python3 -c "import json; json.load(open('${CONFIG_FILE}'))" 2>/dev/null; then
        log_error "配置文件语法错误"
        exit 1
    fi
    
    log_success "配置加载成功: ${CONFIG_FILE}"
    
    # 显示关键配置
    python3 -c "
import json
config = json.load(open('${CONFIG_FILE}'))
print()
print('  三目标权重:')
print('    - Reliability: ' + str(config.get('config', {}).get('reliability_weight', 'N/A')))
print('    - Latency:     ' + str(config.get('config', {}).get('latency_weight', 'N/A')))
print('    - Cost:        ' + str(config.get('config', {}).get('cost_weight', 'N/A')))
print()
print('  负载均衡:')
print('    - Max Load: ' + str(config.get('config', {}).get('max_agent_load', 'N/A')))
print()
print('  云端策略:')
print('    - Retry:   ' + str(config.get('config', {}).get('cloud_retry_max', 'N/A')))
print('    - Timeout: ' + str(config.get('config', {}).get('cloud_timeout_ms', 'N/A')))
"
}

create_default_config() {
    log_info "创建默认配置..."
    
    cat > "${CONFIG_FILE}" << 'EOF'
{
  "config": {
    "reliability_weight": 1.2,
    "latency_weight": 0.4,
    "cost_weight": 0.3,
    "max_agent_load": 0.7,
    "load_threshold_high": 0.7,
    "load_threshold_low": 0.3,
    "cloud_retry_max": 2,
    "cloud_timeout_ms": 3000,
    "cloud_fallback_enabled": true,
    "collab_min_agents": 2,
    "collab_max_agents": 3,
    "collab_timeout_ms": 2000
  },
  "version": "1.0",
  "created": "2026-02-06"
}
EOF
    
    log_success "默认配置已创建: ${CONFIG_FILE}"
}

#-------------------------------------------------------------------------------
# 检查系统资源
#-------------------------------------------------------------------------------
check_system() {
    log_info "检查系统资源..."
    
    # CPU核心数
    CPU_CORES=$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)
    log_success "CPU核心数: ${CPU_CORES}"
    
    # 内存
    if command -v free &> /dev/null; then
        MEM_TOTAL=$(free -m 2>/dev/null | grep Mem: | awk '{print $2}')
        log_success "内存: ${MEM_TOTAL}MB"
    elif command -v vm_stat &> /dev/null; then
        log_info "macOS系统，跳过内存检查"
    fi
    
    # 磁盘空间
    DISK_AVAILABLE=$(df -m . 2>/dev/null | tail -1 | awk '{print $4}')
    log_success "磁盘空间: ${DISK_AVAILABLE}MB"
}

#-------------------------------------------------------------------------------
# 初始化日志
#-------------------------------------------------------------------------------
init_logs() {
    log_info "初始化日志系统..."
    
    # 创建日志文件
    touch "${LOG_DIR}/system.log"
    touch "${LOG_DIR}/error.log"
    touch "${LOG_DIR}/execution.log"
    touch "${LOG_DIR}/collaboration.log"
    
    # 写入头部
    echo "===============================================================================" >> "${LOG_DIR}/system.log"
    echo "Phase III System Log - Started at $(date)" >> "${LOG_DIR}/system.log"
    echo "===============================================================================" >> "${LOG_DIR}/system.log"
    
    log_success "日志文件初始化完成"
    echo "  - ${LOG_DIR}/system.log"
    echo "  - ${LOG_DIR}/error.log"
    echo "  - ${LOG_DIR}/execution.log"
    echo "  - ${LOG_DIR}/collaboration.log"
}

#-------------------------------------------------------------------------------
# 启动各模块
#-------------------------------------------------------------------------------
start_modules() {
    log_info "启动 Phase III 模块..."
    
    MODULES=(
        "VALUE_MODEL.py:Value Model"
        "DECISION_PROTOCOL.py:Decision Protocol"
        "TASK_SCHEDULER.py:Task Scheduler"
        "LOCAL_EXECUTOR.py:Local Executor"
        "COLLABORATIVE_EXECUTOR.py:Collaborative Executor"
        "CLOUD_GATEWAY.py:Cloud Gateway"
        "FEEDBACK_AGGREGATOR.py:Feedback Aggregator"
        "VALUE_NEGOTIATION.py:Value Negotiation"
    )
    
    for module_info in "${MODULES[@]}"; do
        IFS=':' read -r module name <<< "$module_info"
        
        if [ -f "${PHASE3_DIR}/${module}" ]; then
            log_success "[READY] ${name}"
        else
            log_warn "[MISSING] ${module}"
        fi
    done
    
    echo
    log_info "模块就绪状态检查完成"
    log_info "实际启动请使用: python3 ${MODULE_NAME}.py"
}

#-------------------------------------------------------------------------------
# 显示使用说明
#===============================================================================
show_usage() {
    echo ""
    echo "==============================================================================="
    echo "Phase III 部署脚本使用说明"
    echo "==============================================================================="
    echo ""
    echo "用法:"
    echo "  ./deploy.sh [选项]"
    echo ""
    echo "选项:"
    echo "  --mode all      完整部署 (默认)"
    echo "  --mode local    仅本地环境"
    echo "  --mode cloud    仅云端配置"
    echo "  --mode check    仅检查环境"
    echo "  --help          显示此帮助"
    echo ""
    echo "示例:"
    echo "  ./deploy.sh --mode check    # 仅检查环境"
    echo "  ./deploy.sh --mode local    # 配置本地环境"
    echo "  ./deploy.sh                # 完整部署"
    echo ""
    echo "文件结构:"
    echo "  ${PHASE3_DIR}/"
    echo "    ├── *.py          # Phase III 模块"
    echo "    ├── logs/         # 日志文件"
    echo "    ├── pids/         # 进程PID"
    echo "    ├── data/         # 数据存储"
    echo "    └── cache/        # 缓存文件"
    echo ""
    echo "配置:"
    echo "  ${CONFIG_FILE}"
    echo ""
    echo "==============================================================================="
}

#===============================================================================
# 主程序
#===============================================================================

main() {
    echo ""
    echo "==============================================================================="
    echo "Phase III 部署脚本 v1.0"
    echo "==============================================================================="
    echo ""
    echo "时间: $(date)"
    echo "目录: ${PHASE3_DIR}"
    echo ""
    
    # 解析参数
    while [[ $# -gt 0 ]]; do
        case $1 in
            --mode)
                MODE="$2"
                shift 2
                ;;
            --help|-h)
                show_usage
                exit 0
                ;;
            *)
                log_error "未知参数: $1"
                show_usage
                exit 1
                ;;
        esac
    done
    
    echo "模式: ${MODE}"
    echo ""
    
    # 执行部署步骤
    case ${MODE} in
        check)
            check_python
            check_system
            setup_directories
            ;;
        local)
            check_python
            setup_directories
            load_config
            init_logs
            ;;
        cloud)
            load_config
            ;;
        all)
            check_python
            check_system
            setup_directories
            load_config
            init_logs
            start_modules
            ;;
        *)
            log_error "无效模式: ${MODE}"
            exit 1
            ;;
    esac
    
    echo ""
    echo "==============================================================================="
    log_success "Phase III 部署脚本执行完成"
    echo "==============================================================================="
    echo ""
    echo "下一步:"
    echo "  1. 连接设备后运行: python3 TASK_SCHEDULER.py"
    echo "  2. 查看日志: tail -f ${LOG_DIR}/system.log"
    echo "  3. 停止服务: kill \$(cat ${PID_DIR}/*.pid)"
    echo ""
}

# 运行主程序
main "$@"
