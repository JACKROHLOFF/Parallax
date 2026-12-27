// What ConcentricRectangle draws where nothing contains it, and how its corner styles compare. swiftc
import SwiftUI
func say(_ n: String, _ p: Path) { print(n, p.boundingRect, p.description.split(separator: " ").compactMap { Double($0) != nil ? String(format: "%.2f", Double($0)!) : String($0) }.joined(separator: " ")) }
@main struct Asked { static func main() {
  let r = CGRect(x: 0, y: 0, width: 100, height: 60)
  typealias C = ConcentricRectangle; typealias S = Edge.Corner.Style
  say("plain", C().path(in: r)); say("fixed 10", C(corners: .fixed(10)).path(in: r)); say("fixed 10 uniform", C(corners: .fixed(10), isUniform: true).path(in: r)); say("fixed 50", C(corners: .fixed(50)).path(in: r)); say("fixed -5", C(corners: .fixed(-5)).path(in: r))
  say("concentric", C(corners: .concentric).path(in: r)); say("minimum 12", C(corners: .concentric(minimum: .fixed(12))).path(in: r)); say("minimum nil", C(corners: .concentric(minimum: nil)).path(in: r))
  say("top", C(uniformTopCorners: .fixed(8), uniformBottomCorners: .fixed(0)).path(in: r)); say("one", C(topLeadingCorner: .fixed(20), topTrailingCorner: .fixed(5)).path(in: r)); say("rounded 10", RoundedRectangle(cornerRadius: 10).path(in: r)); say("uneven 20 5", UnevenRoundedRectangle(topLeadingRadius: 20, topTrailingRadius: 5).path(in: r))
  print("equal", S.concentric == .concentric(minimum: nil), S.fixed(3) == .fixed(3), S.fixed(3) == .concentric, S.concentric(minimum: .fixed(3)) == .fixed(3)); print("same as uneven", C(topLeadingCorner: .fixed(20), topTrailingCorner: .fixed(5)).path(in: r) == UnevenRoundedRectangle(topLeadingRadius: 20, topTrailingRadius: 5).path(in: r), C(corners: .fixed(10)).path(in: r) == UnevenRoundedRectangle(topLeadingRadius: 10, bottomLeadingRadius: 10, bottomTrailingRadius: 10, topTrailingRadius: 10).path(in: r))
  print(S.fixed(3), S.concentric(minimum: .fixed(2)))
  print("animatable", C(corners: .fixed(10)).animatableData, C(corners: .fixed(10)).animatableData.magnitudeSquared, C().animatableData == .zero)
} }
