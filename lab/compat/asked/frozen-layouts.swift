// How the frozen SwiftUI types lie in memory that layouts/layout.swift can't make by their names, because their arguments have to be of a certain kind.
// An app has these layouts compiled into it. The first one looked at (_OverlayPreferenceModifier, 16 bytes too small) ended an app at its start.
// Each line: type, size, stride, alignment, unused patterns (they decide how Optional and if/else pack it), fields with their places. swiftc (leave out a line that does not compile)
import SwiftUI
import Combine

struct K: PreferenceKey { static var defaultValue = 0; static func reduce(value: inout Int, nextValue: () -> Int) {} }
struct T: _ViewTraitKey { static var defaultValue = 0 }
struct E: EnvironmentKey { static var defaultValue = 0 }
struct R: TextRenderer { func draw(layout: Text.Layout, in ctx: inout GraphicsContext) {} }
final class M: ObservableObject { @Published var n = 0 }

func tell<V>(_ name: String, _ type: V.Type) {
    let at = unsafeBitCast(type as Any.Type, to: UnsafeRawPointer.self)
    let witnesses = at.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
    var places = ""
    if at.load(as: Int.self) == 0x200 {
        let description = UnsafeRawPointer(bitPattern: at.load(fromByteOffset: 8, as: UInt.self) & 0x7fff_ffff_ffff)!
        let count = Int(description.load(fromByteOffset: 20, as: UInt32.self)), first = Int(description.load(fromByteOffset: 24, as: UInt32.self))
        let far = description.load(fromByteOffset: 16, as: Int32.self)
        for i in 0..<(first == 0 || far == 0 ? 0 : count) {
            let entry = description + 16 + Int(far) + 16 + i * 12 + 8
            let name = String(cString: (entry + Int(entry.load(as: Int32.self))).assumingMemoryBound(to: CChar.self))
            places += " \(name)@\(at.load(fromByteOffset: first * 8 + i * 4, as: UInt32.self))"
        }
    }
    print(name, MemoryLayout<V>.size, MemoryLayout<V>.stride, MemoryLayout<V>.alignment, "unused", witnesses.load(fromByteOffset: 84, as: UInt32.self), places)
}

@main struct Asked {
    static func main() {
        tell("overlayPreference", _OverlayPreferenceModifier<K, Text>.self)
        tell("backgroundPreference", _BackgroundPreferenceModifier<K, Text>.self)
        tell("anchorWriting", _AnchorWritingModifier<CGRect, K>.self)
        tell("anchorTransform", _AnchorTransformModifier<CGRect, K>.self)
        tell("preferenceWriting", _PreferenceWritingModifier<K>.self)
        tell("preferenceTransform", _PreferenceTransformModifier<K>.self)
        tell("preferenceAction", _PreferenceActionModifier<K>.self)
        tell("preferenceReading", _PreferenceReadingView<K, Text>.self)
        tell("delayedPreference", _DelayedPreferenceView<K, Text>.self)
        tell("traitWriting", _TraitWritingModifier<T>.self)
        tell("ignoredByLayout", _IgnoredByLayoutEffect<_OffsetEffect>.self)
        tell("environmentWriting", _EnvironmentKeyWritingModifier<Font?>.self)
        tell("environmentTransform", _EnvironmentKeyTransformModifier<Bool>.self)
        tell("subscription", SubscriptionView<PassthroughSubject<Int, Never>, Text>.self)
        tell("observed", ObservedObject<M>.self)
        tell("observed wrapper", ObservedObject<M>.Wrapper.self)
        tell("environmentObject", EnvironmentObject<M>.self)
        tell("environmentObject wrapper", EnvironmentObject<M>.Wrapper.self)
        tell("stateObject", StateObject<M>.self)
        tell("state", State<Int>.self)
        tell("binding", Binding<Int>.self)
        tell("environment", Environment<Int>.self)
        tell("simultaneous", SimultaneousGesture<TapGesture, DragGesture>.self)
        tell("exclusive", ExclusiveGesture<TapGesture, DragGesture>.self)
        tell("sequence", SequenceGesture<TapGesture, DragGesture>.self)
        tell("gestureState", GestureStateGesture<DragGesture, Int>.self)
        tell("valueAction", _ValueActionModifier<Int>.self)
        tell("appearance", _AppearanceActionModifier.self)
        tell("task", _TaskModifier.self)
        tell("conditional", _ConditionalContent<Text, Image>.self)
        tell("optional text", Text?.self)
        tell("optional image", Image?.self)
        tell("optional color", Color?.self)
        tell("optional button", Button<Text>?.self)
        tell("optional frame", ModifiedContent<Image, _FrameLayout>?.self)
        tell("optional font", ModifiedContent<Image, _EnvironmentKeyWritingModifier<Font?>>?.self)
        tell("optional style", ModifiedContent<Image, _ForegroundStyleModifier<Color>>?.self)
        tell("optional aspect", ModifiedContent<Image, _AspectRatioLayout>?.self)
        tell("optional shape", _ShapeView<RoundedRectangle, Color>?.self)
        tell("stroke", StrokeShapeView<Circle, Color, EmptyView>.self)
        tell("fill", FillShapeView<Circle, Color, EmptyView>.self)
        if #available(macOS 14, *) {
            tell("textRenderer", _TextRendererViewModifier<R>.self)
        }
        if #available(macOS 15, *) { tell("window drag", WindowDragGesture.self) }
    }
}
