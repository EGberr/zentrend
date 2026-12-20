// Zentrend for macOS: a native window around the local interface. It starts the local server, waits for it, and stops
// the server it started when the app quits. Compiled by mac/build.sh, no Xcode project needed.
import Cocoa
import UserNotifications
import WebKit

let port = 8477
let base = URL(string: "http://127.0.0.1:\(port)")!
let home = Bundle.main.object(forInfoDictionaryKey: "ZentrendHome") as? String ?? ""
let french = Locale.preferredLanguages.first?.hasPrefix("fr") ?? false
func L(_ fr: String, _ en: String) -> String { french ? fr : en }

final class App: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, NSWindowDelegate, UNUserNotificationCenterDelegate {
    var window: NSWindow!
    var web: WKWebView!
    let status = NSTextField(wrappingLabelWithString: "")
    let retry = NSButton(title: L("Réessayer", "Try again"), target: nil, action: nil)
    let splash = NSView()
    var server: Process?
    var stopping = false
    var timer: Timer?
    var lastEvent = UserDefaults.standard.integer(forKey: "lastEvent")
    var logFile: URL {
        let dir = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Logs/Zentrend")
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir.appendingPathComponent("server.log")
    }

    // MARK: launch

    func applicationDidFinishLaunching(_: Notification) {
        buildMenu()
        buildWindow()
        UNUserNotificationCenter.current().delegate = self
        start()
    }

    func buildWindow() {
        let size = NSScreen.main?.visibleFrame.size ?? NSSize(width: 1440, height: 900)
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: min(1440, size.width * 0.92), height: min(920, size.height * 0.94)),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        window.title = "Zentrend"
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.isReleasedWhenClosed = false
        window.minSize = NSSize(width: 420, height: 560)
        window.backgroundColor = NSColor(srgbRed: 1, green: 0.435, blue: 0.694, alpha: 1)
        window.appearance = NSAppearance(named: .aqua)
        window.delegate = self
        window.center()
        window.setFrameAutosaveName("main")

        let config = WKWebViewConfiguration()
        let mark = "document.documentElement.classList.add('mac')"
        config.userContentController.addUserScript(WKUserScript(source: mark, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        web = WKWebView(frame: window.contentView!.bounds, configuration: config)
        web.autoresizingMask = [.width, .height]
        web.navigationDelegate = self
        web.uiDelegate = self
        web.allowsMagnification = true
        web.allowsBackForwardNavigationGestures = true
        web.setValue(false, forKey: "drawsBackground")
        window.contentView!.addSubview(web)

        splash.frame = window.contentView!.bounds
        splash.autoresizingMask = [.width, .height]
        let icon = NSImageView(image: NSApp.applicationIconImage)
        icon.imageScaling = .scaleProportionallyUpOrDown
        status.font = .systemFont(ofSize: 15, weight: .medium)
        status.textColor = NSColor(srgbRed: 0.13, green: 0.02, blue: 0.06, alpha: 1)
        status.alignment = .center
        status.isSelectable = true
        retry.target = self
        retry.action = #selector(start)
        let stack = NSStackView(views: [icon, status, retry])
        stack.orientation = .vertical
        stack.spacing = 18
        stack.translatesAutoresizingMaskIntoConstraints = false
        splash.addSubview(stack)
        NSLayoutConstraint.activate([
            icon.widthAnchor.constraint(equalToConstant: 128), icon.heightAnchor.constraint(equalToConstant: 128),
            status.widthAnchor.constraint(lessThanOrEqualToConstant: 460),
            stack.centerXAnchor.constraint(equalTo: splash.centerXAnchor), stack.centerYAnchor.constraint(equalTo: splash.centerYAnchor),
        ])
        window.contentView!.addSubview(splash)
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    // MARK: server

    enum Health { case ours, foreign, none }

    func health(_ done: @escaping (Health) -> Void) {
        var r = URLRequest(url: base.appendingPathComponent("api/health"), cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 2)
        r.httpMethod = "GET"
        URLSession.shared.dataTask(with: r) { data, resp, _ in
            let json = data.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] }
            let h: Health = resp == nil ? .none : json?["app"] as? String == "zentrend" ? .ours : .foreign
            DispatchQueue.main.async { done(h) }
        }.resume()
    }

    @objc func start() {
        splash.isHidden = false
        retry.isHidden = true
        status.stringValue = L("Ouverture des données", "Opening the data")
        health { h in
            switch h {
            case .ours: self.ready()  // already running (a terminal, for instance): use it and leave it alone
            case .foreign: self.fail(L("Le port \(port) est occupé par un autre programme.", "Port \(port) is used by another program."))
            case .none: self.launch()
            }
        }
    }

