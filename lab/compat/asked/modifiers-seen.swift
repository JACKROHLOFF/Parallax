// What each SwiftUI modifier and view does to a picture, in numbers: one line per case with the box, how much of it is covered, and the mean colour; once
// "drawn" by the view into a bitmap, and once "shown", as the window looks on the screen (filters and blend modes may only be there). A modifier that makes its content vanish (as mask(_:) with a gradient did here until 25 December 2026) or that does nothing at all is seen
// at once, without an app. Compare the lines of macOS and Darling; small differences at edges don't matter, "nothing", a box elsewhere or another colour do.
// Build on macOS: swiftc -parse-as-library -target arm64-apple-macos15.0 modifiers-seen.swift -o modifiers-seen && ./modifiers-seen > modifiers-seen.macos
import AppKit
import Darwin
import SwiftUI

let side = 100

/// CGWindowListCreateImage: the picture of the program's own window, for which macOS asks no permission. The newest SDK no longer declares it.
typealias Take = @convention(c) (CGRect, UInt32, UInt32, UInt32) -> Unmanaged<CGImage>?
let take = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "CGWindowListCreateImage").map { unsafeBitCast($0, to: Take.self) }

func measure(_ rep: NSBitmapImageRep) -> String {
    let scale = max(rep.pixelsWide / side, 1)
    var left = side, top = side, right = -1, bottom = -1, cover = 0.0, sum = (0.0, 0.0, 0.0)
    for y in 0..<min(side, rep.pixelsHigh / scale) {
        for x in 0..<side {
            guard let c = rep.colorAt(x: x * scale, y: y * scale)?.usingColorSpace(.sRGB), c.alphaComponent > 0.04 else { continue }
            left = min(left, x); right = max(right, x); top = min(top, y); bottom = max(bottom, y)
            cover += c.alphaComponent
            sum.0 += c.redComponent * c.alphaComponent; sum.1 += c.greenComponent * c.alphaComponent; sum.2 += c.blueComponent * c.alphaComponent
        }
    }
    if right < 0 { return "nothing" }
    return String(format: "%d,%d %dx%d cover %.0f colour %.2f %.2f %.2f", left, top, right - left + 1, bottom - top + 1, cover, sum.0 / cover, sum.1 / cover, sum.2 / cover)
}

@MainActor func say<V: View>(_ name: String, _ view: V) {
    let host = NSHostingView(rootView: view.frame(width: CGFloat(side), height: CGFloat(side)).environment(\.colorScheme, .light))
    host.appearance = NSAppearance(named: .aqua)
    host.frame = NSRect(x: 0, y: 0, width: side, height: side)
    let window = NSWindow(contentRect: host.frame, styleMask: [.borderless], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.isOpaque = false
    window.backgroundColor = .clear
    window.hasShadow = false
    window.contentView = host
    window.orderFront(nil)
    RunLoop.main.run(until: Date().addingTimeInterval(0.06))
    var line = [name]
    if let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) {
        host.cacheDisplay(in: host.bounds, to: rep)
        line.append("drawn " + measure(rep))
    }
    if let take, let picture = take(.null, 1 << 3, UInt32(window.windowNumber), 1 << 0 | 1 << 4)?.takeRetainedValue() {
        line.append("shown " + measure(NSBitmapImageRep(cgImage: picture)))
    }
    print(line.joined(separator: "\t"))
    window.orderOut(nil)
}

@MainActor var box: some View { Color.red.frame(width: 40, height: 20) }
@MainActor var two: some View { HStack(spacing: 0) { Color.red; Color.blue }.frame(width: 40, height: 20) }

