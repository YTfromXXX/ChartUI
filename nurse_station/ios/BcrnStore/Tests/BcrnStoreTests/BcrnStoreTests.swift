import XCTest
@testable import BcrnStore

final class BcrnStoreTests: XCTestCase {
    // Vectors below were produced by Python's hashlib and python_vm_api/bcrn_file.py (tests/test_bcrn_store_vectors.py keeps them in step).
    private func hex(_ b: [UInt8]) -> String { b.map { String(format: "%02x", $0) }.joined() }
    private let sample = Array("BCRN_File sample (game only)".utf8)

    func testShake256MatchesHashlib() {
        XCTAssertEqual(hex(Keccak.shake256([], outputLength: 64)), "46b9dd2b0ba88d13233b3feb743eeb243fcd52ea62b81b82b50c27646ed5762fd75dc4ddd8c0f200cb05019d67b592f6fc821c49479ab48640292eacb3b7c4be")
        XCTAssertEqual(hex(Keccak.shake256(Array("abc".utf8), outputLength: 200)), "483366601360a8771c6863080cc4114d8db44530f8f1e1ee4f94ea37e78b5739d5a15bef186a5386c75744c0527e1faa9f8726e462a12a4feb06bd8801e751e41385141204f329979fd3047a13c5657724ada64d2470157b3cdc288620944d78dbcddbd912993f0913f164fb2ce95131a2d09a3e6d51cbfc622720d7a75c6334e8a2d7ec71a7cc29cf0ea610eeff1a588290a53000faa79932becec0bd3cd0b33a7e5d397fed1ada9442b99903f4dcfd8559ed3950faf40fe6f3b5d710ed3b677513771af6bfe119")
        XCTAssertEqual(hex(Keccak.shake256(Array((0..<256).map { UInt8($0) }) + Array((0..<256).map { UInt8($0) }), outputLength: 32)), "a1d71885b0a841f03d1dc7f2738a15cc984071a17ffed5ecacb9f58720a473be")
    }

    func testShaNMatchesPythonForOddLengths() {
        XCTAssertEqual(hex(Sha356.shaN([], bits: 72)), "4e41bac3362845d540")
        XCTAssertEqual(hex(Sha356.shaN(Array("x".utf8), bits: 4)), "08")
        XCTAssertEqual(hex(Sha356.shaN(Array("x".utf8), bits: 1)), "01")
        XCTAssertEqual(hex(Sha356.shaN(Array("abc".utf8), bits: 512)), "e37018fa001a91a067bea50e8feefd3eeec734c4532064682e767a0aaedc2472717f4f974380ba0cfea534ec0904309e742132c426fbbf5cea559011e1a3f6c5")
        XCTAssertEqual(hex(Sha356.shaN(sample, bits: 350)), "02331bc9e1f6bb0d64e47e738fe906377cbde42cd95a75f569ba2339c4ab973d7f85c3773edc693a7f752c0a")
    }

    func testContainerMatchesPythonAndRoundTrips() {
        let c = Sha356.containerHex(of: sample)
        XCTAssertEqual(c, "08cc6f2787daec359391f9ce3fa418ddf2f790b36569d7d5a6e88ce712ae5cf5fe170ddcfb71a4e9fdd4b0294")
        XCTAssertEqual(c.count, 89)
        XCTAssertEqual(Sha356.containerHex(of: []), "bc4e7f9eb7eff9202002b701f3a9a240db1b3b882dda7f9a9bfbb759ac8d059ec8aa4db9d9c5cacc6731d802e")
        let bytes = Sha356.container(fromHex: c)!
        XCTAssertTrue(Sha356.verify(bytes))
        XCTAssertEqual(Int(Sha356.unpack(bytes)!.tag), 20)
        XCTAssertEqual(Sha356.hex(bytes), c)
        XCTAssertEqual(Sha356.unpack(bytes)!.fingerprint, Sha356.fingerprint350(sample))
    }

    func testTagCatchesEveryTagBitAndTheSameNumberOfSingleBitFlipsAsPython() {
        let bytes = Sha356.container(fromHex: Sha356.containerHex(of: sample))!
        var caught = 0
        for bit in 0..<356 {
            var m = bytes
            m[m.count - 1 - bit / 8] ^= UInt8(1 << (bit % 8))
            if !Sha356.verify(m) { caught += 1 }
            if bit < 6 { XCTAssertFalse(Sha356.verify(m)) }
        }
        XCTAssertEqual(caught, 351)
    }

    func testBadContainersAreRefused() {
        XCTAssertNil(Sha356.container(fromHex: ""))
        XCTAssertNil(Sha356.container(fromHex: String(repeating: "0", count: 88)))
        XCTAssertNil(Sha356.container(fromHex: String(repeating: "0", count: 90)))
        XCTAssertNil(Sha356.container(fromHex: String(repeating: "A", count: 89)))
        XCTAssertNil(Sha356.container(fromHex: String(repeating: "g", count: 89)))
        XCTAssertFalse(Sha356.verify([UInt8](repeating: 0xff, count: 45)))
        XCTAssertFalse(Sha356.verify([1, 2, 3]))
    }

    private func schedule(_ shots: [Int]) -> Schedule { Schedule(tasks: shots.enumerated().map { ScheduledTask(index: $0.offset, shots: $0.element) }) }
    private func good(_ shots: [Int]) -> ShotResults {
        ShotResults(format: "b-results/1", tasks: shots.enumerated().map { ShotTask(index: $0.offset, shots: $0.element, counts: ["000000000000": $0.element - 1, "111111111111": 1], elapsed_s: 1.5) })
    }