    func launch() {
        let python = home + "/backend/.venv/bin/python"
        guard FileManager.default.isExecutableFile(atPath: python) else {
            return fail(L("Le moteur est introuvable dans \(home). Lance « make app » dans le dossier du projet.",
                          "The engine is missing from \(home). Run “make app” in the project folder."))
        }
        FileManager.default.createFile(atPath: logFile.path, contents: nil)
        let p = Process()
        p.executableURL = URL(fileURLWithPath: python)
        p.arguments = ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "\(port)", "--timeout-graceful-shutdown", "2"]
        p.currentDirectoryURL = URL(fileURLWithPath: home + "/backend")
        var env = ProcessInfo.processInfo.environment
        env["ZENTREND_EXIT_WITH_PARENT"] = "true"
        p.environment = env
        if let out = try? FileHandle(forWritingTo: logFile) {
            p.standardOutput = out
            p.standardError = out
        }
        p.terminationHandler = { _ in
            DispatchQueue.main.async {
                self.server = nil
                if !self.stopping { self.fail(L("Le moteur s'est arrêté. Détails : \(self.logFile.path)", "The engine stopped. Details: \(self.logFile.path)")) }
            }
        }
        do { try p.run() } catch { return fail(error.localizedDescription) }
        server = p
        wait(120)
    }

    func wait(_ left: Int) {
        health { h in
            if h == .ours { return self.ready() }
            guard self.server != nil else { return }
            if left == 0 { return self.fail(L("Le moteur ne répond pas. Détails : \(self.logFile.path)", "The engine does not answer. Details: \(self.logFile.path)")) }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { self.wait(left - 1) }
        }
    }

    func ready() {
        web.load(URLRequest(url: base, cachePolicy: .reloadRevalidatingCacheData))
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 300, repeats: true) { _ in self.checkAlerts() }
        checkAlerts()
    }

    func fail(_ text: String) {
        splash.isHidden = false
        status.stringValue = text
        retry.isHidden = false
    }

    func applicationWillTerminate(_: Notification) {
        stopping = true
        guard let p = server, p.isRunning else { return }
        p.terminate()
        let end = Date().addingTimeInterval(4)
        while p.isRunning, Date() < end { usleep(50_000) }
        if p.isRunning { kill(p.processIdentifier, SIGKILL) }
    }

    // MARK: alerts

    func checkAlerts() {
        URLSession.shared.dataTask(with: base.appendingPathComponent("api/alerts")) { data, _, _ in
            guard let data, let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any], let events = json["events"] as? [[String: Any]] else { return }
            let unseen = events.filter { ($0["seen"] as? Int ?? 1) == 0 }
            DispatchQueue.main.async {
                NSApp.dockTile.badgeLabel = unseen.isEmpty ? nil : "\(unseen.count)"
                let fresh = unseen.filter { ($0["id"] as? Int ?? 0) > self.lastEvent }
                guard let top = fresh.compactMap({ $0["id"] as? Int }).max() else { return }
                self.lastEvent = top
                UserDefaults.standard.set(top, forKey: "lastEvent")
                self.notify(fresh.count)
            }
        }.resume()
    }

    func notify(_ n: Int) {
        let center = UNUserNotificationCenter.current()
        center.requestAuthorization(options: [.alert, .badge]) { ok, _ in
            guard ok else { return }
            let c = UNMutableNotificationContent()
            c.title = "Zentrend"
            c.body = n == 1 ? L("Une tendance a bougé.", "One trend moved.") : L("\(n) alertes sur tes tendances.", "\(n) alerts on your trends.")
            center.add(UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil))
        }
    }

    func userNotificationCenter(_: UNUserNotificationCenter, didReceive _: UNNotificationResponse, withCompletionHandler done: @escaping () -> Void) {
        window.makeKeyAndOrderFront(nil)
        open("/alerts")
        done()
    }

    // MARK: web view

    func webView(_: WKWebView, didFinish _: WKNavigation!) { splash.isHidden = true }

    func webView(_: WKWebView, didFailProvisionalNavigation _: WKNavigation!, withError error: Error) { fail(error.localizedDescription) }

    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { w.reload() }

    func webView(_: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.cancel) }
        if url.host == base.host, url.port == port { return decisionHandler(.allow) }
        if url.scheme == "about" { return decisionHandler(.allow) }
        if url.scheme == "https" || url.scheme == "http" { NSWorkspace.shared.open(url) }
        decisionHandler(.cancel)
    }

    func webView(_: WKWebView, createWebViewWith _: WKWebViewConfiguration, for action: WKNavigationAction, windowFeatures _: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url, url.scheme == "https" || url.scheme == "http" { NSWorkspace.shared.open(url) }
        return nil
    }

    func webView(_: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame _: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = p.allowsMultipleSelection
        panel.beginSheetModal(for: window) { completionHandler($0 == .OK ? panel.urls : nil) }
    }

    // MARK: menu

    func open(_ path: String) {
        web.evaluateJavaScript("history.pushState(null,'','\(path)');dispatchEvent(new PopStateEvent('popstate'))")
    }

    @objc func page(_ item: NSMenuItem) { if let p = item.representedObject as? String { open(p) } }
    @objc func reload() { splash.isHidden ? _ = web.reload() : start() }
    @objc func zoomIn() { web.pageZoom = min(2, web.pageZoom + 0.1) }
    @objc func zoomOut() { web.pageZoom = max(0.6, web.pageZoom - 0.1) }
    @objc func zoomReset() { web.pageZoom = 1 }
    @objc func showLog() { NSWorkspace.shared.open(logFile) }

    func buildMenu() {
        let bar = NSMenu()
        func menu(_ title: String, _ items: [NSMenuItem]) {
            let m = NSMenu(title: title)
            items.forEach(m.addItem)
            let i = NSMenuItem()
            i.submenu = m
            bar.addItem(i)
        }
        func item(_ t: String, _ s: Selector?, _ k: String = "", _ mods: NSEvent.ModifierFlags = .command, to target: AnyObject? = nil) -> NSMenuItem {
            let i = NSMenuItem(title: t, action: s, keyEquivalent: k)
            i.keyEquivalentModifierMask = mods
            i.target = target
            return i
        }
        menu("Zentrend", [
            item(L("À propos de Zentrend", "About Zentrend"), #selector(NSApplication.orderFrontStandardAboutPanel(_:))), .separator(),
            item(L("Journal du moteur", "Engine log"), #selector(showLog), to: self), .separator(),
            item(L("Masquer Zentrend", "Hide Zentrend"), #selector(NSApplication.hide(_:)), "h"),
            item(L("Masquer les autres", "Hide Others"), #selector(NSApplication.hideOtherApplications(_:)), "h", [.command, .option]), .separator(),
            item(L("Quitter Zentrend", "Quit Zentrend"), #selector(NSApplication.terminate(_:)), "q"),
        ])
        menu(L("Édition", "Edit"), [
            item(L("Annuler", "Undo"), Selector(("undo:")), "z"), item(L("Rétablir", "Redo"), Selector(("redo:")), "z", [.command, .shift]), .separator(),
            item(L("Couper", "Cut"), #selector(NSText.cut(_:)), "x"), item(L("Copier", "Copy"), #selector(NSText.copy(_:)), "c"),
            item(L("Coller", "Paste"), #selector(NSText.paste(_:)), "v"), item(L("Tout sélectionner", "Select All"), #selector(NSText.selectAll(_:)), "a"),
        ])
        let pages = [(L("Accueil", "Home"), "/"), (L("Tendances", "Trends"), "/radar"), (L("Découvertes", "Discoveries"), "/discover"), (L("Opportunités", "Opportunities"), "/opportunities"),
                     (L("Marques", "Brands"), "/brands"), (L("Marchés", "Markets"), "/markets"), (L("Analyste", "Analyst"), "/ask"), (L("Alertes", "Alerts"), "/alerts"), ("Sources", "/sources")]
        menu(L("Aller", "Go"), pages.enumerated().map { n, p in
            let i = item(p.0, #selector(page(_:)), "\(n + 1)", to: self)
            i.representedObject = p.1
            return i
        })
        menu(L("Présentation", "View"), [
            item(L("Actualiser", "Reload"), #selector(reload), "r", to: self), .separator(),
            item(L("Agrandir", "Zoom In"), #selector(zoomIn), "+", to: self), item(L("Réduire", "Zoom Out"), #selector(zoomOut), "-", to: self),
            item(L("Taille réelle", "Actual Size"), #selector(zoomReset), "0", to: self), .separator(),
            item(L("Plein écran", "Full Screen"), #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control]),
        ])
        let win = NSMenu(title: L("Fenêtre", "Window"))
        win.addItem(item(L("Placer dans le Dock", "Minimize"), #selector(NSWindow.performMiniaturize(_:)), "m"))
        win.addItem(item(L("Fermer", "Close"), #selector(NSWindow.performClose(_:)), "w"))
        let wi = NSMenuItem()
        wi.submenu = win
        bar.addItem(wi)
        NSApp.mainMenu = bar
        NSApp.windowsMenu = win
    }

    func windowWillEnterFullScreen(_: Notification) { web.evaluateJavaScript("document.documentElement.classList.remove('mac')") }
    func windowDidExitFullScreen(_: Notification) { web.evaluateJavaScript("document.documentElement.classList.add('mac')") }

    // Closing the window keeps collection and alerts going, like a mail app. ⌘Q stops everything.
    func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows visible: Bool) -> Bool {
        if !visible { window.makeKeyAndOrderFront(nil) }
        return true
    }
}

let app = NSApplication.shared
let delegate = App()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
