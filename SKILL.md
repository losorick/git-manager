# Git Skill

用于管理 Git 仓库的创建、提交和推送。

## 功能

- 检查并创建 Git 仓库（使用 gh 工具）
- Git 提交
- Git 推送（SSH 协议）
- 记录操作历史到数据库

## 使用方法

### 创建仓库并推送

```bash
python scripts/git_manager.py init --path "/path/to/project" --repo-name "my-repo"
```

### 提交并推送

```bash
python scripts/git_manager.py commit --path "/path/to/project" --message "更新说明"
```

### 完整流程

```bash
python scripts/git_manager.py workflow --path "/path/to/project" --message "更新说明"
```

## 数据库

操作历史保存在：`~/.openclaw/workspace/imessage_history.db`

## 提示词

当用户想要：
- 初始化 git 仓库
- 提交代码
- 推送到 GitHub

使用此 skill。
