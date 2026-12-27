// Where a List puts its rows, by list style: height, space at the sides and between rows, what a selected row does to its content, sections, and the list in a sidebar column.
// Run it twice: as a new program and as one built with an older SDK (SDK=15 mac-host/same).
// swiftc -parse-as-library
import SwiftUI
import AppKit

final class Seen { static var lines: [String: String] = [:] }

struct Row: View {
    let list: String, name: String
    @Environment(\.backgroundProminence) var prominence
    @Environment(\.defaultMinListRowHeight) var least
    @Environment(\.controlSize) var size
    var body: some View {
        Text(name).frame(maxWidth: .infinity, alignment: .leading).background(GeometryReader { g in Color.clear.onAppear { note(g) }.onChange(of: prominence) { _ in note(g) } })
    }
    func note(_ g: GeometryProxy) {
        let f = g.frame(in: .named("list"))
        Seen.lines["\(list): \(name)"] = "\(f.minX) \(f.minY) \(f.width) x \(f.height), prominence \(prominence == .increased ? "increased" : "standard"), least row height \(least), control size \(size)"
    }
}

struct Lists<S: ListStyle>: View {
    let name: String, style: S
    @State var one: String? = "b"
    var body: some View {
        List(selection: $one) {
            ForEach(["a", "b", "c"], id: \.self) { Row(list: name, name: $0) }
            Section("Section") { Row(list: name, name: "in a section").tag("s"); Row(list: name, name: "second").tag("t") }
            Label("Label", systemImage: "star").tag("l").background(GeometryReader { g in Color.clear.onAppear { let f = g.frame(in: .named("list")); Seen.lines["\(name): label"] = "\(f.minX) \(f.minY) \(f.width) x \(f.height)" } })
        }.listStyle(style).coordinateSpace(name: "list").frame(width: 240, height: 300)
    }
}

@main struct Asked: App {
    @NSApplicationDelegateAdaptor(Teller.self) var teller
    var body: some Scene {
        WindowGroup("Lists") {
            HStack(spacing: 0) {
                Lists(name: "automatic", style: .automatic); Lists(name: "plain", style: .plain); Lists(name: "inset", style: .inset); Lists(name: "sidebar", style: .sidebar); Lists(name: "bordered", style: .bordered)
            }
        }
        Window("Columns", id: "columns") {
            NavigationSplitView { Lists(name: "sidebar column", style: .automatic) } content: { Lists(name: "middle column", style: .automatic) } detail: { Lists(name: "detail column", style: .automatic) }
        }
    }
}

final class Teller: NSObject, NSApplicationDelegate {
    func applicationDidFinishLaunching(_ n: Notification) {
        Timer.scheduledTimer(withTimeInterval: 4, repeats: false) { _ in self.tell() }
    }
    func tables(_ view: NSView, _ out: inout [NSTableView]) {
        if let t = view as? NSTableView { out.append(t) }
        for v in view.subviews { tables(v, &out) }
    }
    func tell() {
        for name in Seen.lines.keys.sorted() { print("\(name): \(Seen.lines[name]!)") }
        for w in NSApp.windows where w.isVisible && w.contentView != nil {
            var found: [NSTableView] = []
            tables(w.contentView!, &found)
            for t in found {
                print("\(w.title): table \(Int(t.frame.width)) x \(Int(t.frame.height)), style \(t.style.rawValue) shown \(t.effectiveStyle.rawValue), row height \(t.rowHeight), space \(t.intercellSpacing), rows \((0..<t.numberOfRows).map { t.rect(ofRow: $0).debugDescription }), "
                      + "background \(t.backgroundColor), scroll insets \(t.enclosingScrollView?.contentInsets ?? .init())")
            }
        }
        exit(0)
    }
}
