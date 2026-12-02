# rss — ニュース RSS フィード集（GitHub Pages 配信）

公式 RSS のないニュースサイトの非公式 RSS フィードを、GitHub Pages で配信するリポジトリ。
GitHub Actions が1時間に1回、各フィードを自動更新する。

リポジトリ: https://github.com/twins-tomo/rss

## フィード一覧

| フィード名 | 対象サイト | フィード URL | 生成スクリプト | 更新ワークフロー |
|---|---|---|---|---|
| GUNDAM ニュース RSS | GUNDAM Official Website | https://twins-tomo.github.io/rss/gundam_news.xml | `generate_rss.py` | Update Gundam News Feed（毎時17分） |
| TMNETWORK ニュース RSS | TMNETWORK Official | https://twins-tomo.github.io/rss/tmnetwork_news.xml | `generate_tmnetwork_rss.py` | Update TMNETWORK News Feed（毎時27分） |

## 共通の仕組み

- リポジトリ `twins-tomo/rss`（Public）で運用中
- Settings → Pages は Deploy from a branch / main / (root) で公開
- 配信が `Content-Type: application/xml` でインライン表示されることを確認済み
- 新着が無ければコミットは作られない
- リポジトリは Public が必要（無料プランの GitHub Pages の制約）
- フィードの中身は各公式サイトで公開されているニュースのタイトルとリンクのみ
- 動作確認したいときは Actions タブから各ワークフローを Run workflow で手動実行できる

## GUNDAM ニュース RSS

GUNDAM Official Website（https://gundam-official.com/news）の非公式 RSS フィード。

- フィード URL: https://twins-tomo.github.io/rss/gundam_news.xml
- セットアップ完了: 2026-11-07。RSS リーダー（Firefox の Livemarks）に登録し、表示できることを確認済み
- フィードは最新 54 件（3ページ分、約10日分）。10日以上更新が空くと、その間の記事がフィードに入らない場合がある
- 生成方法は `generate_rss.py` を参照（ニュース一覧ページの埋め込みデータから生成）

## TMNETWORK ニュース RSS

TMNETWORK Official（https://fanksintelligence.com/news）の非公式 RSS フィード。

- フィード URL: https://twins-tomo.github.io/rss/tmnetwork_news.xml
- セットアップ完了: 2026-12-02
- フィードは最新 60 件
- 生成方法は `generate_tmnetwork_rss.py` を参照（サイトマップから記事 URL を集め、タイトルと公開日時は各記事ページの埋め込みデータから取得。前回フィードに載っている記事は詳細ページを取り直さない）

## フィードの追加方法

1. 生成スクリプト `generate_<name>_rss.py` と、生成した初期フィード `<name>_news.xml` をリポジトリのルートに追加する
2. `.github/workflows/update-<name>-feed.yml` を追加する（既存のワークフローを雛形にし、実行時刻をずらす）
3. この README の「フィード一覧」に1行追加し、個別セクションを追記する
