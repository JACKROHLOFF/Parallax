// A long lazy column, a reader that jumps in it, a grid and pinned headers: only the rows near the visible part
// may be made.
import AppKit
import SwiftUI

final class Made {
    static var rows: Set<Int> = []
    static var cells: Set<Int> = []
}

struct Row: View {
    let index: Int
    var body: some View {
        let _ = Made.rows.insert(index)
        Text("Row \(index)")
            .frame(maxWidth: .infinity, minHeight: index % 3 == 0 ? 40 : 20, alignment: .leading)
            .background(index % 2 == 0 ? Color.blue.opacity(0.2) : Color.clear)
    }
}

func dump(_ v: NSView, _ d: Int) {
    let l = v.layer
    var extra = ""
    if let s = v as? NSScroller { extra = " value \(s.floatValue) knob \(s.knobProportion) enabled \(s.isEnabled)" }
    print(String(repeating: " ", count: d) + "\(type(of: v))".prefix(40) + " \(v.frame) b\(v.bounds.origin) fl \(v.isFlipped) clips \(v.clipsToBounds)" + (l == nil ? " nolayer" : " L \(type(of: l!)) \(l!.frame) gf \(l!.isGeometryFlipped) m \(l!.masksToBounds) caf \(l!.contentsAreFlipped())") + extra)
    for s in v.subviews { dump(s, d + 1) }
}
struct Cell: View {
    let index: Int
    var body: some View {
        let _ = Made.cells.insert(index)
        Text("\(index)").frame(width: 50, height: 30).background(Color.green.opacity(0.3))
    }
}

struct ContentView: View {
    let mode = CommandLine.arguments.dropFirst().first ?? "plain"
    var body: some View {
        Group {
            switch mode {
            case "plain":
                ScrollView { VStack { ForEach(0 ..< 100, id: \.self) { Row(index: $0) } } }
            case "stack":
                ScrollView { LazyVStack { ForEach(0 ..< 5000, id: \.self) { Row(index: $0) } } }
            case "grid":
                ScrollView { LazyVGrid(columns: [GridItem(.adaptive(minimum: 50))]) { ForEach(0 ..< 3000, id: \.self) { Cell(index: $0) } } }
            default:
                ScrollView { LazyVStack(pinnedViews: [.sectionHeaders]) { ForEach(0 ..< 20, id: \.self) { s in Section { ForEach(0 ..< 10, id: \.self) { Text("Item \(s).\($0)") } } header: { Text("Section \(s)") } } } }
            }
        }
        .onAppear { DispatchQueue.main.asyncAfter(deadline: .now() + 2) { for w in NSApp.windows { dump(w.contentView!, 0) }; fflush(stdout) }; print("appeared \(Made.rows.count) \(Made.cells.count)"); fflush(stdout) }
    }
}

@main
struct LazyApp: App {
    var body: some Scene {
        WindowGroup("Lazy") { ContentView().frame(width: 640, height: 400) }
    }
}
