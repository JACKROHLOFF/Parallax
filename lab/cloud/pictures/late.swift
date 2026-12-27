// What a view announces upwards after the first layout (a tab row that learns its items from a preference) has to move what lies around it.
import AppKit
import SwiftUI

struct Item: Equatable { var tag: Int; var title: String }
struct Items: PreferenceKey {
    static var defaultValue: [Item] = []
    static func reduce(value: inout [Item], nextValue: () -> [Item]) { value.append(contentsOf: nextValue()) }
}
struct Row: View {
    @Binding var tag: Int
    var items: [Item]
    var body: some View {
        HStack { ForEach(items, id: \.tag) { i in Button(i.title) { tag = i.tag } } }
    }
}
struct Page: View {
    @State var tag = 0
    @State var items: [Item] = []
    var body: some View {
        VStack(spacing: 0) {
            Row(tag: $tag, items: items).padding(.bottom, 8)
                .background(GeometryReader { g in Color.yellow.onChange(of: g.size) { print("the row is", $0) } })
            Divider()
            ZStack {
                ScrollView { VStack { Text("One"); Text("Two") } }.preference(key: Items.self, value: [Item(tag: 0, title: "General")])
                ScrollView { Text("Three") }.opacity(0).preference(key: Items.self, value: [Item(tag: 1, title: "Service")])
            }.frame(minWidth: 0, maxWidth: .infinity, minHeight: 0, maxHeight: .infinity)
        }
        .padding(.top, 8)
        .onPreferenceChange(Items.self) { items = $0 }
    }
}
@main struct Late: App {
    @NSApplicationDelegateAdaptor(Del.self) var del
    var body: some Scene { WindowGroup { Page().frame(width: 420, height: 240) }.windowStyle(.hiddenTitleBar) }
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
