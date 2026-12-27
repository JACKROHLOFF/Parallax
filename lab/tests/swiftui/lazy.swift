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

struct Cell: View {
    let index: Int
    var body: some View {
        let _ = Made.cells.insert(index)
        Text("\(index)").frame(width: 50, height: 30).background(Color.green.opacity(0.3))
    }
}

struct ContentView: View {
    @State private var jumped = false
    var body: some View {
        HStack(alignment: .top) {
            ScrollViewReader { proxy in
                VStack {
                    Button("Jump") {
                        proxy.scrollTo(4000, anchor: .top)
                        jumped = true
                    }
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 2) {
                            ForEach(0 ..< 5000, id: \.self) { Row(index: $0) }
                        }
                    }
                    .frame(width: 200)
                }
            }
            ScrollView {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 50))], spacing: 4) {
                    ForEach(0 ..< 3000, id: \.self) { Cell(index: $0) }
                }
            }
            ScrollView {
                LazyVStack(spacing: 0, pinnedViews: [.sectionHeaders]) {
                    ForEach(0 ..< 20, id: \.self) { section in
                        Section {
                            ForEach(0 ..< 10, id: \.self) { Text("Item \(section).\($0)").frame(height: 20) }
                        } header: {
                            Text("Section \(section)").frame(maxWidth: .infinity).frame(height: 24).background(Color.yellow)
                        }
                    }
                }
            }
            .frame(width: 160)
        }
        .padding(8)
        .onAppear {
            Task { @MainActor in
                while true {
                    try? await Task.sleep(nanoseconds: 700_000_000)
                    let rows = Made.rows.sorted(), cells = Made.cells.sorted()
                    print("rows \(rows.count) \(rows.first ?? -1)...\(rows.last ?? -1) cells \(cells.count) ...\(cells.last ?? -1) jumped \(jumped)")
                    fflush(stdout)
                }
            }
        }
    }
}

@main
struct LazyApp: App {
    var body: some Scene {
        WindowGroup("Lazy") { ContentView().frame(width: 640, height: 400) }
    }
}
