// effects.swift: what SwiftUI apps do to their views, in one window, to look at: shadows, masks, see-through groups, 3D, blur, colour effects.
// ARCHS=arm64 TAG=x ./suite/swiftapp.sh .../effects.swift "until Effects" "wait 1" "sharp full"
import SwiftUI

struct Cell<Content: View>: View {
    let name: String
    @ViewBuilder let content: Content
    var body: some View {
        VStack(spacing: 6) {
            content.frame(width: 150, height: 130)
            Text(name).font(.system(size: 12))
        }
    }
}

let warm = LinearGradient(gradient: Gradient(colors: [.pink, .orange]), startPoint: .top, endPoint: .bottom)
let cool = LinearGradient(gradient: Gradient(colors: [.blue, .purple]), startPoint: .leading, endPoint: .trailing)

struct Star: Shape {
    func path(in rect: CGRect) -> Path {
        var path = Path()
        for i in 0..<10 {
            let angle = -Double.pi / 2 + Double(i) * .pi / 5, radius = (i % 2 == 0 ? 0.5 : 0.21) * min(rect.width, rect.height)
            let point = CGPoint(x: rect.midX + radius * cos(angle), y: rect.midY + radius * sin(angle))
            if i == 0 { path.move(to: point) } else { path.addLine(to: point) }
        }
        path.closeSubpath()
        return path
    }
}

struct Overlapping: View {
    var body: some View {
        ZStack {
            Rectangle().fill(.blue).frame(width: 70, height: 70).offset(x: -20, y: -20)
            Rectangle().fill(.pink).frame(width: 70, height: 70).offset(x: 20, y: 20)
        }
    }
}

struct Page: View {
    var body: some View {
        VStack(spacing: 14) {
            HStack(spacing: 14) {
                Cell(name: "card with a shadow") {
                    RoundedRectangle(cornerRadius: 14).fill(.white).frame(width: 110, height: 90).shadow(color: .black.opacity(0.4), radius: 8, x: 0, y: 5)
                }
                Cell(name: "text with a shadow") {
                    Text("Aa").font(.system(size: 72)).foregroundColor(.blue).shadow(color: .black.opacity(0.6), radius: 3, x: 3, y: 5)
                }
                Cell(name: "a group's shadow") {
                    Overlapping().compositingGroup().shadow(color: .black.opacity(0.5), radius: 5, x: 0, y: 4)
                }
                Cell(name: "clipped to a circle") {
                    warm.overlay(Rectangle().fill(.white).frame(width: 60, height: 20)).clipShape(Circle()).overlay(Circle().stroke(.white, lineWidth: 4)).shadow(radius: 5)
                }
                Cell(name: "masked by a star") { cool.mask(Star()) }
            }
            HStack(spacing: 14) {
                Cell(name: "group half see-through") {
                    ZStack {
                        VStack(spacing: 8) { ForEach(0..<7) { _ in Rectangle().fill(.gray).frame(height: 8) } }
                        Overlapping().compositingGroup().opacity(0.5)
                    }
                }
                Cell(name: "turned in space") {
                    Text("3D").font(.system(size: 50)).foregroundColor(.white).frame(width: 110, height: 100).background(warm)
                        .rotation3DEffect(.degrees(50), axis: (x: 0, y: 1, z: 0), perspective: 0.6)
                }
                Cell(name: "turned and scaled") {
                    RoundedRectangle(cornerRadius: 12).fill(cool).frame(width: 90, height: 90).rotationEffect(.degrees(20)).scaleEffect(1.1)
                }
                Cell(name: "blurred") { Text("Blur").font(.system(size: 50)).blur(radius: 3) }
                Cell(name: "grey, turned colours") {
                    HStack { warm.grayscale(1); warm.hueRotation(.degrees(120)); warm.opacity(0.4) }
                }
            }
        }
        .padding(20)
        .background(Color(red: 0.93, green: 0.94, blue: 0.96))
    }
}

@main struct EffectsApp: App {
    var body: some Scene { WindowGroup("Effects") { Page() } }
}
