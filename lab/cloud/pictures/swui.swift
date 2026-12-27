import SwiftUI
import AppKit

struct Content: View {
    @State var picked: String? = "Inbox"
    var body: some View {
        NavigationSplitView {
            List(selection: $picked) { ForEach(["Inbox", "Sent", "Drafts"], id: \.self) { Text($0) } }
        } detail: {
            VStack { Text("Top of the detail"); Spacer(); Text("Bottom") }.frame(maxWidth: .infinity, maxHeight: .infinity)
                .toolbar { ToolbarItem { Button { } label: { Label("Add", systemImage: "plus") } } }
                .navigationTitle("Mail")
        }
    }
}
struct Plain: View { var body: some View { VStack { Text("Plain top"); Button("Press") {}; Spacer() }.frame(width: 300, height: 160) } }

@main struct Demo: App {
    @NSApplicationDelegateAdaptor(Del.self) var del
    var body: some Scene {
        WindowGroup("Split") { Content().frame(minWidth: 500, minHeight: 260) }
        Window("Plain", id: "plain") { Plain() }
    }
}
class Del: NSObject, NSApplicationDelegate {
    func applicationDidFinishLaunching(_ n: Notification) {
        Timer.scheduledTimer(withTimeInterval: 3, repeats: false) { _ in self.shoot() }
    }
    func shoot() {
            let all = NSApp.windows.filter { $0.isVisible && $0.styleMask.contains(.titled) }
            let sheet = CGContext(data: nil, width: 1600, height: 700, bitsPerComponent: 8, bytesPerRow: 6400, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
            sheet.setFillColor(gray: 0.5, alpha: 1); sheet.fill([CGRect(x: 0, y: 0, width: 1600, height: 700)])
            var x = 20.0
            for w in all {
                print("window", w.title, w.frame, "style", w.styleMask.rawValue, "layout", w.contentLayoutRect, "content", w.contentView!.frame, "safe", w.contentView!.safeAreaInsets.top, "toolbar", w.toolbar?.items.count ?? -1)
                guard let one = CGWindowListCreateImage(.null, .optionIncludingWindow, CGWindowID(w.windowNumber), .boundsIgnoreFraming) else { continue }
                let wide = Double(one.width) / 2 * 1.5, high = Double(one.height) / 2 * 1.5
                sheet.draw(one, in: CGRect(x: x, y: 680 - high, width: wide, height: high)); x += wide + 20
            }
            let s = NSBitmapImageRep(cgImage: sheet.makeImage()!).representation(using: .png, properties: [:])!.base64EncodedString()
            var rest = Substring(s)
            while !rest.isEmpty { print("B64", rest.prefix(2000)); rest = rest.dropFirst(2000) }
            exit(0)
    }
}
