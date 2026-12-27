import AppKit
import SwiftUI
struct C: View {
    var body: some View {
        NavigationSplitView { List { Button("Press") { print("button fired") }; Toggle("Switch", isOn: .constant(false)); Text("Tap me").onTapGesture { print("tap fired") } }.frame(minWidth: 300) } detail: { Text("Detail") }
    }
}
let nextEvent = NSSelectorFromString("nextEventMatchingMask:untilDate:inMode:dequeue:")
func turn(_ s: Double) { RunLoop.current.run(until: Date(timeIntervalSinceNow: s)) }
func show(_ view: NSView, _ depth: Int) {
    let at = view.convert(view.bounds, to: nil)
    print(String(repeating: "  ", count: depth) + String(NSStringFromClass(type(of: view)).suffix(50)), Int(at.minX), Int(at.minY), Int(at.width), Int(at.height), view.isHidden ? "hidden" : "")
    if depth < 14 { for v in view.subviews { show(v, depth + 1) } }
}
let app = NSApplication.shared
app.setActivationPolicy(.regular)
let window = NSWindow(contentRect: NSRect(x: 100, y: 100, width: 900, height: 700), styleMask: [.titled, .resizable], backing: .buffered, defer: false)
window.contentView = NSHostingView(rootView: C())
window.makeKeyAndOrderFront(nil)
turn(2)
show(window.contentView!, 0)
func click(_ x: Double, _ y: Double) {
    let hit = window.contentView!.hitTest(NSPoint(x: x, y: y))
    for t in [NSEvent.EventType.leftMouseDown, .leftMouseUp] {
        window.sendEvent(NSEvent.mouseEvent(with: t, location: NSPoint(x: x, y: y), modifierFlags: [], timestamp: 0, windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!)
        turn(0.05)
    }
    print("click", Int(x), Int(y), hit.map { String(NSStringFromClass(type(of: $0)).suffix(40)) } ?? "nothing")
}
for y in stride(from: 690.0, to: 580, by: -12) { click(60, y) }
