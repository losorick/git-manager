#!/usr/bin/env python3
"""
Git Manager Tool

功能：
- 创建 Git 仓库（使用 gh 工具）
- Git 提交
- Git 推送（SSH 协议）
- 记录操作历史到数据库
"""

import os
import sys
import sqlite3
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

# 配置
DB_FILE = Path.home() / ".openclaw" / "workspace" / "imessage_history.db"


def init_db():
    """初始化数据库"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS git_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_name TEXT,
            operation TEXT,
            status TEXT,
            message TEXT,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"✅ 数据库初始化完成: {DB_FILE}")


def log_operation(repo_name: str, operation: str, status: str, message: str = ""):
    """记录操作历史"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO git_history (repo_name, operation, status, message) VALUES (?, ?, ?, ?)",
        (repo_name, operation, status, message)
    )
    
    conn.commit()
    conn.close()


def run_git(cwd: str, *args) -> tuple:
    """执行 git 命令"""
    try:
        result = subprocess.run(
            ["git"] + list(args),
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def check_git_repo(path: str) -> bool:
    """检查是否是 git 仓库"""
    return os.path.exists(os.path.join(path, ".git"))


def create_repo_with_gh(repo_name: str, description: str = "", private: bool = False) -> bool:
    """使用 gh 工具创建仓库"""
    print(f"\n📦 创建仓库: {repo_name}")
    
    try:
        # 使用 gh 创建仓库
        visibility = "--private" if private else "--public"
        desc_arg = f'--description "{description}"' if description else ""
        
        cmd = f'gh repo create {repo_name} {visibility} {desc_arg}'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print(f"✅ 仓库创建成功: {result.stdout.strip()}")
            log_operation(repo_name, "create", "success")
            return True
        else:
            print(f"❌ 创建失败: {result.stderr[:200]}")
            log_operation(repo_name, "create", "failed", result.stderr[:200])
            return False
    except Exception as e:
        print(f"❌ 异常: {e}")
        log_operation(repo_name, "create", "error", str(e))
        return False


def init_git_repo(path: str, remote_url: str = None) -> bool:
    """初始化 git 仓库"""
    print(f"\n📂 初始化 git 仓库: {path}")
    
    if not os.path.exists(path):
        print(f"❌ 路径不存在: {path}")
        return False
    
    # git init
    success, _, _ = run_git(path, "init")
    if not success:
        print("❌ git init 失败")
        return False
    
    # 添加 remote
    if remote_url:
        # 检查是否已有 remote
        result = subprocess.run(
            ["git", "remote", "-v"],
            cwd=path,
            capture_output=True,
            text=True
        )
        if "origin" not in result.stdout:
            subprocess.run(
                ["git", "remote", "add", "origin", remote_url],
                cwd=path,
                capture_output=True,
                text=True
            )
            print(f"✅ 添加 remote: {remote_url}")
    
    print("✅ Git 仓库初始化完成")
    return True


def commit(path: str, message: str) -> bool:
    """Git 提交"""
    print(f"\n📦 提交: {path}")
    
    # git add
    success, _, _ = run_git(path, "add", "-A")
    if not success:
        print("❌ git add 失败")
        return False
    
    # git commit
    success, stdout, stderr = run_git(path, "commit", "-m", message)
    if not success:
        print(f"❌ git commit 失败: {stderr[:200]}")
        return False
    
    print("✅ 提交成功")
    return True


def push(path: str, branch: str = "main") -> bool:
    """Git 推送"""
    print(f"\n🚀 推送: {path} -> {branch}")
    
    success, stdout, stderr = run_git(path, "push", "-u", "origin", branch)
    
    if success:
        print("✅ 推送成功")
        return True
    else:
        print(f"❌ 推送失败: {stderr[:200]}")
        return False


def get_repo_name(path: str) -> str:
    """获取仓库名称"""
    return Path(path).name


def workflow(path: str, message: str, repo_name: str = None, description: str = "", create_if_not_exists: bool = True) -> bool:
    """完整工作流程"""
    path = os.path.expanduser(path)
    name = repo_name or get_repo_name(path)
    
    print(f"\n🔧 Git 工作流程: {name}")
    
    # 1. 检查是否是 git 仓库
    if not check_git_repo(path):
        if create_if_not_exists:
            print("📦 初始化 git 仓库...")
            init_git_repo(path)
            
            # 创建 GitHub 仓库
            print("📦 创建 GitHub 仓库...")
            if create_repo_with_gh(name, description):
                remote_url = f"git@github.com:losorick/{name}.git"
                init_git_repo(path, remote_url)
        else:
            print("❌ 不是 git 仓库")
            log_operation(name, "workflow", "failed", "Not a git repository")
            return False
    
    # 2. 提交
    if not commit(path, message):
        log_operation(name, "workflow", "failed", "Commit failed")
        return False
    
    # 3. 推送
    if not push(path):
        log_operation(name, "workflow", "failed", "Push failed")
        return False
    
    log_operation(name, "workflow", "success", message)
    print(f"\n✅ 完成！仓库: {name}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Git Manager Tool")
    parser.add_argument("command", choices=["init", "commit", "push", "workflow", "status", "history"],
                        help="命令: init=初始化, commit=提交, push=推送, workflow=完整流程, status=状态, history=历史")
    
    parser.add_argument("--path", "-p", required=True, help="项目路径")
    parser.add_argument("--message", "-m", help="提交信息")
    parser.add_argument("--repo-name", "-r", help="仓库名称")
    parser.add_argument("--description", "-d", help="仓库描述")
    parser.add_argument("--branch", "-b", default="main", help="分支名称")
    
    args = parser.parse_args()
    
    path = os.path.expanduser(args.path)
    
    # 初始化数据库
    init_db()
    
    if args.command == "init":
        init_git_repo(path)
    
    elif args.command == "commit":
        if not args.message:
            print("❌ commit 需要 --message 参数")
            sys.exit(1)
        commit(path, args.message)
    
    elif args.command == "push":
        push(path, args.branch)
    
    elif args.command == "workflow":
        if not args.message:
            print("❌ workflow 需要 --message 参数")
            sys.exit(1)
        workflow(path, args.message, args.repo_name, args.description)
    
    elif args.command == "status":
        is_git = check_git_repo(path)
        print(f"\n📂 {path}")
        print(f"Git 仓库: {'✅ 是' if is_git else '❌ 否'}")
    
    elif args.command == "history":
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT id, repo_name, operation, status, message, created_at FROM git_history ORDER BY id DESC LIMIT 20")
        rows = cursor.fetchall()
        conn.close()
        
        print("\n📜 Git 操作历史")
        print("=" * 80)
        for row in rows:
            msg_id, repo, op, status, msg, created = row
            icon = "✅" if status == "success" else "❌"
            print(f"{icon} [{op}] {repo}: {msg[:50]}")
            print(f"   {created}")
            print("-" * 80)


if __name__ == "__main__":
    main()