@MainActor func effects() {
    let fade = LinearGradient(colors: [.clear, .black], startPoint: .leading, endPoint: .trailing)
    say("plain", box)
    say("mask gradient", box.mask { fade })
    say("mask text", box.mask { Text("MM").bold() })
    say("mask circle", box.mask { Circle() })
    say("mask image", box.mask { Image(systemName: "star.fill") })
    say("clipShape circle", box.clipShape(Circle()))
    say("clipShape rounded", box.clipShape(RoundedRectangle(cornerRadius: 8)))
    say("cornerRadius", box.cornerRadius(8))
    say("clipped", Color.red.frame(width: 80, height: 80).frame(width: 30, height: 30).clipped())
    say("opacity", box.opacity(0.5))
    say("opacity group", two.opacity(0.5))
    say("shadow", box.shadow(color: .blue, radius: 4, x: 0, y: 10))
    say("blur", box.blur(radius: 4))
    say("blur opaque", box.blur(radius: 4, opaque: true))
    say("brightness", box.brightness(0.5))
    say("contrast", Color(red: 0.6, green: 0.4, blue: 0.4).frame(width: 40, height: 20).contrast(2))
    say("saturation", box.saturation(0))
    say("grayscale", box.grayscale(1))
    say("hueRotation", box.hueRotation(.degrees(120)))
    say("colorInvert", box.colorInvert())
    say("colorMultiply", Color.white.frame(width: 40, height: 20).colorMultiply(.green))
    say("luminanceToAlpha", Color.white.frame(width: 40, height: 20).luminanceToAlpha())
    say("blendMode multiply", ZStack { Color.yellow; Color.red.blendMode(.multiply) }.frame(width: 40, height: 20))
    say("blendMode difference", ZStack { Color.white; Color.red.blendMode(.difference) }.frame(width: 40, height: 20))
    say("blendMode destinationOut", ZStack { Color.red; Color.black.frame(width: 20).blendMode(.destinationOut) }.compositingGroup().frame(width: 40, height: 20))
    say("compositingGroup", two.compositingGroup())
    say("compositingGroup opacity", two.compositingGroup().opacity(0.5))
    say("drawingGroup", two.drawingGroup())
    say("rotationEffect", box.rotationEffect(.degrees(90)))
    say("rotationEffect anchor", box.rotationEffect(.degrees(90), anchor: .topLeading))
    say("scaleEffect", box.scaleEffect(2))
    say("scaleEffect xy", box.scaleEffect(x: 0.5, y: 2, anchor: .leading))
    say("scaleEffect mirrored", two.scaleEffect(x: -1, y: 1))
    say("offset", box.offset(x: 10, y: 20))
    say("position", box.position(x: 30, y: 30))
    say("rotation3DEffect", box.rotation3DEffect(.degrees(60), axis: (x: 0, y: 1, z: 0)))
    say("projectionEffect", box.projectionEffect(ProjectionTransform(CGAffineTransform(translationX: 5, y: 5))))
    say("transformEffect", box.transformEffect(CGAffineTransform(translationX: 5, y: -5)))
    say("hidden", box.hidden())
    say("redacted", Text("Hello").redacted(reason: .placeholder))
    say("overlay", box.overlay { Color.blue.frame(width: 10, height: 10) })
    say("overlay alignment", box.overlay(alignment: .topTrailing) { Color.blue.frame(width: 10, height: 10) })
    say("background", box.background { Color.blue.padding(-10) })
    say("background shape", box.background(.blue, in: Circle().inset(by: -10)))
    say("border", box.border(.blue, width: 4))
    say("padding", Color.red.padding(20))
    say("inset", Color.red.safeAreaInset(edge: .bottom, spacing: 0) { Color.blue.frame(height: 20) })
    say("fixedSize", Text("A long line of text that is cut").fixedSize())
    say("visualEffect", box.visualEffect { content, proxy in content.offset(x: proxy.size.width / 4) })
    say("geometryGroup", box.geometryGroup())
    say("containerRelativeFrame", ScrollView { Color.red.containerRelativeFrame(.vertical) })
    say("aspectRatio fit", Color.red.aspectRatio(2, contentMode: .fit))
    say("aspectRatio fill", Color.red.aspectRatio(2, contentMode: .fill).frame(width: 20, height: 20))
    say("layoutPriority", HStack(spacing: 0) { Color.red.layoutPriority(1); Color.blue.frame(minWidth: 10) })
    say("zIndex", ZStack { Color.red.zIndex(1); Color.blue }.frame(width: 40, height: 20))
    say("tint", ProgressView(value: 0.5).tint(.red).padding(10))
    say("disabled", Button("Press") {}.disabled(true))
    say("allowsHitTesting", box.allowsHitTesting(false))
    say("id transition", box.id(1).transition(.slide))
    say("ignoresSafeArea", Color.red.ignoresSafeArea())
    say("materials", ZStack { Color.red; Rectangle().fill(.regularMaterial).frame(width: 40) })
}

