#!/usr/bin/env bash
set -e  # エラーが出たら停止


VENV_DIR=".venv"

echo "=== 仮想環境構築を開始 ==="

# Python3 / venv チェック
if ! command -v python3 >/dev/null 2>&1; then
  echo "❌ python3 が見つかりません。sudo apt install -y python3 を実行してください。"
  exit 1
fi
if ! python3 -c "import venv" >/dev/null 2>&1; then
  echo "❌ venv モジュールが有効でありません。sudo apt install -y python3-venv を実行してください。"
  exit 1
fi

# 仮想環境作成
if [ ! -d "$VENV_DIR" ]; then
  echo "📦 仮想環境を作成中: $VENV_DIR"
  python3 -m venv "$VENV_DIR"
else
  echo "✅ 仮想環境は既に存在します。"
fi

# 有効化
source "$VENV_DIR/bin/activate"

# pipアップデート
python -m pip install --upgrade pip

# requirements.txt があればインストール
if [ -f requirements.txt ]; then
  echo "📥 requirements.txt からパッケージをインストール..."
  pip install -r requirements.txt
else
  echo "⚠ requirements.txt が見つかりません。"
fi

echo "✅ 仮想環境構築が完了しました。"
echo "次回以降は以下で有効化できます："
echo "source .venv/bin/activate"
