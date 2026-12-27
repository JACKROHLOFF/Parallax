import AppKit
import SwiftUI
final class MV: NSView { override func hitTest(_ point: NSPoint) -> NSView? { nil } }
struct M: NSViewRepresentable { func makeNSView(context: Context) -> MV { MV() }; func updateNSView(_ v: MV, context: Context) {} }
struct C: View {
    var body: some View {
        VStack(spacing: 20) {
            Button("Below") { }
            VStack { Button("Clipped") { print("clipped fired") } }.padding().clipShape(RoundedRectangle(cornerRadius: 8))
            GroupBox("Box") { VStack { Button("Boxed") { print("boxed fired") }.background(M()); Slider(value: .constant(0.5)).frame(width: 80) } }
            GroupBox("B2") { VStack { Button("Quiet") { }.background(M().allowsHitTesting(false)) } }
            GroupBox("B3") { VStack { Button("One") { }.background(Color.red.allowsHitTesting(false)); Button("Two") { } } }
            VStack { Button("Plainly clipped") { print("plainly fired") } }.clipped()
        }.frame(width: 300, height: 500)
    }
}
func dump(_ v: NSView, _ p: NSPoint, _ depth: Int) {
    print(String(repeating: "  ", count: depth) + "\(type(of: v))".prefix(70), v.frame, "bounds", v.bounds, v.isFlipped ? "flipped" : "", v.isHidden ? "hidden" : "")
    v.subviews.forEach { dump($0, p, depth + 1) }
}
func views<T: NSView>(_ type: T.Type, in view: NSView) -> [T] { ((view as? T).map { [$0] } ?? []) + view.subviews.flatMap { views(type, in: $0) } }
func run() {
    let w = NSApp.windows.first { $0.isVisible }!
    dump(w.contentView!, .zero, 0)
    for b in views(NSButton.self, in: w.contentView!) {
        let p = b.convert(NSPoint(x: b.bounds.midX, y: b.bounds.midY), to: nil)
        var v: NSView? = b
        while let one = v, let up = one.superview {
            let inUp = up.convert(p, from: nil)
            print(b.title, type(of: one), "point", inUp, "frame", one.frame, "gives", one.hitTest(inUp).map { "\(type(of: $0))" } ?? "nil", one.isHiddenOrHasHiddenAncestor, one.visibleRect)
            v = up
        }
    }
    exit(0)
}
struct A: App { init() { Timer.scheduledTimer(withTimeInterval: 1.5, repeats: false) { _ in run() } }; var body: some Scene { WindowGroup { C() } } }
setvbuf(stdout, nil, _IONBF, 0)
A.main()