    func testShotCheckAcceptsConsistentAndFindsEachFault() {
        let shots = [5, 5, 4]
        let s = schedule(shots)
        XCTAssertEqual(ShotCheck.problems(schedule: s, results: good(shots)), [])
        var r = good(shots); r.tasks[1].counts!["000000000000"]! += 1
        XCTAssertEqual(ShotCheck.problems(schedule: s, results: r), ["task 1: counts add up to 6, scheduled 5"])
        r = good(shots); r.tasks[2].shots = 9
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("task 2: shots 9, scheduled 4"))
        r = good(shots); r.tasks[0].counts = ["01": 5]
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("task 0: counts must map 12-bit strings to non-negative integers"))
        r = good(shots); r.tasks[0].counts = nil
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("task 0: no counts"))
        r = good(shots); r.tasks[1].elapsed_s = -1
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("task 1: elapsed_s must be a non-negative number"))
        r = good(shots); r.tasks[1].elapsed_s = nil
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("task 1: elapsed_s must be a non-negative number"))
        r = good(shots); r.tasks.removeLast()
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("expected 3 tasks, got 2"))
        r = good(shots); r.tasks[0].index = 7
        XCTAssertTrue(ShotCheck.problems(schedule: s, results: r).contains("task 0: index mismatch"))
        r = good(shots); r.format = "x"
        XCTAssertEqual(ShotCheck.problems(schedule: s, results: r), ["not a b-results/1 document"])
    }

    func testTheRealTemplateAndScheduleFilesDecodeAndTheTemplateIsNotAResult() throws {
        var dir = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { dir.deleteLastPathComponent() }          // .../nurse_station
        let root = dir.appendingPathComponent("play")
        let schedule = try JSONDecoder().decode(Schedule.self, from: Data(contentsOf: root.appendingPathComponent("b_schedule.json")))
        let template = try JSONDecoder().decode(ShotResults.self, from: Data(contentsOf: root.appendingPathComponent("b_results_template.json")))
        XCTAssertEqual(schedule.tasks.count, 22)
        XCTAssertEqual(schedule.tasks.map { $0.shots }.reduce(0, +), 100)
        XCTAssertTrue(ShotCheck.problems(schedule: schedule, results: template).contains("task 0: no counts"))
    }

    private func tempStore() -> ResultStore {
        ResultStore(directory: FileManager.default.temporaryDirectory.appendingPathComponent("bcrnstore-" + UUID().uuidString))
    }

    func testStoreIsWriteOnceAndVerifiesOnLoad() throws {
        let store = tempStore()
        defer { try? FileManager.default.removeItem(at: store.directory) }
        let data = Data("{\"format\":\"b-results/1\"}".utf8)
        let rec = try store.save(name: "run1.json", data: data)
        XCTAssertEqual(rec.sha356_hex, Sha356.containerHex(of: [UInt8](data)))
        XCTAssertEqual(rec.sha356_hex.count, 89)
        XCTAssertEqual(try store.list(), ["run1.json"])
        let (back, rec2) = try store.load(name: "run1.json")
        XCTAssertEqual(back, data)
        XCTAssertEqual(rec2, rec)
        XCTAssertThrowsError(try store.save(name: "run1.json", data: Data("other".utf8))) { XCTAssertEqual($0 as? StoreError, .alreadyExists) }
        XCTAssertEqual(try store.load(name: "run1.json").data, data)
        try Data("tampered".utf8).write(to: store.directory.appendingPathComponent("run1.json"))
        XCTAssertThrowsError(try store.load(name: "run1.json")) { XCTAssertEqual($0 as? StoreError, .tampered) }
        XCTAssertThrowsError(try store.load(name: "nothere.json")) { XCTAssertEqual($0 as? StoreError, .missing) }
    }

    func testStoreRefusesBadNamesAndPathTricks() {
        let store = tempStore()
        defer { try? FileManager.default.removeItem(at: store.directory) }
        for bad in ["", ".hidden", "../x.json", "a/b.json", "a\\b.json", "x..json", String(repeating: "a", count: 65), "name with space", "x.record.json", "日本語.json"] {
            XCTAssertThrowsError(try store.save(name: bad, data: Data())) { XCTAssertEqual($0 as? StoreError, .badName, bad) }
        }
    }

    func testSaveResultsChecksTheScheduleFirstAndStoresNothingOtherwise() throws {
        let store = tempStore()
        defer { try? FileManager.default.removeItem(at: store.directory) }
        let s = schedule([5, 4])
        var bad = good([5, 4]); bad.tasks[0].counts!["000000000000"]! += 3
        XCTAssertThrowsError(try store.saveResults(name: "r.json", results: bad, schedule: s)) { XCTAssertEqual($0 as? StoreError, .invalid(["task 0: counts add up to 8, scheduled 5"])) }
        XCTAssertEqual(try store.list(), [])
        let rec = try store.saveResults(name: "r.json", results: good([5, 4]), schedule: s)
        let decoded = try JSONDecoder().decode(ShotResults.self, from: try store.load(name: "r.json").data)
        XCTAssertEqual(decoded, good([5, 4]))
        XCTAssertEqual(rec.bytes, try store.load(name: "r.json").data.count)
    }

    func testVerifyIsUnavailableOrFailsOnAChangedFileDependingOnPlatform() {
        let doc = SignedFileDocument(format: "signed-file/1", scheme: "Ed25519", file: "f", sha256: "00", signature_b64: "AAAA", public_key_b64: "AAAA", signed_at: "2027-01-02T00:00:00Z", signed_by_claude: false)
        let r = SignedFile.verify(file: Data("x".utf8), document: doc, publicKeyBase64: nil)
        #if canImport(CryptoKit)
        XCTAssertEqual(r, .failed("the file does not match the signed SHA-256 (it was changed)"))
        #else
        XCTAssertEqual(r, .unavailableOnThisPlatform)
        #endif
    }
}