@MainActor func shapes() {
    let colours = Gradient(colors: [.red, .blue])
    say("Rectangle", Rectangle().fill(.red).frame(width: 40, height: 20))
    say("Circle", Circle().fill(.red).frame(width: 40, height: 20))
    say("Ellipse", Ellipse().fill(.red).frame(width: 40, height: 20))
    say("Capsule", Capsule().fill(.red).frame(width: 40, height: 20))
    say("RoundedRectangle", RoundedRectangle(cornerRadius: 8).fill(.red).frame(width: 40, height: 20))
    say("UnevenRoundedRectangle", UnevenRoundedRectangle(topLeadingRadius: 10).fill(.red).frame(width: 40, height: 20))
    say("ContainerRelativeShape", ContainerRelativeShape().fill(.red).frame(width: 40, height: 20))
    say("stroke", Rectangle().stroke(.red, lineWidth: 4).frame(width: 40, height: 20))
    say("strokeBorder", Rectangle().strokeBorder(.red, lineWidth: 4).frame(width: 40, height: 20))
    say("stroke dashed", Rectangle().stroke(.red, style: StrokeStyle(lineWidth: 4, dash: [4, 4])).frame(width: 40, height: 20))
    say("trim", Circle().trim(from: 0, to: 0.5).stroke(.red, lineWidth: 4).frame(width: 40, height: 40))
    say("inset shape", Circle().inset(by: 5).fill(.red).frame(width: 40, height: 40))
    say("rotated shape", Rectangle().rotation(.degrees(45)).fill(.red).frame(width: 40, height: 20))
    say("scaled shape", Rectangle().scale(0.5).fill(.red).frame(width: 40, height: 20))
    say("offset shape", Rectangle().offset(x: 10).fill(.red).frame(width: 40, height: 20))
    say("even odd", Path { $0.addRect(CGRect(x: 0, y: 0, width: 40, height: 40)); $0.addRect(CGRect(x: 10, y: 10, width: 20, height: 20)) }.fill(.red, style: FillStyle(eoFill: true)))
#if !NO_SHAPE_OPERATIONS
    say("union", Circle().union(Rectangle().offset(x: 20)).fill(.red).frame(width: 40, height: 40))
    say("subtracting", Rectangle().subtracting(Circle()).fill(.red).frame(width: 40, height: 40))
    say("intersection", Rectangle().offset(x: 20).intersection(Circle()).fill(.red).frame(width: 40, height: 40))
#endif
    say("LinearGradient", LinearGradient(gradient: colours, startPoint: .leading, endPoint: .trailing).frame(width: 40, height: 20))
    say("RadialGradient", RadialGradient(gradient: colours, center: .center, startRadius: 0, endRadius: 20).frame(width: 40, height: 40))
    say("AngularGradient", AngularGradient(gradient: colours, center: .center).frame(width: 40, height: 40))
    say("EllipticalGradient", EllipticalGradient(gradient: colours).frame(width: 40, height: 20))
    say("MeshGradient", MeshGradient(width: 2, height: 2, points: [[0, 0], [1, 0], [0, 1], [1, 1]], colors: [.red, .blue, .green, .yellow]).frame(width: 40, height: 40))
    say("ImagePaint", Rectangle().fill(ImagePaint(image: Image(systemName: "star.fill"))).frame(width: 40, height: 40))
    say("style opacity", Rectangle().fill(.red.opacity(0.5)).frame(width: 40, height: 20))
    say("style gradient", Rectangle().fill(.red.gradient).frame(width: 40, height: 20))
    say("style shadow", Rectangle().fill(.red.shadow(.drop(radius: 4))).frame(width: 40, height: 20))
    say("style inner shadow", Rectangle().fill(.red.shadow(.inner(radius: 4))).frame(width: 40, height: 20))
    say("style hierarchical", Rectangle().fill(.tertiary).foregroundStyle(.red).frame(width: 40, height: 20))
    say("Canvas", Canvas { context, size in
        context.fill(Path(CGRect(x: 10, y: 10, width: 30, height: 30)), with: .color(.red))
        context.opacity = 0.5
        context.stroke(Path(ellipseIn: CGRect(x: 50, y: 50, width: 30, height: 30)), with: .color(.blue), lineWidth: 4)
    })
    say("Canvas filter", Canvas { context, size in
        context.addFilter(.blur(radius: 4))
        context.fill(Path(CGRect(x: 30, y: 30, width: 30, height: 30)), with: .color(.red))
    })
    say("Canvas clip layer", Canvas { context, size in
        context.drawLayer { inner in
            inner.clip(to: Path(ellipseIn: CGRect(x: 20, y: 20, width: 60, height: 60)))
            inner.fill(Path(CGRect(x: 0, y: 0, width: 50, height: 100)), with: .color(.red))
        }
    })
    say("Canvas text image", Canvas { context, size in
        context.draw(Text("Text").foregroundColor(.red), at: CGPoint(x: 50, y: 30))
        context.draw(Image(systemName: "star.fill"), at: CGPoint(x: 50, y: 70))
    })
    say("Canvas symbols", Canvas { context, size in
        if let symbol = context.resolveSymbol(id: 1) { context.draw(symbol, at: CGPoint(x: 50, y: 50)) }
    } symbols: { Color.red.frame(width: 20, height: 20).tag(1) })
    say("TimelineView", TimelineView(.periodic(from: .now, by: 1)) { _ in Color.red.frame(width: 40, height: 20) })
}

