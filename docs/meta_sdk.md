# Instagram・Facebook の広告の計測（Meta SDK）

広告を見てインストールした人の数を、Meta の広告マネージャで見るためのしくみ。Facebook SDK for iOS 19.1.0 の `FacebookCore` だけを使う（ログインやシェアの部品は入れていない）。

**値を登録するまでは動かない。** アプリ ID とクライアントトークンが空のビルドでは、許可のダイアログも通信も出ない。

## 1. Meta 側の準備

画面の名前は変わることがある。

1. [Meta for Developers](https://developers.facebook.com/apps/) のアプリの設定で、iOS のプラットフォームを足し、バンドル ID `tadaken3.saunainc` と App Store のアプリの番号を入れる
2. 広告に使う広告アカウントを、そのアプリに結びつける
3. 「アプリ ID」と「クライアントトークン」（詳細設定にある）を控える。**app secret は使わない。どこにも登録しない**

## 2. GitHub に登録する

リポジトリの Settings → Secrets and variables → Actions で:

| 名前 | タブ | 値 |
|---|---|---|
| `META_APP_ID` | Variables | アプリ ID（数字だけ） |
| `META_CLIENT_TOKEN` | Secrets | クライアントトークン |

片方だけだと配信のビルドは止まる。両方ないと、警告を出して計測なしでビルドする。
どちらもアプリの中に入る値で、秘密ではない（トークンを Secrets に置くのは、ログに出さないため）。

登録したあとは、`develop`（TestFlight）と `main`（App Store）のどちらのビルドでも動く。

## 3. App Store に出す前に

計測の入ったビルドを審査に出す前に、必ずそろえる。

- [ ] `https://the-sauna.app/privacy` を `docs/privacy_policy.md` の新しい文に書きかえる（このリポジトリからは更新されない）
- [ ] App Store Connect の「App のプライバシー」を「データを収集しない」から変える。答えは `store/app.json` の `privacy`
- [ ] 審査のメモを `store/app.json` の `review.notes` に合わせる
- [ ] `MARKETING_VERSION` と「このバージョンの新機能」を、出す版に合わせる

## 4. 動いているかを確かめる（TestFlight）

1. TestFlight で入れて開く。約 1 秒で「追跡を許可しますか」が出る（iPhone の設定で、アプリからの要求を許可していないと出ない）
2. 許可・不許可のどちらでも、ゲームがふつうに始まる
3. Meta のイベントマネージャで、アプリのイベントに「アプリのインストール」と「アプリの起動」が出る（しばらくかかることがある）
4. もう一度開いて、ダイアログが出ないことを見る

## 知っておくこと

- 数えるのは、**計測の入った版をはじめて開いたとき**。前から遊んでいる人も、更新して開くとインストールとして 1 回送られる。出した直後のイベントの数は、新しい人の数より多くなる
- 許可しなかった人は広告 ID が送られないので、広告マネージャの数字は実際より少なかったり、推計だったりする
- App Store Connect のダウンロード数とは、数え方がちがうので合わない
- 300 円の売り上げは、SDK からは送られない（App Store での購入はアプリの外で起きるため）

## つくり

| 場所 | 中身 |
|---|---|
| `ios/App/App/AdMeasurement.swift` | 許可を聞いて、答えが出てから SDK を動かす |
| `ios/App/App/Info.plist` | 許可のダイアログの文、アプリ ID（`$(META_APP_ID)`）、SDK の設定 |
| `ios/App/App/PrivacyInfo.xcprivacy` | プライバシーの申告（トラッキングあり） |
| `ios/App/App.xcodeproj` | SDK の版（19.1.0 に固定） |

- SDK の 18.1.0～19.0.1 には、App Store から更新したあとに iOS 17・18 で起動しなくなることがある不具合があった（19.1.0 で直った）。その版には戻さない
- 版を上げるときは、`tools/make_licenses.py` の版の番号も直す。新しく自動で送るものが増えていないか、SDK の CHANGELOG を見る
