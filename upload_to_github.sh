#!/bin/bash

# 智能标的回测系统 - GitHub上传脚本
# 使用方法: ./upload_to_github.sh

echo "🚀 智能标的回测系统 - GitHub上传脚本"
echo "========================================"

# 检查是否已经在Git仓库中
if [ ! -d .git ]; then
    echo "❌ 错误：当前目录不是Git仓库"
    exit 1
fi

# 检查是否有未提交的更改
if ! git diff-index --quiet HEAD --; then
    echo "⚠️  检测到未提交的更改，正在提交..."
    git add .
    git commit -m "更新项目文件"
fi

echo ""
echo "📋 请按照以下步骤操作："
echo ""
echo "步骤1: 在GitHub上创建仓库"
echo "  1. 访问: https://github.com/new"
echo "  2. 仓库名称: intelligent-backtest-system"
echo "  3. 描述: 🎯 智能标的回测系统"
echo "  4. 选择 Public 或 Private"
echo "  5. ❌ 不要勾选任何初始化选项"
echo "  6. 点击 'Create repository'"
echo ""

read -p "✅ 已创建GitHub仓库？(y/n): " created

if [ "$created" != "y" ]; then
    echo "❌ 请先创建GitHub仓库"
    exit 1
fi

echo ""
read -p "📝 请输入您的GitHub用户名: " username

if [ -z "$username" ]; then
    echo "❌ 用户名不能为空"
    exit 1
fi

# 设置远程仓库
echo ""
echo "🔗 正在配置远程仓库..."
git remote remove origin 2>/dev/null
git remote add origin "https://github.com/$username/intelligent-backtest-system.git"

# 重命名分支为main
echo "📦 正在重命名分支为main..."
git branch -M main

# 推送到GitHub
echo ""
echo "🚀 正在推送到GitHub..."
echo "⚠️  如果需要认证，请使用您的GitHub用户名和个人访问令牌"
echo "   个人访问令牌创建地址: https://github.com/settings/tokens"
echo ""

if git push -u origin main; then
    echo ""
    echo "✅ 成功推送到GitHub！"
    echo ""
    echo "🎉 您的项目现在可以在以下地址访问："
    echo "   https://github.com/$username/intelligent-backtest-system"
    echo ""
    echo "📊 项目统计："
    echo "   - 文件数: $(git ls-files | wc -l)"
    echo "   - 提交数: $(git rev-list --count HEAD)"
    echo "   - 代码行数: $(git ls-files | xargs wc -l 2>/dev/null | tail -1 | awk '{print $1}')"
else
    echo ""
    echo "❌ 推送失败"
    echo ""
    echo "可能的原因："
    echo "  1. 需要认证 - 请使用个人访问令牌"
    echo "     创建地址: https://github.com/settings/tokens"
    echo "  2. 仓库已存在 - 请检查仓库名称"
    echo "  3. 网络问题 - 请检查网络连接"
    echo ""
    echo "💡 提示：推送时输入密码时，请使用个人访问令牌而不是GitHub密码"
fi
