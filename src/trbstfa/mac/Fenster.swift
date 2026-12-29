// Das Fenster von TRB-STFA auf dem Mac. Es zeigt die App aus app.py und meldet, was der Bot meldet. Es rechnet nichts, handelt nicht und
// kennt keine Schlüssel. Gebaut und eingerichtet von macapp.py, die Angaben TRB… in Info.plist nennen Python und Ordner des Bots.

import AppKit
import UserNotifications
import WebKit

func angabe(_ name: String) -> String { Bundle.main.object(forInfoDictionaryKey: "TRB" + name) as? String ?? "" }

final class Fenster: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler,
                     UNUserNotificationCenterDelegate {
    private var fenster: NSWindow?
    private var seite: WKWebView!
    private var adresse = ""  // zuletzt geladen, enthält den Zugangsschlüssel des Servers
    private var geladen = false
    private var ziel: [String: String] = [:]  // wohin, sobald die Seite steht
    private var nurMelden = false
    private var fragt = false
    private var gefragt = Date.distantPast
    private var ladungen = 0

    // Start, Klick im Dock, trbstfa://…

    func applicationWillFinishLaunching(_ notification: Notification) {
        UNUserNotificationCenter.current().delegate = self
        NSApp.mainMenu = menue()
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { if self.fenster == nil && !self.nurMelden { self.zeigen([:]) } }
        Timer.scheduledTimer(withTimeInterval: 300, repeats: true) { _ in if self.fenster != nil { self.holen() } }
    }

    func application(_ application: NSApplication, open urls: [URL]) { urls.forEach(oeffnen) }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        zeigen([:])
        return true
    }

    func applicationDidBecomeActive(_ notification: Notification) {
        if fenster != nil && Date().timeIntervalSince(gefragt) > 20 { holen() }  // nach einem Update läuft ein neuer Server
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    /// Nur Orte in der App. Die Texte der Mitteilungen kommen aus dem Ordner des Bots, denn trbstfa:// kann jede Webseite aufrufen.
    private func oeffnen(_ url: URL) {
        guard url.scheme == "trbstfa" else { return }
        if url.host == "meldung" {
            nurMelden = fenster == nil
            melden()
            return
        }
        var orte: [String: String] = [:]
        let erlaubt = CharacterSet.alphanumerics.union(CharacterSet(charactersIn: "^.-"))
        for teil in URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? [] {
            if let wert = teil.value, ["area", "symbol", "t"].contains(teil.name), wert.count <= 20,
               wert.unicodeScalars.allSatisfy({ erlaubt.contains($0) }) { orte[teil.name] = wert }
        }
        zeigen(orte)
    }

    // Fenster und Seite

    private func zeigen(_ wohin: [String: String]) {
        nurMelden = false
        if !wohin.isEmpty { ziel = wohin }
        if fenster == nil { anlegen() }
        fenster?.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        holen()
    }

    private func anlegen() {
        let einstellung = WKWebViewConfiguration()
        einstellung.userContentController.add(self, name: "trbstfa")
        seite = WKWebView(frame: .zero, configuration: einstellung)
        seite.navigationDelegate = self
        seite.uiDelegate = self
        seite.underPageBackgroundColor = .windowBackgroundColor
        let neu = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1320, height: 860),
                           styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        neu.title = "TRB-STFA"
        neu.contentView = seite
        neu.minSize = NSSize(width: 420, height: 480)
        neu.isReleasedWhenClosed = false
        neu.center()
        neu.setFrameAutosaveName("Hauptfenster")
        fenster = neu
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
    }

    /// Fragt nach der Adresse des laufenden Servers. trading-bot startet ihn, wenn keiner läuft oder ein Update kam.
    private func holen() {
        if fragt { return }
        fragt = true
        gefragt = Date()
        DispatchQueue.global(qos: .userInitiated).async {
            let lauf = Process(), aus = Pipe()
            lauf.executableURL = URL(fileURLWithPath: angabe("Python"))
            lauf.arguments = ["-m", "trbstfa", "app", "--adresse"]
            lauf.environment = ProcessInfo.processInfo.environment.merging(["TRBSTFA_HOME": angabe("Ordner")]) { $1 }
            lauf.currentDirectoryURL = URL(fileURLWithPath: angabe("Daten"))
            lauf.standardOutput = aus
            lauf.standardError = aus
            var text = ""
            do {
                try lauf.run()
                text = String(data: aus.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
                lauf.waitUntilExit()
            } catch { text = error.localizedDescription }
            let zeile = text.split(separator: "\n").last.map { $0.trimmingCharacters(in: .whitespaces) } ?? ""
            DispatchQueue.main.async {
                self.fragt = false
                if zeile.hasPrefix("http://127.0.0.1:") { self.laden(zeile) } else { self.fehler(text) }
            }
        }
    }

    private func laden(_ neu: String) {
        if neu == adresse && geladen { return springen() }
        adresse = neu
        geladen = false
        ladungen += 1  // ohne Unterschied vor dem # lädt WebKit die Seite nicht neu
        let orte = ziel.map { "&\($0.key)=\($0.value.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "")" }.joined()
        if let url = URL(string: neu.replacingOccurrences(of: "/#", with: "/?n=\(ladungen)#") + orte) { seite.load(URLRequest(url: url)) }
    }

    /// Die Seite steht schon: hinspringen, ohne ein angefangenes Gespräch zu verlieren.
    private func springen() {
        guard !ziel.isEmpty else { return }
        let wohin = ziel
        seite.callAsyncJavaScript("if (!window.trbstfaZeigen) return false; window.trbstfaZeigen(ziel.area, ziel); return true;",
                                  arguments: ["ziel": wohin], in: nil, in: .page) { ergebnis in
            if case .success(let ok) = ergebnis, ok as? Bool == true { self.ziel = [:] } else { self.geladen = false; self.laden(self.adresse) }
        }
    }

    /// Die Seite erreicht ihren Server nicht mehr, etwa nach einem Update. Sie ruft dann window.webkit.messageHandlers.trbstfa.
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        if Date().timeIntervalSince(gefragt) > 5 { holen() }
    }

    private func fehler(_ text: String) {
        adresse = ""
        geladen = false
        let sicher = text.suffix(600).replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;")
        seite.loadHTMLString("""
            <meta name="color-scheme" content="light dark"><style>body{font:15px -apple-system;max-width:34em;margin:20vh auto;padding:0 2em}
            pre{white-space:pre-wrap;opacity:.7;font-size:12px}a{color:-apple-system-blue}</style>
            <h2>Die App startet gerade nicht</h2><p>Der Handel läuft davon unabhängig weiter.</p>
            <p><a href="trbstfa://zeigen">Noch einmal versuchen</a></p><pre>\(sicher)</pre>
            """, baseURL: nil)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        if !adresse.isEmpty && webView.url?.host == "127.0.0.1" { geladen = true; ziel = [:] }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        if (error as NSError).code != NSURLErrorCancelled { fehler(error.localizedDescription) }
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        geladen = false
        holen()
    }

    func webView(_ webView: WKWebView, decidePolicyFor aktion: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = aktion.request.url else { return decisionHandler(.cancel) }
        if url.host == "127.0.0.1" || url.scheme == "about" { return decisionHandler(.allow) }
        decisionHandler(.cancel)
        if url.scheme == "trbstfa" { oeffnen(url) } else { nachAussen(url) }
    }

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for aktion: WKNavigationAction,
                 windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = aktion.request.url { nachAussen(url) }
        return nil
    }

    private func nachAussen(_ url: URL) {
        if url.scheme == "https" || url.scheme == "http" { NSWorkspace.shared.open(url) }
    }

    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin, initiatedByFrame frame: WKFrameInfo,
                 type: WKMediaCaptureType, decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        decisionHandler(origin.host == "127.0.0.1" && type == .microphone ? .grant : .deny)  // macOS fragt den Anwender trotzdem selbst
    }

    // Mitteilungen

    /// Zeigt, was der Bot in data/mitteilungen abgelegt hat, und räumt es weg. In der App bleibt jede Mitteilung stehen.
    private func melden() {
        let ordner = URL(fileURLWithPath: angabe("Daten")).appendingPathComponent("mitteilungen")
        let zentrale = UNUserNotificationCenter.current()
        zentrale.requestAuthorization(options: [.alert, .sound]) { _, _ in
            let dateien = (try? FileManager.default.contentsOfDirectory(at: ordner, includingPropertiesForKeys: nil)) ?? []
            for datei in dateien.filter({ $0.pathExtension == "json" }).sorted(by: { $0.path < $1.path }) {
                if let daten = try? Data(contentsOf: datei), let m = (try? JSONSerialization.jsonObject(with: daten)) as? [String: Any] {
                    let inhalt = UNMutableNotificationContent()
                    inhalt.title = m["title"] as? String ?? "TRB-STFA"
                    inhalt.body = m["body"] as? String ?? ""
                    inhalt.userInfo = ["t": m["t"] as? String ?? ""]
                    zentrale.add(UNNotificationRequest(identifier: datei.lastPathComponent, content: inhalt, trigger: nil))
                }
                try? FileManager.default.removeItem(at: datei)
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 5) { if self.fenster == nil { NSApp.terminate(nil) } }
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler fertig: @escaping (UNNotificationPresentationOptions) -> Void) { fertig([.banner, .list]) }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler fertig: @escaping () -> Void) {
        let t = response.notification.request.content.userInfo["t"] as? String ?? ""
        DispatchQueue.main.async { self.zeigen(["area": "meldungen", "t": t]); fertig() }
    }

    // Menü: ohne „Bearbeiten“ gäbe es im Fenster kein Kopieren und Einfügen

    @objc private func neuLaden() { geladen = false; adresse = ""; holen() }

    private func menue() -> NSMenu {
        let leiste = NSMenu()
        func gruppe(_ titel: String, _ zeilen: [(String, Selector?, String)]) {
            let kopf = NSMenuItem(), unter = NSMenu(title: titel)
            for (name, was, taste) in zeilen { unter.addItem(was == nil ? .separator() : NSMenuItem(title: name, action: was, keyEquivalent: taste)) }
            kopf.submenu = unter
            leiste.addItem(kopf)
        }
        gruppe("TRB-STFA", [("Über TRB-STFA", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), ""), ("", nil, ""),
                            ("TRB-STFA ausblenden", #selector(NSApplication.hide(_:)), "h"), ("", nil, ""),
                            ("TRB-STFA beenden", #selector(NSApplication.terminate(_:)), "q")])
        gruppe("Bearbeiten", [("Widerrufen", Selector(("undo:")), "z"), ("Wiederholen", Selector(("redo:")), "Z"), ("", nil, ""),
                              ("Ausschneiden", #selector(NSText.cut(_:)), "x"), ("Kopieren", #selector(NSText.copy(_:)), "c"),
                              ("Einsetzen", #selector(NSText.paste(_:)), "v"), ("Alles auswählen", #selector(NSText.selectAll(_:)), "a")])
        gruppe("Darstellung", [("Neu laden", #selector(neuLaden), "r"), ("Vollbild", #selector(NSWindow.toggleFullScreen(_:)), "f")])
        gruppe("Fenster", [("Im Dock ablegen", #selector(NSWindow.performMiniaturize(_:)), "m"), ("Schließen", #selector(NSWindow.performClose(_:)), "w")])
        return leiste
    }
}

let app = NSApplication.shared
let fenster = Fenster()
app.delegate = fenster
app.setActivationPolicy(.regular)
app.run()
