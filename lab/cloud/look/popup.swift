import AppKit
import SwiftUI
final class B: ObservableObject { static let shared = B(); @Published var picked = 0 { didSet { print("picked", picked) } }; @Published var fired = 0 { didSet { print("fired", fired) } } }
struct C: View {
    @ObservedObject var b = B.shared
    var body: some View {
        VStack {
            Picker("Pop up", selection: $b.picked) { ForEach(0..<3) { Text("P\($0)").tag($0) } }.fixedSize()
            Menu("Menu") { Button("Choice") { b.fired += 1 }; Button("Second") { b.fired += 10 } }.fixedSize()
        }.frame(width: 300, height: 200)
    }
}
func views<T: NSView>(_ type: T.Type, in view: NSView) -> [T] { ((view as? T).map { [$0] } ?? []) + view.subviews.flatMap { views(type, in: $0) } }
func key(_ c: String, _ code: UInt16, _ w: NSWindow) -> NSEvent { NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: [], timestamp: CACurrentMediaTime(), windowNumber: w.windowNumber, context: nil, characters: c, charactersIgnoringModifiers: c, isARepeat: false, keyCode: code)! }
func run() {
    for button in views(NSPopUpButton.self, in: NSApp.windows.first { $0.isVisible }!.contentView!) {
        let w = button.window!
        print(type(of: button), button.frame, "before", button.menu!.items.map { "\($0.title) \($0.state.rawValue) \($0.isEnabled) \(String(describing: $0.action))" }, button.indexOfSelectedItem)
        for (what, keys) in [("down enter", [("\u{F701}", 125), ("\r", 36)]), ("down down enter", [("\u{F701}", 125), ("\u{F701}", 125), ("\r", 36)]), ("escape", [("\u{1B}", 53)])] as [(String, [(String, UInt16)])] {
            print("--", what)
            let real = true
            let p = button.convert(NSPoint(x: button.bounds.midX, y: button.bounds.midY), to: nil)
            func mouse(_ t: NSEvent.EventType) -> NSEvent { NSEvent.mouseEvent(with: t, location: p, modifierFlags: [], timestamp: CACurrentMediaTime(), windowNumber: w.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)! }
            if real { NSApp.postEvent(mouse(.leftMouseUp), atStart: false) }
            for (c, code) in keys { NSApp.postEvent(key(c, code, w), atStart: false) }
            if real { NSApp.sendEvent(mouse(.leftMouseDown)) } else { button.performClick(nil) }
            print("after", button.indexOfSelectedItem, button.menu!.items.map { "\($0.title) \($0.state.rawValue)" })
        }
    }
    exit(0)
}
struct A: App { init() { Timer.scheduledTimer(withTimeInterval: 1.5, repeats: false) { _ in run() } }; var body: some Scene { WindowGroup { C() } } }
setvbuf(stdout, nil, _IONBF, 0)
A.main()