@MainActor func views() {
    say("Text", Text("Hello").foregroundStyle(.red))
    say("Text bold", Text("Hello").bold())
    say("Text gradient", Text("Hello").foregroundStyle(LinearGradient(colors: [.red, .blue], startPoint: .leading, endPoint: .trailing)))
    say("Text underline", Text("Hello").underline(color: .red))
    say("Text strikethrough", Text("Hello").strikethrough(color: .red))
    say("Text joined", Text("Red").foregroundColor(.red) + Text("Blue").foregroundColor(.blue))
    say("Text two lines", Text("One line and another").lineLimit(2).multilineTextAlignment(.center))
    say("Text truncated", Text("One line that is far too long").lineLimit(1))
    say("Text scaled", Text("One line that is too long").lineLimit(1).minimumScaleFactor(0.3))
    say("Text image", Text("A \(Image(systemName: "star.fill")) B"))
    say("Text kerning", Text("Hello").kerning(5))
    say("Text baselineOffset", Text("Hello").baselineOffset(10))
    say("Image", Image(systemName: "star.fill").foregroundStyle(.red))
    say("Image resizable", Image(systemName: "star.fill").resizable().scaledToFit().foregroundStyle(.red).frame(width: 60))
    say("Image palette", Image(systemName: "person.crop.circle.badge.plus").resizable().scaledToFit().symbolRenderingMode(.palette).foregroundStyle(.red, .blue).frame(width: 60))
    say("Image scale", Image(systemName: "star.fill").imageScale(.large).font(.title))
    say("Label", Label("Name", systemImage: "star.fill"))
    say("Divider", VStack { Divider() })
    say("Button", Button("Press") {})
    say("Button prominent", Button("Press") {}.buttonStyle(.borderedProminent))
    say("Button plain", Button("Press") {}.buttonStyle(.plain))
    say("Button borderless", Button("Press") {}.buttonStyle(.borderless))
    say("Button link", Button("Press") {}.buttonStyle(.link))
    say("Toggle checkbox", Toggle("On", isOn: .constant(true)).toggleStyle(.checkbox))
    say("Toggle switch", Toggle("On", isOn: .constant(true)).toggleStyle(.switch))
    say("Toggle button", Toggle("On", isOn: .constant(true)).toggleStyle(.button))
    say("Slider", Slider(value: .constant(0.5)))
    say("Stepper", Stepper("S", value: .constant(1)))
    say("Picker menu", Picker("", selection: .constant(1)) { Text("One").tag(1); Text("Two").tag(2) }.labelsHidden())
    say("Picker segmented", Picker("", selection: .constant(1)) { Text("A").tag(1); Text("B").tag(2) }.pickerStyle(.segmented).labelsHidden())
    say("Picker radio", Picker("", selection: .constant(1)) { Text("A").tag(1); Text("B").tag(2) }.pickerStyle(.radioGroup).labelsHidden())
    say("TextField", TextField("Name", text: .constant("Text")))
    say("TextField rounded", TextField("Name", text: .constant("Text")).textFieldStyle(.roundedBorder))
    say("SecureField", SecureField("Name", text: .constant("Text")))
    say("TextEditor", TextEditor(text: .constant("Text")))
    say("ProgressView", ProgressView(value: 0.5))
    say("ProgressView circular", ProgressView(value: 0.5).progressViewStyle(.circular))
    say("ProgressView spinning", ProgressView())
    say("Gauge", Gauge(value: 0.5) { Text("G") })
    say("Gauge circular", Gauge(value: 0.5) { Text("G") }.gaugeStyle(.accessoryCircularCapacity))
    say("Link", Link("Page", destination: URL(string: "https://example.com")!))
    say("Menu", Menu("Menu") { Button("One") {} })
    say("DisclosureGroup", DisclosureGroup("More", isExpanded: .constant(true)) { Color.red.frame(height: 20) })
    say("GroupBox", GroupBox("Title") { Color.red })
    say("LabeledContent", LabeledContent("Name", value: "V"))
    say("ColorPicker", ColorPicker("C", selection: .constant(.red)))
    say("DatePicker", DatePicker("", selection: .constant(Date(timeIntervalSince1970: 0)), displayedComponents: .date).labelsHidden())
    say("ContentUnavailableView", ContentUnavailableView("None", systemImage: "star").scaleEffect(0.5))
}

