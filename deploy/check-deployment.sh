#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY_DIR="${ROOT_DIR}/deploy"
COMPOSE_FILE="${DEPLOY_DIR}/compose.yaml"
EXAMPLE_ENV="${DEPLOY_DIR}/.env.compose.example"

fail() {
    printf '部署配置检查失败：%s\n' "$1" >&2
    exit 1
}

for file in \
    "${DEPLOY_DIR}/backend.Dockerfile" \
    "${DEPLOY_DIR}/frontend.Dockerfile" \
    "${DEPLOY_DIR}/nginx.conf" \
    "${DEPLOY_DIR}/compose.yaml" \
    "${DEPLOY_DIR}/deploy.sh" \
    "${EXAMPLE_ENV}"; do
    [[ -f "${file}" ]] || fail "缺少文件 ${file}"
done

grep -q 'VECTOR_STORE_TYPE=milvus' "${EXAMPLE_ENV}" || fail '生产环境模板未选择外部 Milvus'
grep -q 'proxy_pass http://api:7778' "${DEPLOY_DIR}/nginx.conf" || fail 'Nginx 未代理到 api:7778'
grep -q 'proxy_pass http://api:7778' "${DEPLOY_DIR}/nginx.conf" || fail 'Nginx API 代理路径缺失'
grep -q 'down --volumes' "${DEPLOY_DIR}/deploy.sh" || fail '缺少显式数据清理命令'

bash -n "${DEPLOY_DIR}/deploy.sh"

if command -v docker >/dev/null 2>&1; then
    temp_env="$(mktemp)"
    trap 'rm -f "${temp_env}"' EXIT
    cp "${EXAMPLE_ENV}" "${temp_env}"
    export COMPOSE_ENV_FILE="${temp_env}"
    services="$(docker compose --project-directory "${DEPLOY_DIR}" \
        --file "${COMPOSE_FILE}" --env-file "${temp_env}" config --services)"
    [[ "${services}" == $'api\nweb' || "${services}" == $'web\napi' ]] || \
        fail "Compose 服务必须只有 api 和 web，实际为：${services}"
else
    printf '警告：未找到 docker，跳过 Compose 渲染检查。\n' >&2
fi

printf '部署配置检查通过。\n'
