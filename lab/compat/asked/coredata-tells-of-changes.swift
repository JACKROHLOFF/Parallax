import Combine
import CoreData
setvbuf(stdout, nil, _IOLBF, 0)
let entity = NSEntityDescription(); entity.name = "Note"; entity.managedObjectClassName = "NSManagedObject"
let a = NSAttributeDescription(); a.name = "title"; a.attributeType = .stringAttributeType; a.isOptional = true; let b = NSAttributeDescription(); b.name = "n"; b.attributeType = .integer64AttributeType; b.isOptional = true
entity.properties = [a, b]
let model = NSManagedObjectModel(); model.entities = [entity]
let co = NSPersistentStoreCoordinator(managedObjectModel: model); _ = try! co.addPersistentStore(ofType: NSInMemoryStoreType, configurationName: nil, at: nil)
let v = NSManagedObjectContext(concurrencyType: .mainQueueConcurrencyType); v.persistentStoreCoordinator = co
let o = NSEntityDescription.insertNewObject(forEntityName: "Note", into: v); var log: [String] = []
let keep = o.objectWillChange.sink { log.append("\(o.value(forKey: "title") ?? "nil")\(o.hasChanges ? "*" : "")") }
let n = NotificationCenter.default.addObserver(forName: .NSManagedObjectContextObjectsDidChange, object: v, queue: nil) { x in log.append("DID" + (x.userInfo?.keys.map { "\($0)" }.filter { !$0.contains("managed") }.sorted().joined(separator: ",") ?? "")) }
func say(_ s: String) { print("\(s): \(log)"); log = [] }
say("inserted, subscribed"); v.processPendingChanges(); say("pending"); try! v.save(); say("saved")
o.setValue("a", forKey: "title"); say("set"); o.setValue("b", forKey: "title"); o.setValue(1, forKey: "n"); say("set twice more"); v.processPendingChanges(); say("pending")
v.processPendingChanges(); say("pending again"); try! v.save(); say("saved")
o.setValue("c", forKey: "title"); v.rollback(); say("set and rolled back"); v.refresh(o, mergeChanges: false); say("refreshed"); _ = o.value(forKey: "title"); say("fault fired")
o.setPrimitiveValue("d", forKey: "title"); v.processPendingChanges(); say("primitive"); o.willChangeValue(forKey: "title"); o.didChangeValue(forKey: "title"); v.processPendingChanges(); say("will and did")
let o2 = NSEntityDescription.insertNewObject(forEntityName: "Note", into: v); v.processPendingChanges(); say("another inserted"); o2.setValue("z", forKey: "title"); v.processPendingChanges(); say("another changed")
let c2 = NSManagedObjectContext(concurrencyType: .privateQueueConcurrencyType); c2.persistentStoreCoordinator = co; try! v.save(); log = []
let m = NotificationCenter.default.addObserver(forName: .NSManagedObjectContextDidSave, object: c2, queue: nil) { x in v.mergeChanges(fromContextDidSave: x) }
c2.performAndWait { let k = try! c2.existingObject(with: o.objectID); k.setValue("other", forKey: "title"); try! c2.save() }; say("merged from another context"); v.processPendingChanges(); say("pending")
o.setValue("e", forKey: "title"); RunLoop.main.run(until: Date().addingTimeInterval(0.1)); say("set, run loop"); v.delete(o); say("deleted"); v.processPendingChanges(); say("pending"); try! v.save(); say("saved")
