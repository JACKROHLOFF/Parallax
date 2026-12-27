// Windows that open and close: what their views hear, and whether they are gone afterwards. Lines begin with WINDOWS.
import AppKit
import SwiftUI

func say(_ text: String) { print("WINDOWS \(text)"); fflush(stdout) }

/// With WATCH=holders, prints who still holds the object.
func showHolders(_ object: AnyObject?, levels: Int32 = 7) {
    typealias Holders = @convention(c) (UnsafeRawPointer?, Int32) -> Void
    guard let object, let function = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "maclab_holders") else { say("no maclab_holders: \(String(cString: getenv("DYLD_INSERT_LIBRARIES") ?? strdup("-")))"); return }
    unsafeBitCast(function, to: Holders.self)(UnsafeRawPointer(Unmanaged.passUnretained(object).toOpaque()), levels)
}

final class Kept {
    let name: String
    init(_ name: String) { self.name = name }
    deinit { say("the state of \(name) is gone") }
}

struct Page: View {
    let name: String
    @State private var kept: Kept?
    var body: some View {
        Text(name).padding(40)
            .onAppear { say("\(name) appears"); kept = Kept(name) }
            .onDisappear { say("\(name) disappears") }
    }
}

final class Delegate: NSObject, NSApplicationDelegate {
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }
    func applicationDidFinishLaunching(_ notification: Notification) {
        weak var weakWindow: NSWindow?
        weak var weakView: NSView?
        after(0.6) {
            let window = NSApp.windows.first { $0.title == "First" }
            weakWindow = window; weakView = window?.contentView
            say("closing the window of the scene"); window?.close(); say("closed")
        }
        after(1.4) { say("window \(weakWindow == nil ? "gone" : "still there"), view \(weakView == nil ? "gone" : "still there")") }
        after(1.5) {
            autoreleasepool {
                let window = NSWindow(contentViewController: NSHostingController(rootView: Page(name: "own")))
                window.isReleasedWhenClosed = false
                window.title = "Own"; window.orderFront(nil)
                weakWindow = window; weakView = window.contentView
                self.own = window
            }
        }
        after(2.3) { say("closing the own window"); self.own?.close(); say("closed"); self.own = nil; say("let go") }
        after(3.0) { say("window \(weakWindow == nil ? "gone" : "still there"), view \(weakView == nil ? "gone" : "still there"), \(NSApp.windows.count) windows"); showHolders(weakView); NSApp.terminate(nil) }
    }
    var own: NSWindow?
    func after(_ seconds: Double, _ body: @escaping () -> Void) { DispatchQueue.main.asyncAfter(deadline: .now() + seconds, execute: body) }
}

@main struct WindowsApp: App {
    @NSApplicationDelegateAdaptor(Delegate.self) var delegate
    var body: some Scene { WindowGroup("First") { Page(name: "scene") } }
}
