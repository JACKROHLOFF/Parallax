// The part of XCTest that Swift's open Foundation tests use, written for the compatibility lab after the public documentation
// (https://developer.apple.com/documentation/xctest). It is compiled into the test program itself, in place of `import XCTest`.
//
// The program runs its tests one after another in a child of itself. A child that dies or hangs costs one test: the parent
// writes down which one and starts the next child behind it. One line per test:  RESULT <tab> class.test <tab> what was wrong

@_exported import Darwin
@_exported import Foundation

struct XCTSkip: Error {
    let message: String?
    init(_ message: @autoclosure () -> String? = nil, file: StaticString = #file, line: UInt = #line) { self.message = message() }
}
struct XCTestErrorWhileUnwrappingOptional: Error {}

enum Record {
    static let lock = NSLock()
    static var failures: [String] = []
    static func fail(_ kind: String, _ what: String, _ message: String, _ file: StaticString, _ line: UInt) {
        let name = "\(file)".split(separator: "/").last.map(String.init) ?? ""
        lock.lock()
        failures.append("\(name):\(line) \(kind)\(what.isEmpty ? "" : ": " + what)\(message.isEmpty ? "" : " - " + message)")
        lock.unlock()
    }
}

class XCTest: NSObject {
    class func setUp() {}
    class func tearDown() {}
    func setUp() {}
    func tearDown() {}
    func setUpWithError() throws {}
    func tearDownWithError() throws {}
}

class XCTestExpectation: NSObject {
    let expectationDescription: String
    var isInverted = false
    var assertForOverFulfill = false
    var expectedFulfillmentCount = 1
    fileprivate let state = NSCondition()
    fileprivate var count = 0
    fileprivate var cleanUp: (() -> Void)?
    init(description: String) { expectationDescription = description }
    func fulfill() {
        state.lock()
        count += 1
        let tooOften = assertForOverFulfill && count > expectedFulfillmentCount
        state.unlock()
        if tooOften { Record.fail("expectation", expectationDescription, "fulfilled too often", #file, #line) }
        CFRunLoopWakeUp(CFRunLoopGetMain())
    }
    fileprivate var isFulfilled: Bool {
        state.lock()
        defer { state.unlock() }
        return count >= expectedFulfillmentCount
    }
}

class XCTestCase: XCTest {
    var continueAfterFailure = true
    var name = ""
    fileprivate var expectations: [XCTestExpectation] = []
    fileprivate var teardownBlocks: [() -> Void] = []
    required override init() { super.init() }

    func expectation(description: String) -> XCTestExpectation {
        let made = XCTestExpectation(description: description)
        made.assertForOverFulfill = true
        expectations.append(made)
        return made
    }
    func expectation(forNotification name: Notification.Name, object: Any?, notificationCenter: NotificationCenter = .default,
                     handler: ((Notification) -> Bool)? = nil) -> XCTestExpectation {
        let made = XCTestExpectation(description: "notification \(name.rawValue)")
        let token = notificationCenter.addObserver(forName: name, object: object, queue: nil) { note in
            if handler?(note) ?? true { made.fulfill() }
        }
        made.cleanUp = { notificationCenter.removeObserver(token) }
        expectations.append(made)
        return made
    }
    func addTeardownBlock(_ block: @escaping () -> Void) { teardownBlocks.append(block) }

    fileprivate func wait(_ all: [XCTestExpectation], _ timeout: TimeInterval, _ file: StaticString, _ line: UInt) -> Error? {
        let end = Date(timeIntervalSinceNow: timeout)
        let wanted = all.filter { !$0.isInverted }, unwanted = all.filter { $0.isInverted }
        while Date() < end {
            if unwanted.contains(where: { $0.isFulfilled }) { break }
            if unwanted.isEmpty && wanted.allSatisfy({ $0.isFulfilled }) { break }
            _ = RunLoop.current.run(mode: .default, before: min(end, Date(timeIntervalSinceNow: 0.01)))
        }
        all.forEach { $0.cleanUp?() }
        expectations.removeAll { one in all.contains { $0 === one } }
        let missing = wanted.filter { !$0.isFulfilled }.map { $0.expectationDescription }
        let wrong = unwanted.filter { $0.isFulfilled }.map { $0.expectationDescription }
        if !missing.isEmpty { Record.fail("wait", "never came: " + missing.joined(separator: ", "), "", file, line) }
        if !wrong.isEmpty { Record.fail("wait", "should not have come: " + wrong.joined(separator: ", "), "", file, line) }
        return missing.isEmpty && wrong.isEmpty ? nil : NSError(domain: "XCTest", code: 0, userInfo: nil)
    }
    func waitForExpectations(timeout: TimeInterval, file: StaticString = #file, line: UInt = #line, handler: ((Error?) -> Void)? = nil) {
        let error = wait(expectations, timeout, file, line)
        handler?(error)
    }
    func wait(for all: [XCTestExpectation], timeout: TimeInterval, enforceOrder: Bool = false, file: StaticString = #file, line: UInt = #line) {
        _ = wait(all, timeout, file, line)
    }
    func measure(_ block: () -> Void) { block() }
}

// MARK: Assertions

private func evaluate(_ kind: String, _ message: () -> String, _ file: StaticString, _ line: UInt, _ test: () throws -> String?) {
    do {
        if let wrong = try test() { Record.fail(kind, wrong, message(), file, line) }
    } catch {
        Record.fail(kind, "threw \(error)", message(), file, line)
    }
}
private func short(_ value: Any) -> String {
    let text = "\(value)"
    return text.count > 200 ? String(text.prefix(200)) + "..." : text
}
func XCTFail(_ message: String = "", file: StaticString = #file, line: UInt = #line) { Record.fail("fail", "", message, file, line) }
func XCTAssert(_ value: @autoclosure () throws -> Bool, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("assert", message, file, line) { try value() ? nil : "false" }
}
func XCTAssertTrue(_ value: @autoclosure () throws -> Bool, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("true", message, file, line) { try value() ? nil : "false" }
}
func XCTAssertFalse(_ value: @autoclosure () throws -> Bool, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("false", message, file, line) { try value() ? "true" : nil }
}
func XCTAssertNil(_ value: @autoclosure () throws -> Any?, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("nil", message, file, line) { try value().map { short($0) } }
}
func XCTAssertNotNil(_ value: @autoclosure () throws -> Any?, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("not nil", message, file, line) { try value() == nil ? "nil" : nil }
}
func XCTAssertEqual<T: Equatable>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "",
                                  file: StaticString = #file, line: UInt = #line) {
    evaluate("equal", message, file, line) {
        let x = try a(), y = try b()
        return x == y ? nil : "\(short(x)) | \(short(y))"
    }
}
func XCTAssertNotEqual<T: Equatable>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "",
                                     file: StaticString = #file, line: UInt = #line) {
    evaluate("not equal", message, file, line) {
        let x = try a(), y = try b()
        return x != y ? nil : short(x)
    }
}
func XCTAssertEqual<T: FloatingPoint>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, accuracy: T,
                                      _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("equal", message, file, line) {
        let x = try a(), y = try b()
        return x == y || abs(x - y) <= accuracy ? nil : "\(x) | \(y)"
    }
}
private func compare<T: Comparable>(_ kind: String, _ a: () throws -> T, _ b: () throws -> T, _ message: () -> String, _ file: StaticString,
                                    _ line: UInt, _ good: (T, T) -> Bool) {
    evaluate(kind, message, file, line) {
        let x = try a(), y = try b()
        return good(x, y) ? nil : "\(short(x)) | \(short(y))"
    }
}
func XCTAssertGreaterThan<T: Comparable>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "",
                                         file: StaticString = #file, line: UInt = #line) { compare(">", a, b, message, file, line, >) }
func XCTAssertGreaterThanOrEqual<T: Comparable>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "",
                                                file: StaticString = #file, line: UInt = #line) { compare(">=", a, b, message, file, line, >=) }
func XCTAssertLessThan<T: Comparable>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "",
                                      file: StaticString = #file, line: UInt = #line) { compare("<", a, b, message, file, line, <) }
func XCTAssertLessThanOrEqual<T: Comparable>(_ a: @autoclosure () throws -> T, _ b: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "",
                                             file: StaticString = #file, line: UInt = #line) { compare("<=", a, b, message, file, line, <=) }
func XCTAssertThrowsError<T>(_ work: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line,
                             _ handler: (Error) -> Void = { _ in }) {
    do {
        _ = try work()
        Record.fail("throws", "nothing thrown", message(), file, line)
    } catch {
        handler(error)
    }
}
func XCTAssertNoThrow<T>(_ work: @autoclosure () throws -> T, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) {
    evaluate("no throw", message, file, line) {
        _ = try work()
        return nil
    }
}
func XCTUnwrap<T>(_ value: @autoclosure () throws -> T?, _ message: @autoclosure () -> String = "", file: StaticString = #file, line: UInt = #line) throws -> T {
    if let good = try value() { return good }
    Record.fail("unwrap", "nil", message(), file, line)
    throw XCTestErrorWhileUnwrappingOptional()
}

// MARK: Running

private func say(_ line: String) {
    var bytes = Array((line.replacingOccurrences(of: "\n", with: "\\n") + "\n").utf8)
    if bytes.count > 4000 { bytes = Array(bytes.prefix(3999)) + [10] }
    _ = bytes.withUnsafeBytes { write(resultsFile, $0.baseAddress, $0.count) }
}
private var resultsFile: Int32 = 1

func XCTMain(_ cases: [XCTestCaseEntry]) -> Never {
    var tests: [(String, XCTestCase.Type, XCTestCaseClosure)] = []
    let only = getenv("ONLY").map { String(cString: $0).split(separator: ",").map(String.init) }
    for entry in cases {
        for (name, run) in entry.allTests {
            let full = "\(entry.testCaseClass).\(name)"
            if let only = only, !only.contains(where: { full == $0 || full.hasPrefix($0 + ".") }) { continue }
            tests.append((full, entry.testCaseClass, run))
        }
    }
    setvbuf(stdout, nil, _IOLBF, 0)
    if CommandLine.arguments.count > 2, CommandLine.arguments[1] == "--from", let from = Int(CommandLine.arguments[2]) {
        runTests(tests, from)
    }
    let limit = getenv("TEST_LIMIT").flatMap { Double(String(cString: $0)) } ?? 20
    let share = getenv("SHARE").map { String(cString: $0).split(separator: "/").compactMap { Int($0) } } ?? [0, 1]
    var next = tests.count * share[0] / share[1]
    let last = tests.count * (share[0] + 1) / share[1]
    while next < last {
        var ends: [Int32] = [0, 0]
        pipe(&ends)
        var actions: posix_spawn_file_actions_t?
        posix_spawn_file_actions_init(&actions)
        posix_spawn_file_actions_adddup2(&actions, ends[1], 9)
        posix_spawn_file_actions_addclose(&actions, ends[0])
        var child: pid_t = 0
        let words = [CommandLine.arguments[0], "--from", "\(next)", "\(last)"]
        var arguments: [UnsafeMutablePointer<CChar>?] = words.map { strdup($0) } + [nil]
        let failed = posix_spawn(&child, CommandLine.arguments[0], &actions, nil, &arguments, environ)
        close(ends[1])
        if failed != 0 {
            print("NO CHILD \(failed)")
            exit(1)
        }
        // Lines come through the pipe: "@ index" when a test begins, everything else is a result.
        var begun = next, buffer = [UInt8](repeating: 0, count: 8192), pending: [UInt8] = [], timedOut = false, finished = false
        var poller = pollfd(fd: ends[0], events: Int16(POLLIN), revents: 0)
        while true {
            let ready = poll(&poller, 1, Int32(limit * 1000))
            if ready == 0 {
                timedOut = true
                kill(child, SIGKILL)
                break
            }
            if ready < 0 { continue }
            let got = read(ends[0], &buffer, buffer.count)
            if got <= 0 { break }
            pending += buffer[0..<got]
            while let cut = pending.firstIndex(of: 10) {
                let line = String(decoding: pending[0..<cut], as: UTF8.self)
                pending.removeSubrange(0...cut)
                if line.hasPrefix("@ ") {
                    begun = Int(line.dropFirst(2)) ?? begun
                    finished = false
                } else if line == "." {
                    finished = true
                } else {
                    print(line)
                    if !line.hasPrefix("CLASS") { finished = true }
                }
            }
        }
        close(ends[0])
        var status: Int32 = 0
        waitpid(child, &status, 0)
        if finished && begun + 1 >= last { break }
        if finished {
            print("ENDED\t\(tests[begun].0)\tthe program ended behind this test, status \(status)")
        } else {
            print("\(timedOut ? "HANGS" : "CRASH")\t\(tests[begun].0)\t\(timedOut ? "longer than \(Int(limit)) s" : "signal \(status & 0x7f), status \(status >> 8)")")
        }
        next = begun + 1
    }
    print("FINISHED \(last - tests.count * share[0] / share[1]) tests")
    exit(0)
}

private func runTests(_ tests: [(String, XCTestCase.Type, XCTestCaseClosure)], _ from: Int) -> Never {
    resultsFile = 9
    _ = fcntl(9, F_SETFD, FD_CLOEXEC)
    let last = Int(CommandLine.arguments[3]) ?? tests.count
    var current: XCTestCase.Type?
    for i in from..<last {
        let (name, type, run) = tests[i]
        say("@ \(i)")
        autoreleasepool {
            if current != type {
                current?.tearDown()
                type.setUp()
                current = type
            }
            Record.failures = []
            let one = type.init()
            one.name = name
            var skipped: String?
            do {
                try one.setUpWithError()
                one.setUp()
                try run(one)
            } catch let skip as XCTSkip {
                skipped = skip.message ?? ""
            } catch is XCTestErrorWhileUnwrappingOptional {
            } catch {
                Record.fail("threw", "\(error)", "", #file, #line)
            }
            one.teardownBlocks.reversed().forEach { $0() }
            one.tearDown()
            try? one.tearDownWithError()
            if let why = skipped {
                say("SKIP\t\(name)\t\(why)")
            } else if Record.failures.isEmpty {
                say("PASS\t\(name)\t")
            } else {
                say("FAIL\t\(name)\t\(Record.failures.count) wrong; \(Record.failures.prefix(4).joined(separator: " ;; "))")
            }
        }
    }
    current?.tearDown()
    exit(0)
}
