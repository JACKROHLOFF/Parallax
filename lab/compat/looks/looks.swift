// looks.swift: what SwiftUI draws, piece by piece. Each piece has a name; the program says how large each wants to be and
// draws it, on macOS and on Darling, so that the two can be laid side by side (compare.py).
//   looks PAGE            a window with the pieces of a page (texts controls shapes lists forms)
//   looks save FOLDER     every piece as a picture, two pixels to a point, and sizes.tsv
// FRAMEWORKS: SwiftUI AppKit
import AppKit
import SwiftUI

struct Piece: Identifiable { let id: String; let view: AnyView; init<V: View>(_ id: String, _ view: V) { self.id = id; self.view = AnyView(view) } }

struct Counter: View { @State var n = 3; var body: some View { Stepper("Count: \(n)", value: $n) } }
struct Field: View { @State var text: String; let prompt: String; var body: some View { TextField(prompt, text: $text).frame(width: 160) } }
struct Slide: View { @State var x = 0.4; var body: some View { Slider(value: $x).frame(width: 160) } }
struct Pick: View { @State var x = 1; let style: Int
    var body: some View {
        let picker = Picker("Size", selection: $x) { Text("Small").tag(0); Text("Medium").tag(1); Text("Large").tag(2) }
        switch style { case 0: picker.pickerStyle(.menu).frame(width: 180); case 1: picker.pickerStyle(.segmented).frame(width: 240); case 2: picker.pickerStyle(.radioGroup); default: picker.pickerStyle(.inline) }
    }
}
struct Row: Identifiable, Hashable { let id: Int; let name: String; let kind: String }
let rows = [Row(id: 1, name: "Report.pages", kind: "Document"), Row(id: 2, name: "Budget.numbers", kind: "Spreadsheet"), Row(id: 3, name: "Holiday", kind: "Folder"), Row(id: 4, name: "Song.m4a", kind: "Audio")]
struct Chosen: View { @State var one: Int? = 2; let style: Int
    var body: some View {
        let list = List(rows, selection: $one) { r in Label(r.name, systemImage: "doc") }
        switch style { case 0: list.listStyle(.sidebar).frame(width: 200, height: 130); case 1: list.listStyle(.inset).frame(width: 200, height: 130); case 2: list.listStyle(.bordered).frame(width: 200, height: 130); default: list.listStyle(.plain).frame(width: 200, height: 130) }
    }
}
struct Tabled: View { @State var one: Row.ID?; var body: some View { Table(rows, selection: $one) { TableColumn("Name", value: \.name); TableColumn("Kind", value: \.kind) }.frame(width: 300, height: 150) } }
struct Opened: View { @State var open = true; var body: some View { DisclosureGroup("Details", isExpanded: $open) { Text("Inside") }.frame(width: 160) } }
struct Tabs: View { var body: some View { TabView { Text("General page").tabItem { Text("General") }; Text("Other").tabItem { Text("Advanced") } }.frame(width: 260, height: 110) } }

