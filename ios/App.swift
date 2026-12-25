import SafariServices
import SwiftUI
import WebKit

// Unofficial modified version of Save Garage. GPL-3.0, see LICENSE and NOTICE.
@main struct GarageApp: App {
    @State private var url: URL?
    var body: some Scene {
        WindowGroup {
            VStack(spacing: 4) {
                if let url { Web(url: url) } else { ProgressView("Starting…").frame(maxHeight: .infinity) }
                Text("Unofficial modified version. [Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)](https://github.com/NotHGM/save-garage)")
                    .font(.caption2).multilineTextAlignment(.center)
            }
            .task { url = await Engine.start() }
        }
    }
}

enum Engine {
    static func start() async -> URL {
        await MainActor.run { UIApplication.shared.isIdleTimerDisabled = true }
        let token = UUID().uuidString.replacingOccurrences(of: "-", with: "")
        let data = URL.documentsDirectory.appending(path: "data").path
        setenv("SAVEGARAGE_TOKEN", token, 1)
        setenv("SAVEGARAGE_DATA", data, 1)
        let res = Bundle.main.resourcePath!
        let thread = Thread { _ = sg_run_python(res + "/python", res + "/app/boot.py") }
        thread.stackSize = 8 << 20
        thread.start()
        let url = URL(string: "http://127.0.0.1:7283/?sg_token=\(token)")!
        while (try? await URLSession.shared.data(from: url)) == nil {
            try? await Task.sleep(for: .milliseconds(500))
        }
        return url
    }
}

struct Web: UIViewRepresentable {
    let url: URL
    func makeCoordinator() -> Links { Links() }
    func makeUIView(context: Context) -> WKWebView {
        let view = WKWebView()
        view.uiDelegate = context.coordinator
        view.navigationDelegate = context.coordinator
        view.load(URLRequest(url: url))
        return view
    }
    func updateUIView(_ view: WKWebView, context: Context) {}
}

// Outside links open in an in-app Safari sheet, so the engine isn't suspended.
final class Links: NSObject, WKUIDelegate, WKNavigationDelegate {
    private func open(_ url: URL, from view: WKWebView) {
        guard ["http", "https"].contains(url.scheme ?? "") else { return }
        var top = view.window?.rootViewController
        while let next = top?.presentedViewController { top = next }
        top?.present(SFSafariViewController(url: url), animated: true)
    }
    func webView(_ view: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url { open(url, from: view) }
        return nil
    }
    func webView(_ view: WKWebView, decidePolicyFor action: WKNavigationAction) async -> WKNavigationActionPolicy {
        guard action.navigationType == .linkActivated, let url = action.request.url,
              url.host != "127.0.0.1", ["http", "https"].contains(url.scheme ?? "") else { return .allow }
        open(url, from: view)
        return .cancel
    }
    func webView(_ view: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo) async {}
    func webView(_ view: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo) async -> Bool {
        await withCheckedContinuation { done in
            let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Cancel", style: .cancel) { _ in done.resume(returning: false) })
            alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in done.resume(returning: true) })
            var top = view.window?.rootViewController
            while let next = top?.presentedViewController { top = next }
            if let top { top.present(alert, animated: true) } else { done.resume(returning: false) }
        }
    }
}
