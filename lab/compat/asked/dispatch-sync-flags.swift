// What queue.sync(flags:) does with each flag: the value, an error, and that the closure's own things are gone afterwards. macOS 27.3.1's answers in dispatch-sync-flags.macos.
import Dispatch
import Foundation

struct Failure: Error {}
final class Thing { deinit { print("  thing gone") } }
setvbuf(stdout, nil, _IOLBF, 0)
let flags: [(String, DispatchWorkItemFlags)] = [("none", []), ("barrier", .barrier), ("detached", .detached), ("assignCurrentContext", .assignCurrentContext), ("noQoS", .noQoS), ("inheritQoS", .inheritQoS), ("enforceQoS", .enforceQoS), ("barrier and inheritQoS", [.barrier, .inheritQoS])]
for (kind, queue) in [("serial", DispatchQueue(label: "a")), ("concurrent", DispatchQueue(label: "b", attributes: .concurrent)), ("global", DispatchQueue.global())] {
    for (name, flag) in flags {
        print("\(kind) \(name)")
        do { let thing = Thing(); let n = queue.sync(flags: flag) { () -> Int in withExtendedLifetime(thing) { 42 } }; print("  value \(n)") }
        do { try queue.sync(flags: flag) { throw Failure() }; print("  no error") } catch { print("  error \(type(of: error))") }
        let made: String = queue.sync(flags: flag) { String(repeating: "x", count: 40) }
        print("  text \(made.count)")
    }
}