@MainActor let pages: [(String, [Piece])] = [
    ("texts", [
        Piece("largeTitle", Text("Large Title gjpqy").font(.largeTitle)), Piece("title", Text("Title gjpqy").font(.title)), Piece("title2", Text("Title 2 gjpqy").font(.title2)), Piece("title3", Text("Title 3 gjpqy").font(.title3)),
        Piece("headline", Text("Headline").font(.headline)), Piece("subheadline", Text("Subheadline").font(.subheadline)), Piece("body", Text("Body text")), Piece("callout", Text("Callout").font(.callout)),
        Piece("footnote", Text("Footnote").font(.footnote)), Piece("caption", Text("Caption").font(.caption)), Piece("caption2", Text("Caption 2").font(.caption2)),
        Piece("markdown", Text("**Bold**, *italic*, `code`, ~~gone~~ and a [link](https://example.com)")), Piece("bold", Text("Bold").bold()), Piece("italic", Text("Italic").italic()), Piece("underline", Text("Underlined").underline()), Piece("strike", Text("Struck").strikethrough(color: .red)),
        Piece("mono", Text("Monospaced 0123").monospaced()), Piece("serif", Text("Serif").font(.system(.title3, design: .serif))), Piece("rounded", Text("Rounded").font(.system(.title3, design: .rounded))),
        Piece("weights", HStack(spacing: 4) { ForEach([Font.Weight.ultraLight, .thin, .light, .regular, .medium, .semibold, .bold, .heavy, .black], id: \.self) { Text("Ag").fontWeight($0) } }),
        Piece("secondary", Text("Secondary").foregroundStyle(.secondary)), Piece("tertiary", Text("Tertiary").foregroundStyle(.tertiary)), Piece("gradient", Text("Gradient").font(.title2.bold()).foregroundStyle(LinearGradient(colors: [.blue, .purple], startPoint: .leading, endPoint: .trailing))),
        Piece("wrapped", Text("A longer text that must wrap over several lines, because its frame is only this wide.").frame(width: 180)), Piece("centered", Text("Centered text over\ntwo lines").multilineTextAlignment(.center)),
        Piece("truncated", Text("A text that is far too long for one line").lineLimit(1).frame(width: 130)), Piece("middle", Text("A text cut in the middle of it").lineLimit(1).truncationMode(.middle).frame(width: 130)),
        Piece("spacing", Text("Kerned").kerning(4)), Piece("number", Text(1234567.891, format: .number)), Piece("currency", Text(12.5, format: .currency(code: "USD"))), Piece("percent", Text(0.256, format: .percent)), Piece("emoji", Text("Smile 😀 👩‍👩‍👧 🇩🇪")),
    ]),
    ("controls", [
        Piece("button", Button("Button") {}), Piece("bordered", Button("Bordered") {}.buttonStyle(.bordered)), Piece("prominent", Button("Prominent") {}.buttonStyle(.borderedProminent)), Piece("borderless", Button("Borderless") {}.buttonStyle(.borderless)), Piece("plain", Button("Plain") {}.buttonStyle(.plain)), Piece("linkbutton", Button("Link style") {}.buttonStyle(.link)),
        Piece("destructive", Button("Delete", role: .destructive) {}), Piece("default", Button("OK") {}.keyboardShortcut(.defaultAction)), Piece("disabled", Button("Disabled") {}.disabled(true)), Piece("iconbutton", Button { } label: { Label("Share", systemImage: "square.and.arrow.up") }), Piece("icononly", Button { } label: { Image(systemName: "plus") }),
        Piece("large", Button("Large") {}.controlSize(.large)), Piece("small", Button("Small") {}.controlSize(.small)), Piece("mini", Button("Mini") {}.controlSize(.mini)), Piece("tinted", Button("Tinted") {}.buttonStyle(.borderedProminent).tint(.green)),
        Piece("checkbox", Toggle("Checkbox", isOn: .constant(true))), Piece("unchecked", Toggle("Unchecked", isOn: .constant(false))), Piece("switch", Toggle("Switch", isOn: .constant(true)).toggleStyle(.switch)), Piece("switchoff", Toggle("Off", isOn: .constant(false)).toggleStyle(.switch)), Piece("togglebutton", Toggle("Pressed", isOn: .constant(true)).toggleStyle(.button)),
        Piece("menu", Menu("Menu") { Button("One") {}; Button("Two") {} }.fixedSize()), Piece("menupicker", Pick(style: 0)), Piece("segmented", Pick(style: 1)), Piece("radio", Pick(style: 2)),
        Piece("slider", Slide()), Piece("ticks", Slider(value: .constant(3), in: 0...5, step: 1).frame(width: 160)), Piece("stepper", Counter()), Piece("textfield", Field(text: "Text", prompt: "")), Piece("prompt", Field(text: "", prompt: "Placeholder")), Piece("roundfield", Field(text: "Rounded", prompt: "").textFieldStyle(.roundedBorder)),
        Piece("secure", SecureField("Password", text: .constant("secret")).frame(width: 160)), Piece("editor", TextEditor(text: .constant("Several\nlines")).frame(width: 160, height: 50)),
        Piece("progress", ProgressView(value: 0.4).frame(width: 160)), Piece("labelledprogress", ProgressView("Loading…", value: 0.7).frame(width: 160)), Piece("spinner", ProgressView()), Piece("gauge", Gauge(value: 0.6) { Text("Speed") }.frame(width: 160)), Piece("circulargauge", Gauge(value: 0.6) { Text("km") } currentValueLabel: { Text("60") }.gaugeStyle(.accessoryCircular)),
        Piece("date", DatePicker("Date", selection: .constant(Date(timeIntervalSinceReferenceDate: 794_102_400)))), Piece("color", ColorPicker("Color", selection: .constant(.orange))), Piece("link", Link("example.com", destination: URL(string: "https://example.com")!)),
    ]),
    ("shapes", [
        Piece("rect", Rectangle().fill(.blue).frame(width: 60, height: 40)), Piece("rounded", RoundedRectangle(cornerRadius: 12).fill(.green).frame(width: 60, height: 40)), Piece("circle", Circle().strokeBorder(.red, lineWidth: 4).frame(width: 40, height: 40)), Piece("capsule", Capsule().fill(.orange.gradient).frame(width: 70, height: 30)), Piece("ellipse", Ellipse().stroke(.purple, style: StrokeStyle(lineWidth: 2, dash: [4])).frame(width: 60, height: 40)),
        Piece("shadow", RoundedRectangle(cornerRadius: 8).fill(.white).shadow(radius: 5, y: 2).frame(width: 60, height: 40).padding(10)), Piece("linear", LinearGradient(colors: [.red, .yellow], startPoint: .top, endPoint: .bottom).frame(width: 60, height: 40)), Piece("radial", RadialGradient(colors: [.white, .blue], center: .center, startRadius: 0, endRadius: 30).frame(width: 60, height: 40)), Piece("angular", AngularGradient(colors: [.red, .green, .blue, .red], center: .center).clipShape(Circle()).frame(width: 40, height: 40)),
        Piece("material", ZStack { LinearGradient(colors: [.red, .blue], startPoint: .leading, endPoint: .trailing); Text("Material").padding(6).background(.regularMaterial, in: RoundedRectangle(cornerRadius: 6)) }.frame(width: 110, height: 50)), Piece("opacity", Rectangle().fill(.black).opacity(0.3).frame(width: 40, height: 40)), Piece("blur", Circle().fill(.blue).blur(radius: 4).frame(width: 40, height: 40).padding(8)), Piece("rotated", Rectangle().fill(.teal).frame(width: 40, height: 20).rotationEffect(.degrees(30)).padding(8)),
        Piece("overlay", RoundedRectangle(cornerRadius: 8).fill(.gray.opacity(0.2)).overlay { Image(systemName: "photo") }.frame(width: 60, height: 40)), Piece("badge", Text("7").font(.caption.bold()).foregroundStyle(.white).padding(5).background(.red, in: Circle())), Piece("divider", HStack { Text("a"); Divider(); Text("b") }.frame(height: 30)),
        Piece("symbols", HStack { ForEach(["star", "star.fill", "heart.fill", "gearshape", "trash", "folder", "magnifyingglass", "bell", "person.circle", "checkmark.circle.fill"], id: \.self) { Image(systemName: $0) } }), Piece("bigsymbols", HStack { ForEach(["star", "cloud.sun.fill", "gearshape", "wifi"], id: \.self) { Image(systemName: $0).font(.largeTitle) } }), Piece("hierarchical", Image(systemName: "person.3.sequence.fill").symbolRenderingMode(.hierarchical).foregroundStyle(.blue).font(.title)), Piece("resized", Image(systemName: "star.fill").resizable().scaledToFit().frame(width: 50, height: 50).foregroundStyle(.yellow)),
        Piece("trimmed", Circle().trim(from: 0, to: 0.7).stroke(.blue, style: StrokeStyle(lineWidth: 6, lineCap: .round)).frame(width: 40, height: 40).padding(4)), Piece("uneven", UnevenRoundedRectangle(topLeadingRadius: 16, bottomTrailingRadius: 16).fill(.indigo).frame(width: 60, height: 40)), Piece("mask", LinearGradient(colors: [.pink, .orange], startPoint: .leading, endPoint: .trailing).mask { Text("MASK").font(.title.bold()) }.frame(width: 90, height: 34)),
    ]),
    ("lists", [
        Piece("sidebar", Chosen(style: 0)), Piece("inset", Chosen(style: 1)), Piece("borderedlist", Chosen(style: 2)), Piece("plainlist", Chosen(style: 3)), Piece("table", Tabled()),
        Piece("sections", List { Section("First") { Text("One"); Text("Two") }; Section("Second") { Text("Three") } }.frame(width: 200, height: 150)), Piece("badges", List { Text("Inbox").badge(12); Text("Sent") }.frame(width: 200, height: 80)), Piece("scroll", ScrollView { VStack(alignment: .leading) { ForEach(0..<20) { Text("Line \($0)") } }.frame(maxWidth: .infinity, alignment: .leading) }.frame(width: 150, height: 90)), Piece("grid", LazyVGrid(columns: [GridItem(.adaptive(minimum: 40))]) { ForEach(0..<9) { n in Text("\(n)").frame(width: 36, height: 24).background(.blue.opacity(0.2)) } }.frame(width: 150)),
    ]),
    ("forms", [
        Piece("form", Form { Field(text: "Ada", prompt: "Name"); Toggle("Remember me", isOn: .constant(true)); Pick(style: 0) }.frame(width: 300)), Piece("grouped", Form { Section("Account") { LabeledContent("User", value: "ada"); Toggle("Sync", isOn: .constant(true)); Pick(style: 0) } }.formStyle(.grouped).frame(width: 340, height: 190)), Piece("groupbox", GroupBox("Box") { Text("Inside a box").padding(4) }), Piece("labeled", LabeledContent("Version", value: "1.0")),
        Piece("disclosure", Opened()), Piece("tabs", Tabs()), Piece("label", Label("Label", systemImage: "folder")), Piece("unavailable", ContentUnavailableView("No Results", systemImage: "magnifyingglass", description: Text("Try another word.")).frame(width: 260, height: 160)), Piece("gridrow", Grid(alignment: .leading) { GridRow { Text("Name"); Text("Ada") }; GridRow { Text("Occupation"); Text("Mathematician") } }), Piece("controlgroup", ControlGroup { Button("A") {}; Button("B") {} }), Piece("splitbuttons", HStack { Button("Cancel", role: .cancel) {}; Button("Save") {}.keyboardShortcut(.defaultAction) }),
    ]),
]

