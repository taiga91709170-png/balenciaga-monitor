#!/bin/bash
# ============================================================
# Balenciaga Hard Crocs Monitor — GitHub 全自動セットアップ
# このファイルをダブルクリックするだけで全部完了します
# ============================================================

DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_NAME="balenciaga-monitor"
DISCORD_WEBHOOK="https://discord.com/api/webhooks/1507348017852715130/ua48--4GD6ofJn5zOlIBHd0J8cUMBKpMML5eRMXteWWR5-GvAJvMUqj9ABSaZzG-PkAo"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  👟 Balenciaga Hard Crocs Monitor — GitHub セットアップ"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ── Step 1: Homebrewのインストール確認 ──────────────────────────
echo "📦 Step 1/5: Homebrew を確認中..."
if ! command -v brew &>/dev/null; then
    echo "  Homebrew が見つかりません。インストール中..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    # Apple Silicon Mac の場合パスを追加
    if [ -f /opt/homebrew/bin/brew ]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
    fi
    echo "  ✅ Homebrew インストール完了"
else
    echo "  ✅ Homebrew: OK"
fi

# ── Step 2: GitHub CLI のインストール ────────────────────────────
echo ""
echo "📦 Step 2/5: GitHub CLI (gh) を確認中..."
if ! command -v gh &>/dev/null; then
    echo "  GitHub CLI が見つかりません。インストール中..."
    brew install gh
    echo "  ✅ GitHub CLI インストール完了"
else
    echo "  ✅ GitHub CLI: $(gh --version | head -1)"
fi

# ── Step 3: GitHubにログイン ─────────────────────────────────────
echo ""
echo "🔑 Step 3/5: GitHub にログイン..."
echo "  ブラウザが開くのでログインしてください"
echo "  （すでにログイン済みの場合はスキップされます）"
echo ""
if ! gh auth status &>/dev/null; then
    gh auth login --web --git-protocol https
else
    GH_USER=$(gh api user --jq .login 2>/dev/null)
    echo "  ✅ ログイン済み: @${GH_USER}"
fi

# ── Step 4: GitHubリポジトリ作成 & ファイルをpush ───────────────
echo ""
echo "🚀 Step 4/5: GitHubリポジトリを作成してファイルをアップロード中..."
cd "$DIR"

# すでにリポジトリが存在する場合の確認
GH_USER=$(gh api user --jq .login)
REPO_EXISTS=$(gh repo view "$GH_USER/$REPO_NAME" &>/dev/null && echo "yes" || echo "no")

if [ "$REPO_EXISTS" = "yes" ]; then
    echo "  ⚠️  リポジトリ '$REPO_NAME' はすでに存在します。上書きします..."
    REPO_URL="https://github.com/$GH_USER/$REPO_NAME"
else
    echo "  リポジトリ '$REPO_NAME' を作成中..."
fi

# git初期化 & コミット
if [ ! -d "$DIR/.git" ]; then
    git init -b main
fi

git config user.name  "Hard Crocs Bot"
git config user.email "taiga.91709170@gmail.com"

# .gitignoreを作成（__pycache__等を除外）
cat > "$DIR/.gitignore" << 'EOF'
__pycache__/
*.pyc
*.pyo
.DS_Store
*.log
EOF

git add -A
git diff --staged --quiet || git commit -m "🚀 Initial setup: Balenciaga Hard Crocs Monitor"

# リポジトリ作成 & push
if [ "$REPO_EXISTS" = "yes" ]; then
    git remote remove origin 2>/dev/null || true
    git remote add origin "https://github.com/$GH_USER/$REPO_NAME.git"
    git push --force origin main
else
    gh repo create "$REPO_NAME" --public --source=. --remote=origin --push
fi

REPO_URL="https://github.com/$GH_USER/$REPO_NAME"
echo "  ✅ リポジトリ: $REPO_URL"

# ── Step 5: Discord Webhook URLをSecretに登録 ───────────────────
echo ""
echo "🔐 Step 5/5: Discord Webhook URLをSecretに登録中..."
echo "$DISCORD_WEBHOOK" | gh secret set DISCORD_WEBHOOK_URL --repo "$GH_USER/$REPO_NAME"
echo "  ✅ Secret 'DISCORD_WEBHOOK_URL' を登録しました"

# ── 手動で初回実行 ───────────────────────────────────────────────
echo ""
echo "▶️  GitHub Actions を手動で初回起動中..."
gh workflow run monitor.yml --repo "$GH_USER/$REPO_NAME"
echo "  ✅ ワークフローを起動しました！"

# ── 完了 ─────────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🎉 セットアップ完了！"
echo ""
echo "  ✅ MacがオフでもDiscordに通知が届きます"
echo "  ✅ 5分ごとに8サイトを自動チェック"
echo "  ✅ GitHub Actions がクラウドで24時間動き続けます"
echo ""
echo "  📊 実行状況の確認:"
echo "  $REPO_URL/actions"
echo ""
echo "  ⚠️  初回通知まで最大5分ほどかかります"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ブラウザでActionsページを開く
open "$REPO_URL/actions"

read -p "Enterキーで閉じる..."
