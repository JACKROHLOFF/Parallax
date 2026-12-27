// TARGET: 13.0
// The type behind "some View" of SwiftUI's functions whose body an app compiles into itself (@inlinable in the SDK's interface). The app has that
// type, its size and its fields built in; where ours is another one, the app's memory is overwritten, and nothing is reported missing. Found through
// Loop: strokeBorder answered the larger view of macOS 14. One line a function; the same lines are expected here and on macOS.
// Built for macOS 13 on purpose: then the older of two functions is called. On a Mac: swiftc -parse-as-library -target arm64-apple-macos13.0 opaque-types.swift
import AppKit
import SwiftUI

func t<V>(_ name: String, _ value: @autoclosure () -> V) { print(name, "=", String(reflecting: type(of: value()))) }

final class Model: ObservableObject {}
struct Key: LayoutValueKey { static let defaultValue = 0 }

@main struct Main {
    @MainActor static func main() {
        setvbuf(stdout, nil, _IOLBF, 0)
        let v = EmptyView(), c = Color.red, r = Rectangle(), rr = RoundedRectangle(cornerRadius: 4), s = StrokeStyle(lineWidth: 2)
        t("allowsHitTesting", v.allowsHitTesting(true)); t("contentShape", v.contentShape(r)); t("coordinateSpace", v.coordinateSpace(name: "a"))
        t("position point", v.position(.zero)); t("position x y", v.position(x: 1, y: 1)); t("hidden", v.hidden())
        t("projectionEffect", v.projectionEffect(.init())); t("transformEffect", v.transformEffect(.identity))
        t("style opacity", c.opacity(0.5)); t("foreground style opacity", ForegroundStyle().opacity(0.5)); t("buttonBorderShape", v.buttonBorderShape(.roundedRectangle))
        t("listRowInsets", v.listRowInsets(nil)); t("listRowBackground", v.listRowBackground(c)); t("deleteDisabled", v.deleteDisabled(true)); t("moveDisabled", v.moveDisabled(true))
        t("onDelete", ForEach(0..<1) { _ in EmptyView() }.onDelete { _ in }); t("onMove", ForEach(0..<1) { _ in EmptyView() }.onMove { _, _ in })
        t("menuIndicator", v.menuIndicator(.hidden)); t("onHover", v.onHover { _ in }); t("animation value", v.animation(.default, value: 1))
        t("animation", v.animation(.default)); t("equatable animation", c.animation(.default)); t("transition", v.transition(.opacity)); t("transaction", v.transaction { _ in })
        t("environmentObject", v.environmentObject(Model())); t("environment", v.environment(\.lineLimit, 1)); t("transformEnvironment", v.transformEnvironment(\.lineLimit) { _ in })
        t("controlSize", v.controlSize(.small)); t("disabled", v.disabled(true)); t("font", v.font(.body)); t("accentColor", v.accentColor(c)); t("colorScheme", v.colorScheme(.dark))
        t("foregroundColor", v.foregroundColor(c)); t("preferredColorScheme", v.preferredColorScheme(.dark)); t("scaledToFit", v.scaledToFit()); t("scaledToFill", v.scaledToFill())
        t("aspectRatio", v.aspectRatio(1, contentMode: .fit)); t("aspectRatio size", v.aspectRatio(CGSize(width: 1, height: 1), contentMode: .fit))
        t("fixedSize", v.fixedSize()); t("fixedSize both", v.fixedSize(horizontal: true, vertical: false)); t("gridCellColumns", v.gridCellColumns(2)); t("gridCellAnchor", v.gridCellAnchor(.top))
        t("gridCellUnsizedAxes", v.gridCellUnsizedAxes(.vertical)); t("gridColumnAlignment", v.gridColumnAlignment(.leading)); t("layoutValue", v.layoutValue(key: Key.self, value: 1))
        t("layoutPriority", v.layoutPriority(1)); t("frame", v.frame(width: 1)); t("frame flexible", v.frame(maxWidth: 1)); t("padding insets", v.padding(EdgeInsets())); t("padding edges", v.padding(.all, 1)); t("padding length", v.padding(1)); t("padding", v.padding())
        t("edgesIgnoringSafeArea", v.edgesIgnoringSafeArea(.all)); t("ignoresSafeArea", v.ignoresSafeArea()); t("safeAreaInset", v.safeAreaInset(edge: .top) { EmptyView() }); t("zIndex", v.zIndex(1))
        t("onAppear", v.onAppear {}); t("onDisappear", v.onDisappear {}); t("alignmentGuide", v.alignmentGuide(.leading) { _ in 0 })
        t("background view", v.background(EmptyView())); t("background color", v.background(c)); t("background builder", v.background { EmptyView() }); t("background plain", v.background()); t("background style", v.background(.tint))
        t("background in", v.background(in: r)); t("background style in", v.background(.tint, in: r)); t("background in shape", v.background(in: Circle().scale(1))); t("background style in shape", v.background(.tint, in: Circle().scale(1)))
        t("overlay view", v.overlay(EmptyView())); t("overlay color", v.overlay(c)); t("overlay builder", v.overlay { EmptyView() }); t("overlay style", v.overlay(.tint)); t("overlay style in", v.overlay(.tint, in: r)); t("border", v.border(c)); t("border style", v.border(.tint, width: 2))
        t("flipsForRightToLeft", v.flipsForRightToLeftLayoutDirection(true)); t("offset size", v.offset(.zero)); t("offset x y", v.offset(x: 1)); t("rotationEffect", v.rotationEffect(.zero)); t("rotation3DEffect", v.rotation3DEffect(.zero, axis: (0, 0, 1)))
        t("scaleEffect size", v.scaleEffect(CGSize(width: 1, height: 1))); t("scaleEffect", v.scaleEffect(1)); t("scaleEffect x y", v.scaleEffect(x: 1, y: 1)); t("mask", v.mask(r)); t("mask builder", v.mask { r })
        t("blendMode", v.blendMode(.color)); t("blur", v.blur(radius: 1)); t("brightness", v.brightness(1)); t("clipShape", v.clipShape(r)); t("clipped", v.clipped()); t("cornerRadius", v.cornerRadius(1))
        t("colorInvert", v.colorInvert()); t("colorMultiply", v.colorMultiply(c)); t("compositingGroup", v.compositingGroup()); t("contrast", v.contrast(1)); t("drawingGroup", v.drawingGroup()); t("grayscale", v.grayscale(1)); t("hueRotation", v.hueRotation(.zero)); t("luminanceToAlpha", v.luminanceToAlpha()); t("opacity", v.opacity(1)); t("saturation", v.saturation(1)); t("shadow", v.shadow(radius: 1))
        t("containerShape", v.containerShape(rr)); t("backgroundStyle", v.backgroundStyle(.tint)); t("foregroundStyle", v.foregroundStyle(.tint)); t("foregroundStyle 2", v.foregroundStyle(.tint, .red)); t("foregroundStyle 3", v.foregroundStyle(.tint, .red, .blue)); t("style shadow", c.shadow(.drop(radius: 1))); t("style in", c.in(.zero))
        t("tint color", v.tint(c)); t("tint style", v.tint(.primary)); t("id", v.id(1)); t("tag", v.tag(1)); t("symbolRenderingMode", v.symbolRenderingMode(.palette)); t("symbolVariant", v.symbolVariant(.fill)); t("imageScale", v.imageScale(.large))
        t("lineLimit", v.lineLimit(1)); t("lineLimit range", v.lineLimit(1...2)); t("multilineTextAlignment", v.multilineTextAlignment(.center)); t("truncationMode", v.truncationMode(.head)); t("lineSpacing", v.lineSpacing(1)); t("allowsTightening", v.allowsTightening(true)); t("minimumScaleFactor", v.minimumScaleFactor(1)); t("textCase", v.textCase(.uppercase))
        t("preference", v.preference(key: CGSizeKey.self, value: .zero)); t("transformPreference", v.transformPreference(CGSizeKey.self) { _ in }); t("onPreferenceChange", v.onPreferenceChange(CGSizeKey.self) { _ in }); t("overlayPreferenceValue", v.overlayPreferenceValue(CGSizeKey.self) { _ in EmptyView() }); t("backgroundPreferenceValue", v.backgroundPreferenceValue(CGSizeKey.self) { _ in EmptyView() }); t("anchorPreference", v.anchorPreference(key: CGSizeKey.self, value: .bounds) { _ in .zero })
        t("onChange", v.onChange(of: 1) { _ in }); t("onReceive", v.onReceive(Model().objectWillChange) { _ in }); t("onTapGesture", v.onTapGesture {}); t("onLongPressGesture", v.onLongPressGesture {}); t("gesture", v.gesture(TapGesture())); t("highPriorityGesture", v.highPriorityGesture(TapGesture())); t("simultaneousGesture", v.simultaneousGesture(TapGesture()))
        t("task", v.task {}); t("matchedGeometryEffect", v.matchedGeometryEffect(id: 1, in: Namespace().wrappedValue)); t("help", v.help("a")); t("labelsHidden", v.labelsHidden()); t("focusable", v.focusable()); t("focusedValue", v.focusedValue(\.number, 1)); t("contextMenu", v.contextMenu { EmptyView() }); t("popover", v.popover(isPresented: .constant(false)) { EmptyView() }); t("sheet", v.sheet(isPresented: .constant(false)) { EmptyView() })
        t("buttonStyle", v.buttonStyle(.plain)); t("listStyle", v.listStyle(.sidebar)); t("textFieldStyle", v.textFieldStyle(PlainTextFieldStyle())); t("toggleStyle", v.toggleStyle(.switch)); t("pickerStyle", v.pickerStyle(.menu)); t("menuStyle", v.menuStyle(.borderlessButton)); t("progressViewStyle", v.progressViewStyle(.linear)); t("formStyle", v.formStyle(.grouped)); t("groupBoxStyle", v.groupBoxStyle(.automatic)); t("labelStyle", v.labelStyle(.iconOnly)); t("navigationTitle", v.navigationTitle("a")); t("toolbar", v.toolbar { EmptyView() }); t("keyboardShortcut", v.keyboardShortcut("a")); t("searchable", v.searchable(text: .constant("")))
        t("badge", v.badge(1)); t("swipeActions", v.swipeActions { EmptyView() }); t("draggable", v.onDrag { NSItemProvider() }); t("onDrop", v.onDrop(of: ["a"], isTargeted: nil) { _ in false }); t("accessibilityLabel", v.accessibilityLabel(Text("a"))); t("accessibilityHidden", v.accessibilityHidden(true)); t("accessibilityElement", v.accessibilityElement()); t("redacted", v.redacted(reason: .placeholder)); t("unredacted", v.unredacted()); t("statusBar", v.presentedWindowStyle(.hiddenTitleBar)); t("defaultAppStorage", v.defaultAppStorage(.standard)); t("textSelection", v.textSelection(.enabled)); t("scrollDisabled", v.scrollDisabled(true)); t("scrollContentBackground", v.scrollContentBackground(.hidden)); t("scrollIndicators", v.scrollIndicators(.hidden)); t("monospacedDigit", v.monospacedDigit()); t("bold", v.bold()); t("fontWeight", v.fontWeight(.bold)); t("kerning", v.kerning(1)); t("underline", v.underline())
        t("fill", r.fill(c)); t("fill plain", r.fill()); t("stroke style", r.stroke(c, style: s)); t("stroke", r.stroke(c, lineWidth: 1)); t("shape stroke style", r.stroke(style: s)); t("shape stroke", r.stroke(lineWidth: 1))
        t("strokeBorder style", r.strokeBorder(c, style: s)); t("strokeBorder plain style", r.strokeBorder(style: s)); t("strokeBorder", r.strokeBorder(c, lineWidth: 1)); t("strokeBorder plain", r.strokeBorder(lineWidth: 1)); t("strokeBorder rounded", rr.strokeBorder(c)); t("strokeBorder circle", Circle().strokeBorder(c)); t("strokeBorder capsule", Capsule().strokeBorder(c)); t("strokeBorder ellipse", Ellipse().strokeBorder(c))
        t("trim", r.trim(from: 0, to: 1)); t("shape size", r.size(.zero)); t("shape size w h", r.size(width: 1, height: 1)); t("shape scale", r.scale(1)); t("shape rotation", r.rotation(.zero)); t("shape offset", r.offset(x: 1)); t("shape transform", r.transform(.identity))
        t("inset rectangle", r.inset(by: 1)); t("inset rounded", rr.inset(by: 1)); t("inset circle", Circle().inset(by: 1)); t("inset capsule", Capsule().inset(by: 1)); t("inset ellipse", Ellipse().inset(by: 1)); t("inset container", ContainerRelativeShape().inset(by: 1)); t("inset offset", r.inset(by: 1).offset(x: 1)); t("inset rotated", rr.rotation(.zero).inset(by: 1))
        print("done")
    }
}

struct CGSizeKey: PreferenceKey { static let defaultValue = CGSize.zero; static func reduce(value: inout CGSize, nextValue: () -> CGSize) {} }
struct Number: FocusedValueKey { typealias Value = Int }
extension FocusedValues { var number: Int? { get { self[Number.self] } set { self[Number.self] = newValue } } }
