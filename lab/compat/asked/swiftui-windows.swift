// How SwiftUI puts its windows together: style mask, toolbar style, title, frame against content, and the safe area that the content sees, for each kind of scene.
// Run it twice: as a new program and as one built with an older SDK (SDK=15 mac-host/same).
// swiftc -parse-as-library
import SwiftUI
import AppKit

final class Seen { static var lines: [String: String] = [:] }

// Says how large the content is and what of it is covered.
struct Probe: View {
    let name: String
    var body: some View {
        GeometryReader { g in
            Color.clear.onAppear { note(g) }.onChange(of: g.safeAreaInsets.top) { _ in note(g) }.onChange(of: g.size.height) { _ in note(g) }
        }
    }
    func note(_ g: GeometryProxy) {
        let i = g.safeAreaInsets, f = g.frame(in: .global)
        Seen.lines[name] = "size \(Int(g.size.width)) x \(Int(g.size.height)) at \(Int(f.minX)) \(Int(f.minY)), safe \(Int(i.top)) \(Int(i.leading)) \(Int(i.bottom)) \(Int(i.trailing))"
    }
}
let tools = ToolbarItem(placement: .automatic) { Button { } label: { Label("Add", systemImage: "plus") } }

struct Split: View {
    @State var picked: String? = "Inbox"
    var body: some View {
        NavigationSplitView {
            List(selection: $picked) { ForEach(["Inbox", "Sent"], id: \.self) { Text($0) } }.background(Probe(name: "split sidebar"))
        } detail: {
            ScrollView { Text("Text").frame(height: 900) }.background(Probe(name: "split detail")).navigationTitle("Mail").navigationSubtitle("2 letters").toolbar { tools }
        }.frame(width: 520, height: 260)
    }
}

@main struct Asked: App {
    @NSApplicationDelegateAdaptor(Teller.self) var teller
    @Environment(\.openWindow) var open
    var body: some Scene {
        WindowGroup("Group") {
            Probe(name: "group").frame(width: 300, height: 160).onAppear { for id in ["tools", "split", "hidden", "compact", "expanded", "fixed"] { open(id: id) } }
        }
        Window("Tools", id: "tools") { Probe(name: "tools").frame(width: 300, height: 160).toolbar { tools } }
        Window("Split", id: "split") { Split() }
        Window("Hidden", id: "hidden") { Probe(name: "hidden").frame(width: 300, height: 160) }.windowStyle(.hiddenTitleBar)
        Window("Compact", id: "compact") { Probe(name: "compact").frame(width: 300, height: 160).toolbar { tools } }.windowToolbarStyle(.unifiedCompact)
        Window("Expanded", id: "expanded") { Probe(name: "expanded").frame(width: 300, height: 160).toolbar { tools } }.windowToolbarStyle(.expanded)
        Window("Fixed", id: "fixed") { Probe(name: "fixed").frame(width: 300, height: 160) }.windowResizability(.contentSize)
        Settings { Probe(name: "settings").frame(width: 300, height: 160) }
    }
}

final class Teller: NSObject, NSApplicationDelegate {
    func applicationDidFinishLaunching(_ n: Notification) {
        Timer.scheduledTimer(withTimeInterval: 4, repeats: false) { _ in self.tell() }
    }
    func tell() {
        for w in NSApp.windows.filter({ $0.isVisible && $0.styleMask.contains(.titled) }).sorted(by: { $0.title < $1.title }) {
            let f = w.frame.size, c = w.contentView!.frame, l = w.contentLayoutRect, s = w.contentView!.safeAreaInsets
            print("window \(w.title) \(w.subtitle): style \(w.styleMask.rawValue), toolbar \(w.toolbar.map { "\($0.items.count) items, display \($0.displayMode.rawValue)" } ?? "none") style \(w.toolbarStyle.rawValue), "
                  + "title \(w.titleVisibility.rawValue) transparent \(w.titlebarAppearsTransparent), separator \(w.titlebarSeparatorStyle.rawValue), "
                  + "frame \(Int(f.width)) x \(Int(f.height)), content \(Int(c.width)) x \(Int(c.height)), layout \(Int(l.width)) x \(Int(l.height)), safe \(Int(s.top)) \(Int(s.left)) \(Int(s.bottom)) \(Int(s.right)), "
                  + "least \(Int(w.contentMinSize.width)) x \(Int(w.contentMinSize.height)), most \(Int(min(w.contentMaxSize.width, 99999))) x \(Int(min(w.contentMaxSize.height, 99999)))")
        }
        for name in Seen.lines.keys.sorted() { print("content \(name): \(Seen.lines[name]!)") }
        exit(0)
    }
}
