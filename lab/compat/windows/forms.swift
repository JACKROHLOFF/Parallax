import AppKit
import SwiftUI

var failures = 0
func check(_ ok: Bool, _ what: String) { print(ok ? "ok:" : "FAIL:", what); if !ok { failures += 1 } }
func spin(_ s: Double) { RunLoop.main.run(until: Date(timeIntervalSinceNow: s)) }

// Every text of the window with its place, read back through accessibility and the AppKit views.
func fields(_ v: NSView) -> [NSTextField] { v.subviews.flatMap { ($0 as? NSTextField).map { [$0] } ?? fields($0) } }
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
    @Published var name = "Ada"; @Published var mail = ""; @Published var on = true; @Published var size = 12.0
    @Published var date = Date(timeIntervalSince1970: 1_750_000_000); @Published var tab = "b"; @Published var pick = 2
    @Published var path = NavigationPath(); @Published var search = ""; @Published var row: Int? = 2
}
struct FormView: View {
    @ObservedObject var m: Model
    var body: some View {
        Form {
            TextField("Name:", text: $m.name)
            TextField("Address:", text: $m.mail, prompt: Text("you@example.org"))
            Toggle("Send news", isOn: $m.on)
            Picker("Colour:", selection: $m.pick) { Text("Red").tag(1); Text("Green").tag(2) }
            Slider(value: $m.size, in: 8 ... 20) { Text("Size:") }
            DatePicker("Born:", selection: $m.date, displayedComponents: [.date])
            LabeledContent("Version", value: "1.2")
        }.padding()
    }
}
struct TabsView: View {
    @ObservedObject var m: Model
    var body: some View {
        TabView(selection: $m.tab) {
            Tab("One", systemImage: "star", value: "a") { Text("first page") }
            Tab("Two", systemImage: "heart", value: "b") { Text("second page") }
        }
    }
}
struct File: Identifiable { var id: String; var size: Int; var children: [File]? }
struct TableView: View {
    @State var chosen: Set<String> = ["b"]
    @State var order = [KeyPathComparator(\File.id)]
    let files = [File(id: "a", size: 3, children: [File(id: "a1", size: 1)]), File(id: "b", size: 9)]
    var body: some View {
        Table(of: File.self, selection: $chosen, sortOrder: $order) {
            TableColumn("File", value: \.id)
            TableColumn("Bytes", value: \.size) { Text("\($0.size)") }.width(60)
        } rows: {
            Section("Folders") { ForEach(files.filter { $0.children != nil }) }
            Section("Files") { ForEach(files.filter { $0.children == nil }) { file in TableRow(file).draggable(file.id) } }
        }
    }
}

MainActor.assumeIsolated {
    NSApplication.shared.setActivationPolicy(.regular)
    let m = Model()
    let f = show("Form", CGSize(width: 420, height: 320), FormView(m: m))
    let texts = fields(f.contentView!)
    check(texts.contains { $0.stringValue == "Ada" }, "the field holds the name")
    check(texts.contains { ($0.placeholderString ?? $0.placeholderAttributedString?.string) == "you@example.org" }, "the prompt is the placeholder")
    if let name = texts.first(where: { $0.stringValue == "Ada" }) {
        let others = texts.filter { $0.isEditable && $0 !== name }.map { $0.convert($0.bounds, to: nil).minX }
        let x = name.convert(name.bounds, to: nil).minX
        check(x > 40 && others.allSatisfy { abs($0 - x) < 1 }, "the fields stand in one column (\(x), \(others))")
    }
    check(all(f.contentView!, NSDatePicker.self).count == 1, "a date picker")
    check(all(f.contentView!, NSPopUpButton.self).first?.titleOfSelectedItem == "Green", "the picker shows the choice")
    m.name = "Grace"; spin(0.3)
    check(fields(f.contentView!).contains { $0.stringValue == "Grace" }, "the field follows the model")
    save(f, "form")

    let t = show("Tabs", CGSize(width: 360, height: 220), TabsView(m: m))
    save(t, "tabs")
    m.tab = "a"; spin(0.4); save(t, "tabs-a")
    print("tab views:", all(t.contentView!, NSTabView.self).count, all(t.contentView!, NSSegmentedControl.self).count)

    let b = show("Table", CGSize(width: 360, height: 240), TableView())
    save(b, "table")
    for w in [f, t, b] { w.orderOut(nil) }
}
print(failures == 0 ? "passed" : "\(failures) failed")
exit(failures == 0 ? 0 : 1)
