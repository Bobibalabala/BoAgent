#!/usr/bin/env bash

# BoAgent 服务管理脚本
# 用于启动、停止、重启、查看状态和日志

set -e

# ===== 基本变量定义 =====

# 项目根目录（脚本所在目录的上一级）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# 运行时目录
RUN_DIR="$PROJECT_ROOT/.run"
PID_DIR="$RUN_DIR"
LOG_DIR="$RUN_DIR/logs"

# PID 文件路径
BACKEND_PID_FILE="$PID_DIR/backend.pid"
FRONTEND_PID_FILE="$PID_DIR/frontend.pid"

# 端口配置文件路径
BACKEND_PORT_FILE="$PID_DIR/backend.port"
FRONTEND_PORT_FILE="$PID_DIR/frontend.port"

# 日志文件路径
BACKEND_LOG_FILE="$LOG_DIR/backend.log"
FRONTEND_LOG_FILE="$LOG_DIR/frontend.log"

# 默认端口
DEFAULT_BACKEND_PORT=8888
DEFAULT_FRONTEND_PORT=7777

# 优雅关闭超时时间（秒）
SHUTDOWN_TIMEOUT=5

# 前台运行模式标志
FOREGROUND_MODE=false

# ===== 颜色输出函数 =====

# 成功消息（绿色）
success() {
    echo -e "\033[0;32m✓ $*\033[0m"
}

# 错误消息（红色）
error() {
    echo -e "\033[0;31m✗ $*\033[0m" >&2
}

# 警告消息（黄色）
warning() {
    echo -e "\033[0;33m⚠ $*\033[0m"
}

# 信息消息（蓝色）
info() {
    echo -e "\033[0;34mℹ $*\033[0m"
}

# ===== 使用说明 =====

show_usage() {
    cat <<EOF
BoAgent 服务管理脚本

用法:
  $0 <command> [options]

命令:
  start                    启动前后端服务
  stop                     停止前后端服务
  restart                  重启前后端服务
  status                   查看服务运行状态
  logs <service>           查看服务日志

  start-backend            仅启动后端服务
  start-frontend           仅启动前端服务
  stop-backend             仅停止后端服务
  stop-frontend            仅停止前端服务

选项:
  --backend-port <port>    后端端口（默认: $DEFAULT_BACKEND_PORT）
  --frontend-port <port>   前端端口（默认: $DEFAULT_FRONTEND_PORT）
  --backend-only           仅启动后端服务
  --frontend-only          仅启动前端服务
  --port <port>            为单独服务命令指定端口
  --foreground, -f         前台运行，实时显示日志（Ctrl+C 停止）

日志服务:
  backend                  查看后端日志
  frontend                 查看前端日志
  all                      查看所有服务日志

示例:
  $0 start
  $0 start --backend-port 8000 --frontend-port 3000
  $0 start --foreground
  $0 start --backend-only -f
  $0 start --frontend-only --foreground
  $0 stop
  $0 restart
  $0 status
  $0 logs backend
  $0 start-backend --port 8000
  $0 stop-frontend

EOF
}

# ===== 依赖检查 =====