@MainActor func containers() {
    say("HStack", HStack(spacing: 10) { Color.red; Color.blue })
    say("VStack", VStack(spacing: 10) { Color.red; Color.blue })
    say("LazyVStack", LazyVStack(spacing: 10) { ForEach(0..<3) { _ in Color.red.frame(height: 10) } })
    say("LazyHStack", LazyHStack(spacing: 10) { ForEach(0..<3) { _ in Color.red.frame(width: 10) } })
    say("LazyVGrid", LazyVGrid(columns: [GridItem(), GridItem()]) { ForEach(0..<4) { _ in Color.red.frame(height: 20) } })
    say("LazyHGrid", LazyHGrid(rows: [GridItem(), GridItem()]) { ForEach(0..<4) { _ in Color.red.frame(width: 20) } })
    say("Grid", Grid { GridRow { Color.red; Color.blue }; GridRow { Color.green.gridCellColumns(2) } })
    say("ScrollView", ScrollView { Color.red.frame(height: 300) })
    say("ScrollView horizontal", ScrollView(.horizontal) { HStack(spacing: 0) { Color.red.frame(width: 80); Color.blue.frame(width: 80) } })
    say("ScrollView anchor bottom", ScrollView { VStack(spacing: 0) { Color.red.frame(height: 150); Color.blue.frame(height: 150) } }.defaultScrollAnchor(.bottom))
    say("ScrollView lazy", ScrollView { LazyVStack(spacing: 0) { ForEach(0..<100) { n in (n % 2 == 0 ? Color.red : .blue).frame(height: 10) } } })
    say("List", List { ForEach(0..<3) { Text("Row \($0)") } })
    say("List plain", List { ForEach(0..<3) { Text("Row \($0)") } }.listStyle(.plain))
    say("List sidebar", List { Section("Head") { ForEach(0..<3) { Text("Row \($0)") } } }.listStyle(.sidebar))
    say("Form", Form { Toggle("On", isOn: .constant(true)) })
    say("Form grouped", Form { Toggle("On", isOn: .constant(true)) }.formStyle(.grouped))
    say("TabView", TabView { Color.red.tabItem { Text("A") }; Color.blue.tabItem { Text("B") } })
    say("GeometryReader", GeometryReader { proxy in Color.red.frame(width: proxy.size.width / 2, height: proxy.size.height / 4) })
    say("ViewThatFits", ViewThatFits { Color.red.frame(width: 200, height: 20); Color.blue.frame(width: 50, height: 20) })
    say("Spacer", HStack(spacing: 0) { Color.red.frame(width: 10); Spacer(); Color.blue.frame(width: 10) })
    say("HSplitView", HSplitView { Color.red.frame(minWidth: 20); Color.blue.frame(minWidth: 20) })
    say("Table", Table([Row(id: 1)]) { TableColumn("Name") { Text("\($0.id)") } })
    say("NSViewRepresentable", Native())
    say("alignmentGuide", VStack(alignment: .leading, spacing: 0) { Color.red.frame(width: 20, height: 20); Color.blue.frame(width: 20, height: 20).alignmentGuide(.leading) { _ in -20 } })
    say("AnyLayout", AnyLayout(HStackLayout(spacing: 0)) { Color.red; Color.blue })
}

struct Row: Identifiable { var id: Int }

struct Native: NSViewRepresentable {
    func makeNSView(context: Context) -> NSBox {
        let box = NSBox(); box.boxType = .custom; box.fillColor = .red; box.borderWidth = 0; return box
    }
    func updateNSView(_ view: NSBox, context: Context) {}
}

@main struct Main {
    @MainActor static func main() {
        setvbuf(stdout, nil, _IOLBF, 0)
        _ = NSApplication.shared
        let wanted = CommandLine.arguments.dropFirst()
        for (name, group) in [("effects", effects), ("shapes", shapes), ("views", views), ("containers", containers)] where wanted.isEmpty || wanted.contains(name) { group() }
        print("done")
    }
}
