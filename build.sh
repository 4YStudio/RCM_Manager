#!/bin/bash

# 定义程序名称
APP_NAME="KDE-Menu-Manager"

echo "开始打包程序: $APP_NAME ..."

# 清理旧的构建目录
rm -rf build dist

# 执行 PyInstaller
# --onefile: 打包成单个可执行文件
# --windowed: 运行时不显示终端窗口
# --clean: 打包前清理缓存
# --name: 指定输出文件名
# --collect-all PyQt6: 确保所有 PyQt6 插件和库被正确提取
python3 -m PyInstaller \
    --onefile \
    --windowed \
    --clean \
    --name "$APP_NAME" \
    --collect-all PyQt6 \
    main.py

# 检查打包是否成功
if [ -f "dist/$APP_NAME" ]; then
    echo "========================================"
    echo "打包成功！"
    echo "可执行文件位置: $(pwd)/dist/$APP_NAME"
    echo "你可以将其复制到 /usr/local/bin 或直接双击运行。"
    echo "========================================"
    
    # 赋予执行权限
    chmod +x dist/$APP_NAME
else
    echo "打包失败，请检查错误日志。"
fi