check_dependencies() {
    local missing_deps=()

    if ! command -v uvicorn &>/dev/null; then
        missing_deps+=("uvicorn")
    fi

    if ! command -v pnpm &>/dev/null; then
        missing_deps+=("pnpm")
    fi

    if [ ${#missing_deps[@]} -gt 0 ]; then
        error "缺少必需的依赖: ${missing_deps[*]}"
        error "请安装缺失的依赖后重试"
        exit 1
    fi
}

# ===== 初始化 =====

init_directories() {
    mkdir -p "$RUN_DIR"
    mkdir -p "$LOG_DIR"
}

# ===== 进程状态管理 =====

# 检查端口是否被占用
check_port() {
    local port=$1
    local service_name=$2

    # 使用 lsof 检查端口占用
    local pid
    pid=$(lsof -Pi :$port -sTCP:LISTEN -t 2>/dev/null)

    if [ -n "$pid" ]; then
        error "端口 $port 已被占用 (PID: $pid)"
        info "运行以下命令清理："
        info "  lsof -ti:$port | xargs kill"
        return 1
    fi

    return 0
}

# 检查进程是否运行
is_process_running() {
    local pid_file=$1

    if [ ! -f "$pid_file" ]; then
        return 1
    fi

    local pid
    pid=$(cat "$pid_file")

    if kill -0 "$pid" 2>/dev/null; then
        return 0
    else
        return 1
    fi
}

# 获取服务状态
get_service_status() {
    local service=$1
    local pid_file=$2

    if is_process_running "$pid_file"; then
        local pid
        pid=$(cat "$pid_file")
        echo "running|$pid"
    else
        echo "stopped|"
    fi
}

# 清理僵尸 PID 文件
cleanup_stale_pid() {
    local pid_file=$1

    if [ -f "$pid_file" ]; then
        local pid
        pid=$(cat "$pid_file")

        if ! kill -0 "$pid" 2>/dev/null; then
            warning "检测到僵尸 PID 文件，正在清理: $pid_file"
            rm -f "$pid_file"
        fi
    fi
}

# 前台模式：同时启动两个服务
start_both_foreground() {
    local backend_port=$1
    local frontend_port=$2

    info "前台模式启动服务 (后端: $backend_port, 前端: $frontend_port)"
    info "按 Ctrl+C 停止所有服务"
    echo ""

    # 在后台启动两个服务，但保持当前脚本在前台
    cd "$PROJECT_ROOT/backend"
    uvicorn boagent.main:app --host 0.0.0.0 --port "$backend_port" 2>&1 | sed "s/^/$(printf '\033[0;34m[后端]\033[0m ') /" &
    local backend_pid=$!

    cd "$PROJECT_ROOT"
    VITE_PORT=$frontend_port pnpm --filter @boagent/web dev 2>&1 | sed "s/^/$(printf '\033[0;36m[前端]\033[0m ') /" &
    local frontend_pid=$!

    # 保存 PID 供清理函数使用
    echo "$backend_pid" >/tmp/boagent_fg_backend.pid
    echo "$frontend_pid" >/tmp/boagent_fg_frontend.pid

    # 等待两个服务
    wait $backend_pid $frontend_pid
}

# 清理前台服务
cleanup_foreground_services() {
    info "正在停止前台服务..."

    if [ -f /tmp/boagent_fg_backend.pid ]; then
        local backend_pid
        backend_pid=$(cat /tmp/boagent_fg_backend.pid)
        kill -TERM -"$backend_pid" 2>/dev/null || true
        rm -f /tmp/boagent_fg_backend.pid
    fi

    if [ -f /tmp/boagent_fg_frontend.pid ]; then
        local frontend_pid
        frontend_pid=$(cat /tmp/boagent_fg_frontend.pid)
        kill -TERM -"$frontend_pid" 2>/dev/null || true
        rm -f /tmp/boagent_fg_frontend.pid
    fi

    # 等待进程退出
    sleep 2

    success "前台服务已停止"
    exit 0
}


# ===== 后端服务管理 =====

start_backend() {
    local port=${1:-$DEFAULT_BACKEND_PORT}

    cleanup_stale_pid "$BACKEND_PID_FILE"

    if is_process_running "$BACKEND_PID_FILE"; then
        warning "后端服务已在运行中 (PID: $(cat "$BACKEND_PID_FILE"))"
        return 1
    fi

    # 检查端口是否可用
    if ! check_port "$port" "后端"; then
        return 1
    fi

    info "正在启动后端服务 (端口: $port)..."

    cd "$PROJECT_ROOT/backend"

    if [ "$FOREGROUND_MODE" = true ]; then
        info "按 Ctrl+C 停止后端服务"
        echo ""

        # 直接前台运行，uvicorn 会处理 Ctrl+C
        exec uvicorn boagent.main:app --host 0.0.0.0 --port "$port"
    else
        # 后台运行，重定向到日志文件
        nohup uvicorn boagent.main:app --host 0.0.0.0 --port "$port" \
            >"$BACKEND_LOG_FILE" 2>&1 &
        local pid=$!

        echo "$pid" >"$BACKEND_PID_FILE"
        echo "$port" >"$BACKEND_PORT_FILE"

        sleep 1

        if kill -0 "$pid" 2>/dev/null; then
            success "后端服务已启动 (PID: $pid, 端口: $port)"
            return 0
        else
            error "后端服务启动失败，请查看日志: $BACKEND_LOG_FILE"
            rm -f "$BACKEND_PID_FILE"
            return 1
        fi
    fi
}

stop_backend() {
    cleanup_stale_pid "$BACKEND_PID_FILE"

    if ! is_process_running "$BACKEND_PID_FILE"; then
        warning "后端服务未运行"
        return 1
    fi

    local pid
    pid=$(cat "$BACKEND_PID_FILE")

    info "正在停止后端服务 (PID: $pid)..."

    kill -TERM "$pid" 2>/dev/null || true

    local elapsed=0
    while kill -0 "$pid" 2>/dev/null && [ $elapsed -lt $SHUTDOWN_TIMEOUT ]; do
        sleep 1
        elapsed=$((elapsed + 1))
    done

    if kill -0 "$pid" 2>/dev/null; then
        warning "进程未在 ${SHUTDOWN_TIMEOUT}秒内退出，强制终止..."
        kill -KILL "$pid" 2>/dev/null || true
        sleep 1
    fi

    rm -f "$BACKEND_PID_FILE"
    rm -f "$BACKEND_PORT_FILE"
    success "后端服务已停止"
    return 0
}

# ===== 前端服务管理 =====

start_frontend() {
    local port=${1:-$DEFAULT_FRONTEND_PORT}

    cleanup_stale_pid "$FRONTEND_PID_FILE"

    if is_process_running "$FRONTEND_PID_FILE"; then
        warning "前端服务已在运行中 (PID: $(cat "$FRONTEND_PID_FILE"))"
        return 1
    fi

    # 检查端口是否可用
    if ! check_port "$port" "前端"; then
        return 1
    fi

    info "正在启动前端服务 (端口: $port)..."

    cd "$PROJECT_ROOT"

    if [ "$FOREGROUND_MODE" = true ]; then
        info "按 Ctrl+C 停止前端服务"
        echo ""

        # 直接前台运行，pnpm/vite 会处理 Ctrl+C
        exec env VITE_PORT=$port pnpm --filter @boagent/web dev
    else
        # 后台运行，重定向到日志文件
        VITE_PORT=$port nohup pnpm --filter @boagent/web dev \
            >"$FRONTEND_LOG_FILE" 2>&1 &
        local pid=$!

        echo "$pid" >"$FRONTEND_PID_FILE"
        echo "$port" >"$FRONTEND_PORT_FILE"

        sleep 1

        if kill -0 "$pid" 2>/dev/null; then
            success "前端服务已启动 (PID: $pid, 端口: $port)"
            return 0
        else
            error "前端服务启动失败，请查看日志: $FRONTEND_LOG_FILE"
            rm -f "$FRONTEND_PID_FILE"
            return 1
        fi
    fi
}

stop_frontend() {
    cleanup_stale_pid "$FRONTEND_PID_FILE"

    if ! is_process_running "$FRONTEND_PID_FILE"; then
        warning "前端服务未运行"
        return 1
    fi

    local pid
    pid=$(cat "$FRONTEND_PID_FILE")

    info "正在停止前端服务 (PID: $pid)..."

    kill -TERM "$pid" 2>/dev/null || true

    local elapsed=0
    while kill -0 "$pid" 2>/dev/null && [ $elapsed -lt $SHUTDOWN_TIMEOUT ]; do
        sleep 1
        elapsed=$((elapsed + 1))
    done

    if kill -0 "$pid" 2>/dev/null; then
        warning "进程未在 ${SHUTDOWN_TIMEOUT}秒内退出，强制终止..."
        kill -KILL "$pid" 2>/dev/null || true
        sleep 1
    fi

    rm -f "$FRONTEND_PID_FILE"
    rm -f "$FRONTEND_PORT_FILE"
    success "前端服务已停止"
    return 0
}

# ===== 组合命令 =====

cmd_start() {
    local backend_port=$DEFAULT_BACKEND_PORT
    local frontend_port=$DEFAULT_FRONTEND_PORT
    local backend_only=false
    local frontend_only=false

    while [[ $# -gt 0 ]]; do
        case $1 in
        --backend-port)
            backend_port=$2
            shift 2
            ;;
        --frontend-port)
            frontend_port=$2
            shift 2
            ;;
        --backend-only)
            backend_only=true
            shift
            ;;
        --frontend-only)
            frontend_only=true
            shift
            ;;
        --foreground | -f)
            FOREGROUND_MODE=true
            shift
            ;;
        *)
            shift
            ;;
        esac
    done

    init_directories

    # Keep the frontend proxy aligned with the backend selected for this run.
    export VITE_BACKEND_URL="${VITE_BACKEND_URL:-http://localhost:${backend_port}}"

    if [[ "$frontend_only" == "true" ]]; then
        start_frontend "$frontend_port"
    elif [[ "$backend_only" == "true" ]]; then
        start_backend "$backend_port"
    else
        if [ "$FOREGROUND_MODE" = true ]; then
            # 前台模式：同时启动两个服务需要使用 trap 处理信号
            trap 'cleanup_foreground_services' EXIT INT TERM
            start_both_foreground "$backend_port" "$frontend_port"
        else
            start_backend "$backend_port"
            start_frontend "$frontend_port"
        fi
    fi
}

