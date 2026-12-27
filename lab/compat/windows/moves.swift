import AppKit
import SwiftUI

var failures = 0
func check(_ ok: Bool, _ what: String) { print(ok ? "ok:" : "FAIL:", what); if !ok { failures += 1 } }
func spin(_ s: Double) { RunLoop.main.run(until: Date(timeIntervalSinceNow: s)) }
func all<T: NSView>(_ v: NSView, _: T.Type) -> [T] { ((v as? T).map { [$0] } ?? []) + v.subviews.flatMap { all($0, T.self) } }
@MainActor func show(_ title: String, _ size: CGSize, _ view: some View) -> NSWindow {
    let w = NSWindow(contentRect: NSRect(origin: NSPoint(x: 60, y: 60), size: size), styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
    w.title = title
    w.contentView = NSHostingView(rootView: view)
    w.makeKeyAndOrderFront(nil)
    spin(0.6)
    return w
}
func save(_ w: NSWindow, _ name: String) {
    guard let v = w.contentView, let rep = v.bitmapImageRepForCachingDisplay(in: v.bounds) else { check(false, "no picture of \(name)"); return }
    v.cacheDisplay(in: v.bounds, to: rep)
    try? rep.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: "/Volumes/SystemRoot/run-folder/\(name).png"))
}
final class Model: ObservableObject {
    @Published var path = NavigationPath(); @Published var search = ""; @Published var row: Int? = 2
    @Published var position = ScrollPosition(edge: .top); @Published var offset: CGFloat = 0; @Published var shown: [String] = []; @Published var phase = ScrollPhase.idle
}
struct Stack: View {
    @ObservedObject var m: Model
    var body: some View {
        NavigationStack(path: $m.path) {
            VStack { NavigationLink("Open 7", value: 7); Text("root").onAppear { m.shown.append("root") } }
                .navigationDestination(for: Int.self) { n in Text("page \(n)").onAppear { m.shown.append("page \(n)") }.navigationTitle("Page \(n)") }
                .navigationTitle("Root")
        }
    }
}
struct Split: View {
    @ObservedObject var m: Model
    var body: some View {
        NavigationSplitView {
            List(selection: $m.row) { ForEach(1 ..< 5) { Text("Row \($0)").tag($0) } }.searchable(text: $m.search, placement: .sidebar)
        } detail: { Text("detail \(m.row ?? 0)") }
    }
}
struct Scroller: View {
    @ObservedObject var m: Model
    var body: some View {
        ScrollView {
            VStack(spacing: 0) { ForEach(0 ..< 100) { n in Text("line \(n)").frame(height: 20).id(n) } }
        }
        .scrollPosition($m.position)
        .onScrollGeometryChange(for: CGFloat.self) { $0.contentOffset.y } action: { _, new in m.offset = new }
    }
}
MainActor.assumeIsolated {
    NSApplication.shared.setActivationPolicy(.regular)
    let m = Model()
    let a = show("Stack", CGSize(width: 300, height: 200), Stack(m: m))
    check(m.shown.contains("root"), "the root page appears")
    save(a, "stack-root")
    m.path.append(7); spin(0.8)
    check(m.shown.contains("page 7"), "a value on the path opens its page (\(m.shown))")
    check(a.title == "Page 7", "the window has the page's title (\(a.title))")
    save(a, "stack-7")
    m.path.removeLast(); spin(0.8)
    check(a.title == "Root", "and the root's again (\(a.title))")

    let s = show("Split", CGSize(width: 520, height: 260), Split(m: m))
    check(all(s.contentView!, NSSearchField.self).count == 1, "a search field in the sidebar")
    if let field = all(s.contentView!, NSSearchField.self).first {
        s.makeFirstResponder(field); field.currentEditor()?.insertText("abc"); spin(0.3)
        check(m.search == "abc", "typing in it reaches the model (\(m.search))")
    }
    save(s, "split")

    let c = show("Scroll", CGSize(width: 240, height: 200), Scroller(m: m))
    check(m.offset == 0, "starts at the top (\(m.offset))")
    m.position.scrollTo(y: 400); spin(0.6)
    check(abs(m.offset - 400) < 1, "scrolls to a height (\(m.offset))")
    m.position.scrollTo(id: 90, anchor: .top); spin(0.6)
    check(abs(m.offset - 1800) < 1 || m.offset > 1700, "scrolls to a line (\(m.offset))")
    m.position.scrollTo(edge: .bottom); spin(0.6)
    check(abs(m.offset - 1800) < 1, "scrolls to the end (\(m.offset))")
    save(c, "scroll")
    for w in [a, s, c] { w.orderOut(nil) }
}
print(failures == 0 ? "passed" : "\(failures) failed")
exit(failures == 0 ? 0 : 1)
