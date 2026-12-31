import AppTrackingTransparency
import FacebookCore
import UIKit

/// Instagram・Facebook の広告からのインストールを数える（Meta SDK）。手順と決まりは docs/meta_sdk.md。
///
/// - はじめて開いたとき、iOS の「追跡を許可しますか」を 1 回だけ出し、答えが出てから SDK を動かす
///   （先に動かすと、許可した人のインストールも広告 ID なしで送られてしまう）
/// - 送るのは SDK が自動で送るもの（インストール・起動など）だけ。遊んだ内容は送らない
/// - アプリ ID かクライアントトークンが空のビルド（手元・PR の確認）では、ダイアログも通信も出さない
enum AdMeasurement {
    private static var started = false
    private static var asking = false

    private static var isConfigured: Bool {
        ["FacebookAppID", "FacebookClientToken"].allSatisfy { key in
            let value = Bundle.main.object(forInfoDictionaryKey: key) as? String ?? ""
            return !value.trimmingCharacters(in: .whitespaces).isEmpty
        }
    }

    /// 画面が前に出るたびに呼ぶ（SceneDelegate）。動かすのは 1 回だけ。
    static func sceneDidBecomeActive() {
        guard isConfigured, !started, !asking else { return }
        guard ATTrackingManager.trackingAuthorizationStatus == .notDetermined else {
            start()
            return
        }
        asking = true
        // 前に出た直後は、iOS がダイアログを出さないことがあるので、少し待つ
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
            guard UIApplication.shared.applicationState == .active else {
                asking = false  // 裏に回った: 次に前へ出たときに聞く
                return
            }
            ATTrackingManager.requestTrackingAuthorization { status in
                DispatchQueue.main.async {
                    asking = false
                    if status != .notDetermined {  // 出せなかったときは、次に前へ出たときに聞く
                        start()
                    }
                }
            }
        }
    }

    private static func start() {
        guard !started else { return }
        started = true
        ApplicationDelegate.shared.initializeSDK()
    }
}
