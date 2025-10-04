#!/bin/bash
# 风险客户查询平台自动部署脚本

# 设置应用目录路径
APP_DIR="/home/ubuntu/code/515"
# PM2 服务名称
SERVICE_NAME="risk-app"
# 虚拟环境路径
VENV_DIR="$APP_DIR/venv"

# 输出彩色文本函数
print_green() {
    echo -e "\033[32m$1\033[0m"
}

print_yellow() {
    echo -e "\033[33m$1\033[0m"
}

print_red() {
    echo -e "\033[31m$1\033[0m"
}

# 部署开始
print_green "==== 开始部署风险客户查询平台 ===="
print_yellow "$(date)"

# 进入应用目录
print_yellow "正在进入应用目录..."
cd $APP_DIR || {
    print_red "进入应用目录失败，请检查路径: $APP_DIR"
    exit 1
}
print_green "成功进入应用目录: $APP_DIR"

# 激活虚拟环境
print_yellow "正在激活虚拟环境..."
source $VENV_DIR/bin/activate || {
    print_red "激活虚拟环境失败，请检查路径: $VENV_DIR"
    exit 1
}
print_green "虚拟环境已激活"

# 更新依赖
print_yellow "正在更新Python依赖..."
pip install -r requirements.txt || {
    print_yellow "警告: 依赖安装可能有问题，继续部署..."
}
print_green "依赖更新完成"

# 重启 PM2 服务
print_yellow "正在重启PM2服务: $SERVICE_NAME..."
pm2 restart $SERVICE_NAME || {
    print_yellow "PM2服务重启失败，尝试重新创建服务..."
    pm2 delete $SERVICE_NAME 2>/dev/null || true
    
    # 使用 PM2 启动 Flask 应用（在生产环境中）
    pm2 start app.py --name $SERVICE_NAME --interpreter $VENV_DIR/bin/python || {
        print_red "PM2服务创建失败，尝试最后一次修复..."
        # 如果启动失败，尝试直接使用 python 命令
        pm2 start --name $SERVICE_NAME --interpreter $VENV_DIR/bin/python -- app.py || {
            print_red "PM2服务创建彻底失败，请手动检查问题"
            exit 1
        }
    }
}
print_green "PM2服务已重启"

# 保存PM2配置
print_yellow "正在保存PM2配置..."
pm2 save
print_green "PM2配置已保存"

# 检查应用是否可访问
print_yellow "检查应用是否可访问..."
sleep 5 # 等待应用完全启动
STATUS_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000)
if [ "$STATUS_CODE" = "200" ]; then
    print_green "应用成功启动并可访问!"
else
    print_yellow "警告: 应用可能未正常响应 (HTTP状态码: $STATUS_CODE)，请手动检查"
fi

# 显示PM2服务状态
print_yellow "当前PM2服务状态:"
pm2 status $SERVICE_NAME

print_green "==== 部署完成 ===="
print_yellow "请访问 http://212.64.81.159:5000 查看应用"
print_green "如需帮助，请联系微信: bebe071"

# 退出虚拟环境
deactivate 