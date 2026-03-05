# 🚀 GitHub上传指南

## 方法一：手动创建GitHub仓库（推荐）

### 步骤1：在GitHub上创建仓库

1. 访问 https://github.com/new
2. 填写仓库信息：
   - **Repository name**: `intelligent-backtest-system`
   - **Description**: `🎯 智能标的回测系统 - 支持自然语言输入、自定义策略、多种技术指标的金融交易策略回测系统`
   - **可见性**: 选择 Public（公开）或 Private（私有）
   - **重要**: ❌ 不要勾选以下选项：
     - Add a README file
     - Add .gitignore
     - Choose a license
   
3. 点击 "Create repository"

### 步骤2：推送代码到GitHub

创建仓库后，GitHub会显示推送命令。您可以直接复制以下命令（请替换`YOUR_USERNAME`为您的GitHub用户名）：

```bash
# 添加远程仓库
git remote add origin https://github.com/YOUR_USERNAME/intelligent-backtest-system.git

# 重命名分支为main
git branch -M main

# 推送到GitHub
git push -u origin main
```

## 方法二：使用GitHub CLI（如果已安装）

如果您安装了GitHub CLI (`gh`)，可以使用以下命令：

```bash
# 创建GitHub仓库并推送
gh repo create intelligent-backtest-system --public --source=. --remote=origin --push

# 或者创建私有仓库
gh repo create intelligent-backtest-system --private --source=. --remote=origin --push
```

## 方法三：使用SSH（推荐用于长期使用）

### 1. 生成SSH密钥（如果还没有）

```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

### 2. 添加SSH密钥到GitHub

1. 复制公钥内容：
   ```bash
   cat ~/.ssh/id_ed25519.pub
   ```

2. 访问 https://github.com/settings/keys
3. 点击 "New SSH key"
4. 粘贴公钥内容并保存

### 3. 使用SSH URL推送

```bash
git remote add origin git@github.com:YOUR_USERNAME/intelligent-backtest-system.git
git branch -M main
git push -u origin main
```

## 📋 当前仓库状态

✅ Git仓库已初始化
✅ 所有文件已提交（86个文件，44012行代码）
✅ README.md已创建
✅ .gitignore已配置

## 🎯 推荐的仓库名称

- `intelligent-backtest-system` （推荐）
- `backtrace`
- `smart-backtest`
- `trading-strategy-backtester`

## 📝 仓库描述建议

```
🎯 智能标的回测系统 - 支持自然语言输入、自定义策略、多种技术指标的金融交易策略回测系统

✨ 特性：
- 自然语言解析
- 7种内置策略
- 自定义策略配置
- 交易成本模拟
- 现代化UI设计

🚀 技术栈：
- Flask + Python
- Tailwind CSS
- Chart.js
```

## 🔗 有用的链接

- 创建新仓库: https://github.com/new
- SSH密钥设置: https://github.com/settings/keys
- 个人访问令牌: https://github.com/settings/tokens

## ⚠️ 注意事项

1. 如果推送时需要认证，请使用：
   - GitHub用户名和密码（不推荐，已弃用）
   - 个人访问令牌（推荐）：https://github.com/settings/tokens
   - SSH密钥（最推荐）

2. 如果遇到权限错误，请确保：
   - 您已登录GitHub账号
   - 仓库不存在同名冲突
   - 您有创建仓库的权限

3. 推送完成后，您的项目将在以下地址可见：
   ```
   https://github.com/YOUR_USERNAME/intelligent-backtest-system
   ```

---

**需要帮助？** 如果遇到任何问题，请查看GitHub文档或联系支持。
