// CoreData through its Swift functions, as an app uses it: a model in code, a store in a file, save, open again, ask, change, delete, on the main and on a background context
import Combine
import CoreData
import Foundation
setvbuf(stdout, nil, _IOLBF, 0)
func say(_ s: String) { print(s) }
func why(_ e: Error) -> String { let n = e as NSError; return "\(n.domain) \(n.code)" }
let entity = NSEntityDescription(); entity.name = "Note"; entity.managedObjectClassName = "NSManagedObject"
func attribute(_ n: String, _ t: NSAttributeType, _ d: Any? = nil) -> NSAttributeDescription { let a = NSAttributeDescription(); a.name = n; a.attributeType = t; a.isOptional = true; a.defaultValue = d; return a }
entity.properties = [attribute("title", .stringAttributeType), attribute("weight", .integer64AttributeType, 7), attribute("when", .dateAttributeType), attribute("rating", .doubleAttributeType), attribute("done", .booleanAttributeType, false)]
let model = NSManagedObjectModel(); model.entities = [entity]
let folder = FileManager.default.temporaryDirectory.appendingPathComponent("cd-\(getpid())"); try! FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
let file = folder.appendingPathComponent("notes.sqlite")
func open() -> NSPersistentContainer {
    let c = NSPersistentContainer(name: "Notes", managedObjectModel: model); c.persistentStoreDescriptions = [NSPersistentStoreDescription(url: file)]
    c.loadPersistentStores { d, e in say("loaded \(d.type) \(d.url!.lastPathComponent) \(e.map(why) ?? "no error")") }; return c
}
func titles(_ r: NSFetchRequest<NSManagedObject>, _ c: NSManagedObjectContext) -> String { do { return try c.fetch(r).map { "\($0.value(forKey: "title") ?? "nil")/\($0.value(forKey: "weight") ?? "nil")" }.joined(separator: " ") } catch { return why(error) } }
func request(_ p: NSPredicate? = nil) -> NSFetchRequest<NSManagedObject> { let r = NSFetchRequest<NSManagedObject>(entityName: "Note"); r.predicate = p; r.sortDescriptors = [NSSortDescriptor(key: "title", ascending: true)]; return r }
do {
    let c = open(), v = c.viewContext
    say("empty \((try? v.count(for: request())) ?? -1) '\(titles(request(), v))'")
    for (i, t) in ["pear", "apple", "fig"].enumerated() { let n = NSEntityDescription.insertNewObject(forEntityName: "Note", into: v); n.setValue(t, forKey: "title"); if i > 0 { n.setValue(i * 10, forKey: "weight") }; n.setValue(Date(timeIntervalSinceReferenceDate: Double(i) * 1000.5), forKey: "when"); n.setValue(1.5 * Double(i), forKey: "rating") }
    say("unsaved changes \(v.hasChanges) inserted \(v.insertedObjects.count) '\(titles(request(), v))'")
    do { try v.save(); say("saved, changes \(v.hasChanges)") } catch { say("save: \(why(error))") }
    say("temporary ids \(((try? v.fetch(request())) ?? []).filter { $0.objectID.isTemporaryID }.count)")
}
do {
    let c = open(), v = c.viewContext
    say("again \((try? v.count(for: request())) ?? -1) '\(titles(request(), v))'")
    say("asked \(titles(request(NSPredicate(format: "title BEGINSWITH 'a' OR weight == 20")), v)) | \(titles(request(NSPredicate(format: "weight > %d", 8)), v)) | \(titles(request(NSPredicate(format: "title CONTAINS[cd] 'EA'")), v)) | \(titles(request(NSPredicate(format: "title IN %@", ["fig", "kiwi"])), v))")
    let few = request(); few.fetchLimit = 1; few.fetchOffset = 1; say("limit \(titles(few, v))")
    let down = request(); down.sortDescriptors = [NSSortDescriptor(key: "weight", ascending: false)]; say("by size \(titles(down, v))")
    let first = try! v.fetch(request())[0]; say("values \(first.value(forKey: "when") as? Date == Date(timeIntervalSinceReferenceDate: 1000.5)) \(first.value(forKey: "rating") ?? "nil") \(first.value(forKey: "done") ?? "nil")")
    say("performAndWait \(v.performAndWait { 6 * 7 })"); do { _ = try v.performAndWait { throw CocoaError(.fileNoSuchFile) }; say("no error") } catch { say("threw \(why(error))") }
    first.setValue("apricot", forKey: "title"); say("updated \(v.updatedObjects.count)"); v.rollback(); say("rolled back \(first.value(forKey: "title") ?? "nil")")
    first.setValue("avocado", forKey: "title"); v.delete(try! v.fetch(request(NSPredicate(format: "title == 'fig'")))[0]); say("deleted \(v.deletedObjects.count) '\(titles(request(), v))'"); do { try v.save() } catch { say(why(error)) }
    let sem = DispatchSemaphore(value: 0)
    Task.detached {
        let b = c.newBackgroundContext()
        let n = await b.perform { () -> Int in let o = NSEntityDescription.insertNewObject(forEntityName: "Note", into: b); o.setValue("kiwi", forKey: "title"); try? b.save(); return (try? b.count(for: request())) ?? -1 }
        say("background \(n)"); let k = await c.performBackgroundTask { x in titles(request(), x) }; say("task '\(k)'"); let e = await b.perform(schedule: .enqueued) { 5 }; say("enqueued \(e)")
        do { try await b.perform { throw CocoaError(.fileLocking) } } catch { say("async threw \(why(error))") }
        sem.signal()
    }
    if sem.wait(timeout: .now() + 8) == .timedOut { say("background: NEVER FINISHED") }
    say("the main context sees \(titles(request(), v))")
    let watched = try! v.fetch(request())[0]; var told: [String] = []; let keep = watched.objectWillChange.sink { told.append("\(watched.value(forKey: "title") ?? "nil")") }
    watched.setValue("banana", forKey: "title"); say("told \(told)"); watched.setValue("banana", forKey: "title"); watched.setValue(3, forKey: "weight"); say("told \(told)"); v.processPendingChanges(); say("after pending \(told.count)"); v.rollback(); say("after rollback \(told.count)"); keep.cancel()
    say("types \(entity.attributesByName["title"]!.type == .string) \(entity.attributesByName["weight"]!.type.rawValue.rawValue)"); let e = NSExpressionDescription(); say("result \(e.resultType.rawValue.rawValue)"); e.resultType = .double; say("result \(e.expressionResultType.rawValue)")
    say("coordinator \(c.persistentStoreCoordinator.performAndWait { 8 }) id \(c.persistentStoreCoordinator.managedObjectID(for: watched.objectID.uriRepresentation().absoluteString) == watched.objectID) \(c.persistentStoreCoordinator.managedObjectID(for: "x-coredata://nothing/Note/p1") == nil)")
    say("untyped \((try? v.fetch(NSFetchRequest<any NSFetchRequestResult>(entityName: "Note")).count) ?? -1) queue \(NSManagedObjectContext(.privateQueue).concurrencyType.rawValue)")
    say("folder \(NSPersistentContainer.defaultDirectoryURL().lastPathComponent.isEmpty ? "none" : "some")"); say("\(NSManagedObjectContext.didSaveObjectsNotification.rawValue) \(NSManagedObjectContext.NotificationKey.insertedObjects.rawValue) \(CocoaError.Code.persistentStoreOperation.rawValue)")
}
do { let s = NSPersistentStoreCoordinator(managedObjectModel: model); do { let p = try s.addPersistentStore(type: .sqlite, at: file); say("store \(p.type)"); say("metadata \(try NSPersistentStoreCoordinator.metadataForPersistentStore(type: .sqlite, at: file).keys.sorted())"); try s.remove(p); try s.destroyPersistentStore(at: file, type: .sqlite); say("destroyed") } catch { say(why(error)) } }
try? FileManager.default.removeItem(at: folder)
