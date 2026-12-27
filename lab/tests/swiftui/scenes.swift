import SwiftUI
import Foundation
import AppKit

func say(_ text: String) { print("SCENES \(text)"); fflush(stdout) }

struct Chunky: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.padding(8).background(configuration.isPressed ? Color.red : Color.green)
    }
}
struct Content: View {
    @Environment(\.openWindow) var openWindow
    @Environment(\.scenePhase) var phase
    @State var count = 0
    @State var hovering = false
    var body: some View {
        VStack(spacing: 10) {
            Text("Count \(count)").font(.title)
            Button("Chunky") { count += 1; say("chunky \(count)") }.buttonStyle(Chunky())
            Button("Default") { say("default") }.keyboardShortcut(.defaultAction)
            Button("Prominent") { say("prominent") }.buttonStyle(.borderedProminent)
            Button("Plain") { say("plain") }.buttonStyle(.plain)
            Button("Open About") { openWindow(id: "about") }
            Button("Open Number") { openWindow(value: 42) }
            Text(hovering ? "inside" : "outside").onHover { hovering = $0; say("hover \($0)") }.help("A tip")
        }
        .padding(30)
        .navigationTitle("Counted \(count)")
        .onChange(of: phase) { _, new in say("phase \(new)") }
    }
}
struct About: View {
    @Environment(\.dismiss) var dismiss
    var body: some View { VStack { Text("About this"); Button("Done") { say("dismiss"); dismiss() }.keyboardShortcut(.cancelAction) }.frame(width: 260, height: 120) }
}
final class Delegate: NSObject, NSApplicationDelegate {
    func applicationDidFinishLaunching(_ n: Notification) { say("launched menus=\(NSApp.mainMenu?.items.map(\.title) ?? [])") }
}
@main struct Scenes: App {
    @NSApplicationDelegateAdaptor(Delegate.self) var delegate
    @State var flag = false
    var body: some Scene {
        WindowGroup("First") { Content() }
            .defaultSize(width: 420, height: 380)
            .commands {
                CommandGroup(after: .appInfo) { Button("Check for Updates…") { say("updates") } }
                CommandMenu("Tools") {
                    Button("Run") { say("run") }.keyboardShortcut("r")
                    Toggle("Flag", isOn: $flag)
                    Divider()
                    Button("Off") {}.disabled(true)
                }
            }
        Window("About Scenes", id: "about") { About() }.windowResizability(.contentSize)
        WindowGroup(for: Int.self) { $number in Text("Number \(number ?? -1)").padding() }
        Settings { Text("Settings here").frame(width: 300, height: 100) }
        MenuBarExtra("Extra") { Button("Extra item") { say("extra") } }
    }
}
