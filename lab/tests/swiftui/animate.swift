// SwiftUI's animations in a running app: how many steps they take, whether they end when they should, and in which order.
// Says ANIMATE lines and quits.
import AppKit
import SwiftUI

func say(_ text: String) { print("ANIMATE \(text)"); fflush(stdout) }
let begin = Date()
var clock: String { String(format: "%.2f", Date().timeIntervalSince(begin)) }

/// Notes every value that the animation sets.
struct Probe: Shape {
    static var values: [String: [(Date, Double)]] = [:]
    var name: String, amount: Double
    var animatableData: Double { get { amount } set { amount = newValue; Probe.values[name, default: []].append((Date(), newValue)) } }
    func path(in rect: CGRect) -> Path { Path(CGRect(x: rect.minX, y: rect.minY, width: rect.width * amount, height: rect.height)) }
}

func report(_ name: String) {
    let values = Probe.values[name] ?? []
    guard let first = values.first, let last = values.last else { return say("\(name): no steps") }
    let steps = zip(values, values.dropFirst()).map { $1.0.timeIntervalSince($0.0) * 1000 }.sorted()
    let rising = zip(values, values.dropFirst()).allSatisfy { $0.1 <= $1.1 + 1e-9 }
    say(String(format: "%@: %d steps in %.2f s, from %.2f to %.2f%@, a step every %.1f ms (the longest %.0f ms)", name, values.count, last.0.timeIntervalSince(first.0), first.1, last.1, rising ? "" : ", not steadily", steps.isEmpty ? 0 : steps[steps.count / 2], steps.last ?? 0))
}

struct Content: View {
    @State private var linear = 0.0
    @State private var spring = 0.0
    @State private var shown = false
    @State private var turning = false
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Probe(name: "linear", amount: linear).fill(.blue).frame(width: 400, height: 40)
            Probe(name: "spring", amount: spring).fill(.green).frame(width: 400, height: 40)
            ZStack { if shown { Text("Here now").transition(.opacity).onAppear { say("shown") }.onDisappear { say("hidden") } } }.frame(height: 40)
            Rectangle().fill(.red).frame(width: 40, height: 40).rotationEffect(.degrees(turning ? 360 : 0))
        }
        .padding().frame(width: 500, height: 300)
        .task {
            try? await Task.sleep(nanoseconds: 700_000_000)
            let start = Date()
            func since() -> String { String(format: "after %.2f s", Date().timeIntervalSince(start)) }
            withAnimation(.linear(duration: 1)) { linear = 1 } completion: { say("linear ended \(since())"); report("linear") }
            withAnimation(.linear(duration: 2).logicallyComplete(after: 0.5), completionCriteria: .logicallyComplete) { turning = true } completion: { say("turn logically complete \(since())") }
            withAnimation(.spring(response: 0.5, dampingFraction: 0.7)) { spring = 1 } completion: { say("spring ended \(since())"); report("spring") }
            withAnimation(.easeInOut(duration: 0.4)) { shown = true } completion: {
                withAnimation(.easeInOut(duration: 0.4)) { shown = false } completion: { say("away again \(since())") }
            }
            try? await Task.sleep(nanoseconds: 4_000_000_000)
            report("linear"); report("spring"); say("done \(since())"); NSApp.terminate(nil)
        }
    }
}

@main struct AnimateApp: App {
    var body: some Scene { WindowGroup("Animate") { Content() } }
}
