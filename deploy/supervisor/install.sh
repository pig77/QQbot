#!/bin/bash
# ============================================================
# QQbot Supervisor 一键部署脚本
# 用法：sudo bash install.sh
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "========================================="
echo "  QQbot Supervisor 一键部署"
echo "========================================="

# ---- 1. 检查/安装 Supervisor ----
echo ""
echo "[1/4] 配置 Supervisor..."

if ! command -v supervisorctl &> /dev/null; then
    echo "  [*] 安装 supervisor..."
    if command -v apt &> /dev/null; then
        apt update && apt install -y supervisor
    elif command -v yum &> /dev/null; then
        yum install -y supervisor
    else
        echo "  [x] 无法自动安装 supervisor，请手动安装后重试"
        exit 1
    fi
else
    echo "  [*] Supervisor 已安装"
fi

# 确保 supervisord 运行
if ! pgrep -x supervisord > /dev/null; then
    echo "  [*] 启动 supervisord..."
    supervisord -c /etc/supervisor/supervisord.conf
else
    echo "  [*] Supervisor 已在运行"
fi

# ---- 2. 安装 Python 环境 ----
echo ""
echo "[2/4] 配置 Python 环境..."

if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    echo "  [x] 未找到 Python3，请先安装 Python 3.10+"
    echo "      Ubuntu: sudo apt install python3 python3-venv python3-pip"
    exit 1
fi

$PYTHON -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" || {
    echo "  [x] Python 版本过低，需要 3.10+"
    exit 1
}
echo "  [*] Python: $($PYTHON --version)"

# 虚拟环境
VENV_DIR="$PROJECT_DIR/venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "  [*] 创建虚拟环境..."
    $PYTHON -m venv "$VENV_DIR"
fi

echo "  [*] 安装依赖..."
source "$VENV_DIR/bin/activate"
pip install --upgrade pip -q
pip install -r "$PROJECT_DIR/requirements.txt"

# ---- 3. 复制 Supervisor 配置 ----
echo ""
echo "[3/4] 部署 Supervisor 配置..."

cp "$SCRIPT_DIR/qqbot.conf" /etc/supervisor/conf.d/qqbot.ini

# 创建日志目录
mkdir -p /var/log/supervisor

# ---- 4. 创建 .env ----
echo ""
echo "[4/4] 配置环境变量..."

if [ ! -f "$SCRIPT_DIR/.env" ]; then
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    echo "  [!] 已创建 deploy/supervisor/.env，请编辑填入你的 API Key"
fi

# ---- 启动 ----
echo ""
echo "========================================="
echo "  环境准备完成！"
echo "========================================="
echo ""
echo "  加载配置并启动 QQbot:"
echo "    sudo supervisorctl reread"
echo "    sudo supervisorctl update"
echo "    sudo supervisorctl start qqbot"
echo ""
echo "  查看状态:"
echo "    sudo supervisorctl status qqbot"
echo ""
echo "  查看日志:"
echo "    sudo supervisorctl tail -f qqbot"
echo ""
echo "  [!] 别忘了编辑 deploy/supervisor/.env 填入你的 API Key！"
echo ""

# 自动 reload 并提示
read -p "是否现在启动 QQbot？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    supervisorctl reread
    supervisorctl update
    supervisorctl start qqbot
    sleep 2
    supervisorctl status qqbot
fi
