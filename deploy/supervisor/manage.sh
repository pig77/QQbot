#!/bin/bash
# ============================================================
# QQbot Supervisor 管理脚本
# 用法：
#   bash manage.sh start       启动
#   bash manage.sh stop        停止
#   bash manage.sh restart     重启
#   bash manage.sh status      查看状态
#   bash manage.sh logs        实时日志（Ctrl+C 退出）
#   bash manage.sh tail 100    最近 100 行日志
#   bash manage.sh reload      重载配置（修改 qqbot.ini 后）
# ============================================================

set -e

CMD=${1:-status}
ARG=${2:-}

case "$CMD" in
    start)
        echo "[*] 启动 QQbot..."
        sudo supervisorctl start qqbot
        sleep 2
        sudo supervisorctl status qqbot
        ;;
    stop)
        echo "[*] 停止 QQbot..."
        sudo supervisorctl stop qqbot
        sleep 2
        sudo supervisorctl status qqbot
        ;;
    restart)
        echo "[*] 重启 QQbot..."
        sudo supervisorctl restart qqbot
        sleep 2
        sudo supervisorctl status qqbot
        ;;
    status)
        sudo supervisorctl status qqbot
        ;;
    logs|tail)
        if [ -n "$ARG" ]; then
            sudo supervisorctl tail -"$ARG" qqbot
        else
            echo "[*] 实时日志（Ctrl+C 退出）..."
            sudo supervisorctl tail -f qqbot
        fi
        ;;
    reload)
        echo "[*] 重载 Supervisor 配置..."
        sudo supervisorctl reread
        sudo supervisorctl update
        echo "[*] 完成"
        ;;
    *)
        echo "用法: bash manage.sh {start|stop|restart|status|logs|tail N|reload}"
        echo ""
        echo "  start     启动 QQbot"
        echo "  stop      停止 QQbot"
        echo "  restart   重启 QQbot"
        echo "  status    查看运行状态"
        echo "  logs      实时日志"
        echo "  tail 100  最近 100 行日志"
        echo "  reload    重载配置"
        ;;
esac
