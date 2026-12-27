import AppKit
import SwiftUI
final class MV: NSView { static var a: [Int: MV] = [:]; override func hitTest(_ point: NSPoint) -> NSView? { nil } }
struct M: NSViewRepresentable { let n: Int; func makeNSView(context: Context) -> MV { let v = MV(); MV.a[n] = v; return v }; func updateNSView(_ v: MV, context: Context) {} }
final class B: ObservableObject { static let s = B(); @Published var on = [false, false]; var count = [0, 0] }
struct C: View {
    @ObservedObject var b = B.s
    func t(_ i: Int) -> some View { Toggle("Check box", isOn: Binding { b.on[i] } set: { b.on[i] = $0; b.count[i] += 1 }).toggleStyle(.checkbox).background(M(n: i).allowsHitTesting(false)) }
    var body: some View { HStack { VStack { t(0) }; ScrollView { VStack { t(1) } } }.frame(width: 300, height: 200) }
}
func views<T: NSView>(_ type: T.Type, in view: NSView) -> [T] { ((view as? T).map { [$0] } ?? []) + view.subviews.flatMap { views(type, in: $0) } }
let nextEvent = NSSelectorFromString("nextEventMatchingMask:untilDate:inMode:dequeue:")
typealias NextEvent = @convention(c) (AnyObject, Selector, UInt, NSDate, NSString, Bool) -> NSEvent?
func pump(_ seconds: Double) {
    let end = Date(timeIntervalSinceNow: seconds) as NSDate
    let next = unsafeBitCast(NSApp.method(for: nextEvent), to: NextEvent.self)
    while let event = next(NSApp, nextEvent, .max, end, "kCFRunLoopDefaultMode", true) { NSApp.sendEvent(event) }
}
func run() {
    for i in 0...1 {
        let v = MV.a[i]!, w = v.window!, r = v.convert(v.bounds, to: nil)
        print(i, r, views(NSButton.self, in: w.contentView!).map { "\($0.convert($0.bounds, to: nil)) \($0.intrinsicContentSize) \($0.alignmentRectInsets)" })
        for y in stride(from: 1.0, to: r.height, by: 3) {
            var line = ""
            for x in stride(from: 1.0, to: r.width, by: 5) {
                let p = NSPoint(x: r.minX + x, y: r.maxY - y), before = B.s.count[i]
                func mouse(_ t: NSEvent.EventType) -> NSEvent { NSEvent.mouseEvent(with: t, location: p, modifierFlags: [], timestamp: CACurrentMediaTime(), windowNumber: w.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)! }
                NSApp.postEvent(mouse(.leftMouseUp), atStart: false); NSApp.sendEvent(mouse(.leftMouseDown)); pump(0.02)
                line += B.s.count[i] == before ? "." : "\(B.s.count[i] - before)"
            }
            print(line)
        }
    }
    exit(0)
}
struct A: App { init() { Timer.scheduledTimer(withTimeInterval: 1.5, repeats: false) { _ in run() } }; var body: some Scene { WindowGroup { C() } } }
setvbuf(stdout, nil, _IONBF, 0)
A.main()
