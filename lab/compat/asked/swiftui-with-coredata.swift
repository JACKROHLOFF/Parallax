// A SwiftUI view over a database, as Xcode's own template makes it: @FetchRequest, @SectionedFetchRequest, @ObservedObject, the context in the environment. No window is shown: the views only live in a hosting view.
import AppKit
import CoreData
import SwiftUI
setvbuf(stdout, nil, _IOLBF, 0)
@objc(Item) class Item: NSManagedObject, Identifiable { @NSManaged var title: String?; @NSManaged var kind: String? }
let entity = NSEntityDescription(); entity.name = "Item"; entity.managedObjectClassName = "Item"
entity.properties = ["title", "kind"].map { let a = NSAttributeDescription(); a.name = $0; a.attributeType = .stringAttributeType; a.isOptional = true; return a }
let model = NSManagedObjectModel(); model.entities = [entity]
let container = NSPersistentContainer(name: "Items", managedObjectModel: model); let store = NSPersistentStoreDescription(); store.type = NSInMemoryStoreType; container.persistentStoreDescriptions = [store]
container.loadPersistentStores { _, e in print("loaded \(e == nil)") }
let context = container.viewContext
@discardableResult func add(_ t: String, _ k: String) -> Item { let i = Item(context: context); i.title = t; i.kind = k; return i }
var said: [String] = []
func note(_ s: String) -> EmptyView { if said.last != s { said.append(s) }; return EmptyView() }
struct Row: View { @ObservedObject var item: Item; var body: some View { note("row \(item.title ?? "nil")"); Text(item.title ?? "") } }
struct Rows: View {
    @Environment(\.managedObjectContext) private var here
    @FetchRequest(sortDescriptors: [NSSortDescriptor(keyPath: \Item.title, ascending: true)], animation: .default) private var items: FetchedResults<Item>
    let take: (FetchedResults<Item>, Binding<FetchRequest<Item>.Configuration>) -> Void
    var body: some View { note("list \(items.map { $0.title ?? "nil" }.joined(separator: " ")) context \(here === context)"); let _ = take(items, $items); VStack { ForEach(items) { Row(item: $0) } } }
}
struct Wanted: View {
    @FetchRequest var items: FetchedResults<Item>
    init(_ kind: String) { _items = FetchRequest(entity: Item.entity(), sortDescriptors: [NSSortDescriptor(key: "title", ascending: false)], predicate: NSPredicate(format: "kind == %@", kind)) }
    var body: some View { note("wanted \(items.map { $0.title ?? "nil" }.joined(separator: " ")) of \(items.count)"); Text("\(items.count)") }
}
struct Parts: View {
    @SectionedFetchRequest(sectionIdentifier: \Item.kind, sortDescriptors: [SortDescriptor(\Item.kind), SortDescriptor(\Item.title, order: .reverse)]) private var parts: SectionedFetchResults<String?, Item>
    let take: (SectionedFetchResults<String?, Item>) -> Void
    var body: some View { note("parts " + parts.map { "\($0.id ?? "nil"):" + $0.map { $0.title ?? "nil" }.joined(separator: ",") }.joined(separator: " ")); let _ = take(parts); Text("\(parts.count)") }
}
final class Choice: ObservableObject { @Published var kind = "x" }
struct Chosen: View { @ObservedObject var choice: Choice; var body: some View { Wanted(choice.kind) } }
func show(_ what: String) { print("\(what):"); for s in said { print("  \(s)") }; said = [] }
let app = NSApplication.shared; app.setActivationPolicy(.prohibited)
var hosts: [NSView] = []
func host<V: View>(_ v: V) { let h = NSHostingView(rootView: v.environment(\.managedObjectContext, context)); h.frame = NSRect(x: 0, y: 0, width: 300, height: 300); h.layoutSubtreeIfNeeded(); hosts.append(h) }
func settle() { for _ in 0..<4 { RunLoop.main.run(until: Date().addingTimeInterval(0.05)); hosts.forEach { $0.needsLayout = true; $0.layoutSubtreeIfNeeded() } } }
let b = add("b", "x"); add("d", "y"); try! context.save()
var results: FetchedResults<Item>?, binding: Binding<FetchRequest<Item>.Configuration>?
host(Rows { results = $0; binding = $1 }); settle(); show("first")
add("a", "y"); settle(); show("inserted")
b.title = "e"; settle(); show("renamed, so it moves")
b.kind = "z"; settle(); show("another attribute")
print("sorted by \(results!.nsSortDescriptors.map { "\($0.key ?? "nil") \($0.ascending)" }) predicate \(results!.nsPredicate == nil) sort descriptors \(results!.sortDescriptors.count) indices \(results!.startIndex) \(results!.endIndex)")
results!.nsPredicate = NSPredicate(format: "kind == 'y'"); settle(); show("a predicate through the results")
binding!.wrappedValue.nsSortDescriptors = [NSSortDescriptor(key: "title", ascending: false)]; settle(); show("another order through the binding")
print("binding has predicate \(binding!.wrappedValue.nsPredicate?.predicateFormat ?? "nil")"); results!.nsPredicate = nil; settle(); show("no predicate"); hosts = []
let choice = Choice(); host(Chosen(choice: choice)); settle(); show("wanted x"); choice.kind = "y"; settle(); show("wanted y"); add("c", "y"); settle(); show("one more"); hosts = []
var parts: SectionedFetchResults<String?, Item>?; host(Parts { parts = $0 }); settle(); show("parts"); add("f", "a"); settle(); show("a new part"); context.delete(b); settle(); show("a part goes"); parts!.nsPredicate = NSPredicate(format: "title != 'd'"); settle(); show("parts with a predicate"); hosts = []
let empty = NSHostingView(rootView: Wanted("y")); empty.frame = NSRect(x: 0, y: 0, width: 100, height: 100); empty.layoutSubtreeIfNeeded(); show("no context given"); print("default context \(EnvironmentValues().managedObjectContext.persistentStoreCoordinator == nil)")
