// A link in SwiftUI text: styled text with a link opens it when it is clicked, plain text around it doesn't.
import AppKit
import SwiftUI

@MainActor var opened: [String] = []

struct Sample: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("See [the page](https://example.org/page) for more").font(.system(size: 20))
            Label("In a list", systemImage: "star")
            List { Label("Inbox", systemImage: "tray"); Label("Sent", systemImage: "paperplane") }
        }
        .padding()
        .environment(\.openURL, OpenURLAction { url in opened.append(url.absoluteString); return .handled })
    }
}

@MainActor func click(_ window: NSWindow, _ x: CGFloat, _ y: CGFloat) {
    for type in [NSEvent.EventType.leftMouseDown, .leftMouseUp] {
        let event = NSEvent.mouseEvent(with: type, location: NSPoint(x: x, y: y), modifierFlags: [], timestamp: 0,
                                       windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
        window.sendEvent(event)
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.1))
    }
}

@main struct Main {
    @MainActor static func main() {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 420, height: 300), styleMask: [.titled], backing: .buffered, defer: false)
        window.contentView = NSHostingView(rootView: Sample())
        window.makeKeyAndOrderFront(nil)
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.5))
        for x in stride(from: CGFloat(30), to: 400, by: 30) { click(window, x, 272) }
        print(opened.isEmpty ? "FAIL no click opened the link" : "ok   clicks on the link opened \(Set(opened)), \(opened.count) of 13 places")
        exit(opened.isEmpty || opened.count > 8 ? 1 : 0)
    }
}