/// A window without a frame that takes the keyboard, so that the controls look as in the window that a person works in
final class KeyWindow: NSWindow { override var canBecomeKey: Bool { true } }

/// The pieces of a page in columns, each under its name
struct Page: View {
    let pieces: [Piece], columns: Int
    var body: some View {
        HStack(alignment: .top, spacing: 18) {
            ForEach(0..<columns, id: \.self) { c in
                VStack(alignment: .leading, spacing: 9) {
                    ForEach(pieces.indices.filter { $0 * columns / pieces.count == c }, id: \.self) { n in
                        VStack(alignment: .leading, spacing: 2) { Text(verbatim: pieces[n].id).font(.system(size: 8)).foregroundColor(.gray); pieces[n].view }
                    }
                }
            }
        }.padding(14).background(Color(nsColor: .windowBackgroundColor))
    }
}

@MainActor func save(_ folder: String) {
    NSApplication.shared.activate(ignoringOtherApps: true)
    try? FileManager.default.createDirectory(atPath: folder, withIntermediateDirectories: true)
    var sizes = ""
    for (page, pieces) in pages { for piece in pieces {
        let hosting = NSHostingView(rootView: piece.view.padding(6).background(Color(nsColor: .windowBackgroundColor)))
        let size = hosting.fittingSize
        sizes += "\(page)\t\(piece.id)\t\(size.width - 12)\t\(size.height - 12)\n"
        let window = KeyWindow(contentRect: NSRect(x: 100, y: 100, width: max(size.width, 10), height: max(size.height, 10)), styleMask: [.borderless], backing: .buffered, defer: false)
        window.appearance = NSAppearance(named: .aqua); window.contentView = hosting; window.makeKeyAndOrderFront(nil)
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.15))
        guard let rep = hosting.bitmapImageRepForCachingDisplay(in: hosting.bounds) else { continue }
        hosting.cacheDisplay(in: hosting.bounds, to: rep)
        try? rep.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: "\(folder)/\(page)-\(piece.id).png"))
        window.orderOut(nil)
    } }
    try? sizes.write(toFile: "\(folder)/sizes.tsv", atomically: true, encoding: .utf8)
    print(sizes)
}

@main struct Main {
    @MainActor static func main() {
        let app = NSApplication.shared, words = CommandLine.arguments.dropFirst().filter { !$0.hasPrefix("-") }
        app.setActivationPolicy(.regular)
        if words.first == "save", words.count > 1 { save(words[words.startIndex + 1]); exit(0) }
        let name = words.first ?? ProcessInfo.processInfo.environment["PAGE"] ?? "texts", pieces = pages.first { $0.0 == name }?.1 ?? pages[0].1
        let hosting = NSHostingView(rootView: Page(pieces: pieces, columns: name == "controls" ? 4 : name == "texts" ? 3 : 3))
        let window = NSWindow(contentRect: NSRect(origin: NSPoint(x: 60, y: 60), size: hosting.fittingSize), styleMask: [.titled, .closable], backing: .buffered, defer: false)
        window.title = name; window.appearance = NSAppearance(named: .aqua); window.contentView = hosting; window.center(); window.makeKeyAndOrderFront(nil)
        app.activate(ignoringOtherApps: true); app.run()
    }
}