cmd_stop() {
    # stop_* 在服务本来未启动时返回 1；停止/重启应继续处理其它服务。
    stop_backend || true
    stop_frontend || true
}

cmd_restart() {
    local backend_port=$DEFAULT_BACKEND_PORT
    local frontend_port=$DEFAULT_FRONTEND_PORT
    local foreground=false

    while [[ $# -gt 0 ]]; do
        case $1 in
        --backend-port)
            backend_port=$2
            shift 2
            ;;
        --frontend-port)
            frontend_port=$2
            shift 2
            ;;
        --foreground|-f|-forground|--forground)
            foreground=true
            shift
            ;;
        *)
            shift
            ;;
        esac
    done

    info "正在重启服务..."
    cmd_stop
    sleep 1
    if [[ "$foreground" == "true" ]]; then
        cmd_start --backend-port "$backend_port" --frontend-port "$frontend_port" --foreground
    else
        cmd_start --backend-port "$backend_port" --frontend-port "$frontend_port"
    fi
}

cmd_status() {
    echo "=== BoAgent 服务状态 ==="
    echo ""

    local backend_status
    backend_status=$(get_service_status "backend" "$BACKEND_PID_FILE")
    local backend_state
    backend_state=$(echo "$backend_status" | cut -d'|' -f1)
    local backend_pid
    backend_pid=$(echo "$backend_status" | cut -d'|' -f2)

    echo -n "后端服务: "
    if [ "$backend_state" = "running" ]; then
        local backend_port=$DEFAULT_BACKEND_PORT
        if [ -f "$BACKEND_PORT_FILE" ]; then
            backend_port=$(cat "$BACKEND_PORT_FILE")
        fi
        success "运行中 (PID: $backend_pid, 端口: $backend_port)"
    else
        error "已停止"
    fi

    local frontend_status
    frontend_status=$(get_service_status "frontend" "$FRONTEND_PID_FILE")
    local frontend_state
    frontend_state=$(echo "$frontend_status" | cut -d'|' -f1)
    local frontend_pid
    frontend_pid=$(echo "$frontend_status" | cut -d'|' -f2)

    echo -n "前端服务: "
    if [ "$frontend_state" = "running" ]; then
        local frontend_port=$DEFAULT_FRONTEND_PORT
        if [ -f "$FRONTEND_PORT_FILE" ]; then
            frontend_port=$(cat "$FRONTEND_PORT_FILE")
        fi
        success "运行中 (PID: $frontend_pid, 端口: $frontend_port)"
    else
        error "已停止"
    fi
}

