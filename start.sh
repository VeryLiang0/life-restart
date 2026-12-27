#!/usr/bin/env sh
# 生产环境启动脚本：迁移数据库 -> 导入内容与演示数据 -> 收集静态文件 -> 启动服务
set -e

export DJANGO_DEBUG="${DJANGO_DEBUG:-0}"
export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-*}"
PORT="${PORT:-8000}"

python manage.py migrate --noinput
python manage.py seed_content
python manage.py seed_demo
python manage.py collectstatic --noinput

if python -c "import gunicorn" >/dev/null 2>&1; then
  exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT}" \
    --workers 2 \
    --threads 2 \
    --timeout 60 \
    --access-logfile -
else
  exec python manage.py runserver "0.0.0.0:${PORT}" --noreload
fi
