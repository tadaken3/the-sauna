# store/ — App Store に出すための文と設定

- `metadata/ja/*.txt` … ストアの文（1 ファイル 1 項目）
- `app.json` … カテゴリ・著作権・審査の連絡先、年齢制限とプライバシーの答えの覚え書き
- `screenshots/iphone69/`（6.9 インチ）・`iphone65/`（6.5 インチ）・`iphone63/`（6.3 インチ）・`ipad13/` … ストア用のスクリーンショット（`tools/make_store_shots.py` で作り直す。numpy と Pillow が要る）
- `previews/iphone63.mp4` … App Store のプレビュー動画（iPhone 6.1 / 6.3 インチの枠。1920×886・29 秒）。`PREVIEW=1` をつけた `tools/make_pv.py` で作り直す（ffmpeg が要る）
- `screenshots/iphone*/10.png`・`11.png` … 熱波師のミニゲーム「もう一杯！」（10 は 1 枚で大きく、11 は遊び方の 2 つ並び）。ストアに載せられるのは 10 枚までなので、11 も使うときは、ほかの 1 枚と入れかえる。`tools/make_store_shots.py iphone onemore`（`iphone65`・`iphone63` も）で作り直す
- `previews/onemore.mp4` … 「もう一杯！」のプレビュー動画（1920×886・21 秒・音つき）。`tools/make_onemore_preview.py` で作り直す
- `creative/header.png`・`creative/search.png` … 商品ページのヘッダーと、検索結果用の画像（`tools/make_store_shots.py art` で作り直す）
- `previews/the_sauna.gif` … 紹介の GIF（Pyxel のギャラリー用。640×288・29 秒・15 コマ/秒・約 1.5 MB）。`tools/make_pv.py` の出力を .gif にして作り直す

たしかめる: `python3 tools/asc_metadata.py check`
くわしい手順と、公開の前に決めること: `docs/ios_release.md`