# ===== 日志查看 =====

cmd_logs() {
    local service=${1:-all}

    case $service in
    backend)
        if [ -f "$BACKEND_LOG_FILE" ]; then
            info "=== 后端日志（最近 50 行）==="
            tail -n 50 "$BACKEND_LOG_FILE"
        else
            warning "后端日志文件不存在: $BACKEND_LOG_FILE"
        fi
        ;;
    frontend)
        if [ -f "$FRONTEND_LOG_FILE" ]; then
            info "=== 前端日志（最近 50 行）==="
            tail -n 50 "$FRONTEND_LOG_FILE"
        else
            warning "前端日志文件不存在: $FRONTEND_LOG_FILE"
        fi
        ;;
    all)
        if [ -f "$BACKEND_LOG_FILE" ]; then
            info "=== 后端日志（最近 50 行）==="
            tail -n 50 "$BACKEND_LOG_FILE" | sed 's/^/[BACKEND] /'
            echo ""
        else
            warning "后端日志文件不存在"
        fi

        if [ -f "$FRONTEND_LOG_FILE" ]; then
            info "=== 前端日志（最近 50 行）==="
            tail -n 50 "$FRONTEND_LOG_FILE" | sed 's/^/[FRONTEND] /'
        else
            warning "前端日志文件不存在"
        fi
        ;;
    *)
        error "未知服务: $service"
        error "可用服务: backend, frontend, all"
        exit 1
        ;;
    esac
}

# ===== 主函数 =====

main() {
    if [ $# -eq 0 ]; then
        show_usage
        exit 1
    fi

    local command=$1
    shift

    case $command in
    start)
        check_dependencies
        cmd_start "$@"
        ;;
    stop)
        cmd_stop
        ;;
    restart)
        check_dependencies
        cmd_restart "$@"
        ;;
    status)
        cmd_status
        ;;
    logs)
        cmd_logs "$@"
        ;;
    start-backend)
        check_dependencies
        init_directories
        local port=$DEFAULT_BACKEND_PORT
        while [[ $# -gt 0 ]]; do
            case $1 in
            --port)
                port=$2
                shift 2
                ;;
            *)
                shift
                ;;
            esac
        done
        start_backend "$port"
        ;;
    start-frontend)
        check_dependencies
        init_directories
        local port=$DEFAULT_FRONTEND_PORT
        while [[ $# -gt 0 ]]; do
            case $1 in
            --port)
                port=$2
                shift 2
                ;;
            *)
                shift
                ;;
            esac
        done
        start_frontend "$port"
        ;;
    stop-backend)
        stop_backend
        ;;
    stop-frontend)
        stop_frontend
        ;;
    help | --help | -h)
        show_usage
        exit 0
        ;;
    *)
        error "未知命令: $command"
        echo ""
        show_usage
        exit 1
        ;;
    esac
}

main "$@"
