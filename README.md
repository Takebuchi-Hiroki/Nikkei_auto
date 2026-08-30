[README.md](https://github.com/user-attachments/files/31618578/README.md)
# 日経ニュース Discord ダイジェスト bot

毎朝8時(JST)に、日経新聞(nikkei.com)の **国際・国内・経済** のトピックスをDiscordに自動投稿します。

- 経済: 5件 / 国際: 3件 / 国内: 3件（`nikkei_digest.py` の `CATEGORIES` で件数・キーワードを調整可能）
- Googleニュースの検索RSS（`site:nikkei.com`）を使って見出し・リンクを取得します
  - nikkei.comは有料会員向けJS描画が多くスクレイピングが不安定なため、この方式にしています
  - 取得するのは **見出しとリンクのみ**（本文は取得しません。有料記事でも見出しは表示されます）
  - 記事本文の要約はしていません（有料記事は本文にアクセスできないため）

## セットアップ手順（GitHub Actions版）

### 1. Discord Webhook URLを作る
1. 投稿したいDiscordチャンネルの設定 →「連携サービス」→「ウェブフック」→「新しいウェブフック」
2. 「ウェブフックURLをコピー」を押してURLを控える

### 2. GitHubリポジトリを作る
1. GitHubで新しいリポジトリを作成（Private推奨）
2. このフォルダの中身（`nikkei_digest.py` / `requirements.txt` / `.github/workflows/nikkei-digest.yml`）をそのままpush

```bash
git init
git add .
git commit -m "init: nikkei discord digest"
git branch -M main
git remote add origin <あなたのリポジトリURL>
git push -u origin main
```

### 3. Secretsを設定
リポジトリの `Settings` → `Secrets and variables` → `Actions` → `New repository secret`

| Name | Value |
|---|---|
| `DISCORD_WEBHOOK_URL` | 手順1で控えたWebhook URL |

### 4. 動作確認
1. GitHubリポジトリの `Actions` タブを開く
2. 左メニューの `Nikkei Discord Digest` を選択
3. 右側の `Run workflow` ボタンで手動実行し、Discordに投稿されるか確認

これで完了です。以降は毎日 UTC 23:00（= JST 8:00）に自動実行されます。
※ GitHub Actionsのscheduleは仕様上、数分〜1時間程度実行が遅れることがあります。時間厳守が必要な場合は少し早め（例: UTC 22:45）に設定してください。

## カスタマイズ

`nikkei_digest.py` 冒頭の `CATEGORIES` を編集すると調整できます。

```python
CATEGORIES = [
    {
        "label": "🌍 国際",
        "count": 3,                     # 件数
        "keywords": ["国際", "米国", ...],  # 検索キーワード(OR条件)
        "color": 0x3498DB,               # Discord埋め込みの色
    },
    ...
]
```

- `count` を増減 → 各カテゴリの件数変更（経済を4件にしたい、など）
- `keywords` を編集 → ヒットする記事の傾向を調整（例: 国際に「台湾」「中東」を追加）
- `FRESHNESS_WINDOW = "1d"` → 直近1日以内の記事に限定。`"2d"`などに変更可能

## ローカルでテストしたい場合

```bash
pip install -r requirements.txt
export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/xxxx/xxxx"
python nikkei_digest.py
```

## 既知の制約

- Googleニュースのキーワード検索でカテゴリ分類しているため、厳密な「日経の国際面/経済面」とは完全一致しません（多少のブレがあります）
- 同じ記事が複数カテゴリのキーワードにヒットした場合は、見出しの重複を除去して最初に出たカテゴリにのみ表示されます
- Googleニュース側の仕様変更でRSSの形式が変わった場合、スクリプトの修正が必要になることがあります
