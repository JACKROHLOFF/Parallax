// How long SwiftUI takes for its own part of the work: a plain column, changes of one row, and views that come and go.
// Every step ends after ten repeats or eight seconds, and says how many it did.
import AppKit
import SwiftUI

func now() -> Double { CACurrentMediaTime() }

/// Repeats a step up to ten times, for eight seconds at most: how often, and the milliseconds of one.
func repeated(_ step: (Int) -> Void) -> (count: Int, time: Double) {
    let start = now()
    var count = 0
    while count < 10, now() - start < 8 {
        count += 1
        step(count)
    }
    return (count, (now() - start) * 1000 / Double(count))
}

func memory() -> Int {
    var usage = rusage(); getrusage(RUSAGE_SELF, &usage)
    return usage.ru_maxrss / 1024
}

final class Counts { static var bodies = 0 }

final class Model: ObservableObject {
    @Published var selected = 0
    @Published var generation = 0
}

struct Row: View {
    let index: Int
    let isSelected: Bool
    var body: some View {
        let _ = Counts.bodies += 1
        HStack {
            Text("Row \(index)")
            Spacer()
            if isSelected { Text("selected") }
        }
        .padding(2)
        .background(isSelected ? Color.blue.opacity(0.3) : Color.clear)
    }
}

struct ContentView: View {
    @ObservedObject var model: Model
    let count: Int
    var body: some View {
        VStack(spacing: 0) {
            ForEach(0 ..< count, id: \.self) { Row(index: $0, isSelected: model.selected == $0) }
        }
        .id(model.generation)
    }
}

@main
struct Measure {
    @MainActor static func main() {
        setvbuf(stdout, nil, _IOLBF, 0)
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        for count in (CommandLine.arguments.dropFirst().compactMap { Int($0) }) {
            Counts.bodies = 0
            let model = Model()
            let start = now()
            let view = NSHostingView(rootView: ContentView(model: model, count: count))
            let window = NSWindow(contentRect: NSRect(x: 100, y: 100, width: 400, height: 300), styleMask: [.titled], backing: .buffered, defer: false)
            window.title = "Measure"
            window.contentView = view
            window.makeKeyAndOrderFront(nil)
            view.layoutSubtreeIfNeeded()
            view.displayIfNeeded()
            let made = now()
            print(String(format: "%d rows: made in %.0f ms, %d bodies", count, (made - start) * 1000, Counts.bodies))
            // An app's own event loop empties the autorelease pool after each event; so does this.
            func turn() { autoreleasepool { RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.001)); view.layoutSubtreeIfNeeded(); view.displayIfNeeded() } }
            turn()
            Counts.bodies = 0
            let changes = repeated { model.selected = $0; turn() }
            print(String(format: "%d rows: a change takes %.1f ms, %.1f bodies (%d times)", count, changes.time, Double(Counts.bodies) / Double(changes.count), changes.count))
            var before = memory()
            let replacements = repeated { model.generation = $0; turn(); if $0 == 2 { before = memory() } }
            print(String(format: "%d rows: replacing all takes %.0f ms (%d times), memory %d MB, then %d MB", count, replacements.time, replacements.count, before, memory()))
            window.orderOut(nil)
            window.contentView = nil
        }
        print("done")
        exit(0)
    }
}
