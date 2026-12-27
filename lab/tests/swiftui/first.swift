import SwiftUI
struct Row: Identifiable { let id: Int; var name: String }
struct Content: View {
    @State var text = "typed"
    @State var on = true
    @State var count = 0
    @State var value = 0.4
    let rows = (0..<40).map { Row(id: $0, name: "Row \($0)") }
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Heading").font(.title)
            HStack { Button("Count \(count)") { count += 1 }; Toggle("On", isOn: $on); Text(on ? "yes" : "no") }
            TextField("Name", text: $text)
            Slider(value: $value)
            ProgressView(value: value)
            Label("A label", systemImage: "star")
            Divider()
            ScrollView { VStack(alignment: .leading) { ForEach(rows) { r in Text(r.name) } } }.frame(height: 120)
        }.padding()
    }
}
@main struct First: App {
    var body: some Scene { WindowGroup("First") { Content() } }
}
