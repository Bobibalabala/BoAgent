#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/compose.yaml"
ENV_FILE="${SCRIPT_DIR}/.env.compose"
COMPOSE=(docker compose --project-directory "${SCRIPT_DIR}" --file "${COMPOSE_FILE}")

usage() {
    cat <<'EOF'
BoAgent Docker Compose 部署助手

用法：
  ./deploy/deploy.sh [选项] 命令

命令：
  up, deploy       构建应用镜像并以后台模式启动 api/web。
  down, stop       停止并删除 api/web 容器，保留命名数据卷。
  recreate         重新构建镜像并强制重建 api/web 容器，保留数据卷。
  restart          重启 api/web 容器，不重新构建镜像。
  logs             跟踪 api/web 日志；可在命令后指定服务名。
  ps               查看 api/web 容器状态。
  migrate          使用后端镜像针对外部数据库执行 Alembic upgrade head。
  destroy-data     在明确确认后永久删除本 Compose 项目的命名运行时数据卷。
                   此命令不会影响外部服务。
  help             显示此帮助信息。

选项：
  -h, --help       显示此详细帮助并成功退出。
  -f, --env FILE   指定 Compose 环境文件。默认使用 deploy/.env.compose。
                   该文件会作为服务 env_file 注入，因此必须包含后端配置。
  --no-build       对 up/deploy 跳过镜像构建，直接启动已有镜像。

示例：
  cp deploy/.env.compose.example deploy/.env.compose
  ./deploy/deploy.sh up
  ./deploy/deploy.sh recreate
  ./deploy/deploy.sh logs api
  ./deploy/deploy.sh migrate
  ./deploy/deploy.sh down

安全和数据规则：
  - 此脚本只管理 api 和 web 两个应用容器。
  - MySQL、Redis、S3/MinIO、Milvus、Elasticsearch、Celery 和 Flower
    都是外部服务，脚本不会创建、删除或重启它们。
  - down、stop、restart 和 recreate 都会保留命名运行时数据卷。
  - 普通命令不会执行 docker compose down -v。
  - destroy-data 具有破坏性，会删除本地运行时数据卷，并要求输入 DELETE
    进行确认；不会影响外部服务中的数据。
EOF
}

fail() {
    printf '错误：%s\n' "$1" >&2
    exit 1
}

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "找不到命令：$1"
}

check_environment() {
    [[ -f "${ENV_FILE}" ]] || fail "找不到环境文件 ${ENV_FILE}。请先从 deploy/.env.compose.example 复制并填写。"
}

compose() {
    COMPOSE_ENV_FILE="${ENV_FILE}" "${COMPOSE[@]}" --env-file "${ENV_FILE}" "$@"
}

confirm_destroy() {
    printf '警告：这将删除本地运行时数据卷，输入 DELETE 确认： '
    local answer
    read -r answer
    [[ "${answer}" == "DELETE" ]] || fail '未确认，已取消数据删除。'
}

main() {
    local command=''
    local no_build=0
    local -a command_args=()

    while (($# > 0)); do
        case "$1" in
            -h|--help)
                usage
                return 0
                ;;
            -f|--env)
                (($# >= 2)) || fail "选项 $1 需要环境文件路径"
                ENV_FILE="$(cd -- "$(dirname -- "$2")" && pwd)/$(basename -- "$2")"
                shift 2
                ;;
            --no-build)
                no_build=1
                shift
                ;;
            -* )
                fail "未知选项：$1（使用 -h 查看帮助）"
                ;;
            *)
                if [[ -z "${command}" ]]; then
                    command="$1"
                else
                    command_args+=("$1")
                fi
                shift
                ;;
        esac
    done

    [[ -n "${command}" ]] || { usage; return 0; }
    [[ "${command}" == help ]] && { usage; return 0; }

    require_command docker
    check_environment

    case "${command}" in
        up|deploy)
            if ((no_build)); then
                compose up -d
            else
                compose up -d --build
            fi
            ;;
        down|stop)
            compose down
            ;;
        recreate)
            compose up -d --build --force-recreate
            ;;
        restart)
            compose restart "${command_args[@]}"
            ;;
        logs)
            compose logs -f "${command_args[@]}"
            ;;
        ps)
            compose ps
            ;;
        migrate)
            compose run --rm api alembic upgrade head
            ;;
        destroy-data)
            confirm_destroy
            compose down --volumes --remove-orphans
            ;;
        *)
            fail "未知命令：${command}（使用 -h 查看帮助）"
            ;;
    esac
}

main "$@"
