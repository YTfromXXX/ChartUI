import XCTest
@testable import Core

final class VectorsTests: XCTestCase {
    static func vectors() throws -> JSONValue {
        // this file: mobile/swift/Tests/CoreTests/VectorsTests.swift -> repository root is five path components up
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        let text = try String(contentsOf: root.appendingPathComponent("docs/mobile/conformance_vectors.json"), encoding: .utf8)
        return try parseJSON(text)
    }

    func testCanonicalAndChainVectors() throws {
        let v = try Self.vectors()
        var lines: [String] = []
        for item in v["luna6_chain"]!["entries"]!.array! {
            guard case .object(let e) = item["entry"]! else { return XCTFail() }
            var body = e; body["hash"] = nil
            XCTAssertEqual(canon(.object(body)), item["canonical_json_of_line_without_hash"]!.string!)
            XCTAssertEqual(canon(.object(e)), item["file_line"]!.string!)
            XCTAssertEqual(lineHash(e), e["hash"]!.string!)
            lines.append(item["file_line"]!.string!)
        }
        let r = verifyChain(lines)
        XCTAssertTrue(r.ok); XCTAssertEqual(r.count, 3)
    }

    func testChainDetectsTampering() throws {
        let v = try Self.vectors()
        let lines = v["luna6_chain"]!["entries"]!.array!.map { $0["file_line"]!.string! }
        var edited = lines
        edited[1] = edited[1].replacingOccurrences(of: "no source", with: "no sourcX")
        XCTAssertEqual(verifyChain(edited).badIndex, 1)
        XCTAssertEqual(verifyChain([lines[0], lines[2]]).badIndex, 1)
        XCTAssertFalse(verifyChain([lines[1], lines[0], lines[2]]).ok)
        XCTAssertFalse(verifyChain([lines[0], "{}"]).ok)
        let empty = verifyChain([])
        XCTAssertTrue(empty.ok); XCTAssertEqual(empty.head, genesis)
    }

    func testCanonEscapingTraps() throws {
        let c = canon(.object(["b": .string("<a & \"q\"> / 第7拍\u{2028}\u{01}"), "a": .int(1)]))
        XCTAssertEqual(c, "{\"a\":1,\"b\":\"<a & \\\"q\\\"> / 第7拍\u{2028}\\u0001\"}")
        XCTAssertThrowsError(try parseJSON("{\"x\":1.5}"))
        XCTAssertEqual(try parseJSON("\"\\ud83d\\ude00\""), .string("😀"))      // surrogate pair
        // a combining sequence stays two scalars, in order
        XCTAssertEqual(canon(.string("e\u{0301}")), "\"e\u{0301}\"")
    }

    func testPaperSignatures() throws {
        let p = try Self.vectors()["paper_signature"]!
        let text = p["text"]!.string!
        let sigs = p["signatures"]!.array!.map { $0.string! }
        XCTAssertEqual(paperDigest(text), p["digest_hex"]!.string!)
        XCTAssertEqual(distinctValidSigners(text: text, sigs: sigs), 2)
        XCTAssertEqual(paperStatus(text: text, sigs: sigs), "dual_signed")
        XCTAssertEqual(paperStatus(text: text, sigs: [sigs[0], sigs[0]]), "draft")
        XCTAssertEqual(distinctValidSigners(text: p["tampered_text"]!.string!, sigs: sigs), 0)
        XCTAssertEqual(distinctValidSigners(text: text, sigs: ["s2:AAAA:BBBB", "garbage", "x2:" + String(sigs[0].dropFirst(3))]), 0)
    }

    func testHandover() throws {
        let h = try Self.vectors()["handover"]!
        let role = h["role"]!.string!, from = h["from_pub_b64"]!.string!, to = h["to_pub_b64"]!.string!, note = h["note"]!.string!
        let so = h["sig_old"]!.string!, sn = h["sig_new"]!.string!
        XCTAssertEqual(handoverBody(role: role, from: from, to: to, note: note), h["message_canonical_body"]!.string!)
        XCTAssertTrue(verifyHandover(role: role, from: from, to: to, note: note, sigOld: so, sigNew: sn))
        XCTAssertFalse(verifyHandover(role: role, from: from, to: to, note: note, sigOld: so, sigNew: so))
        XCTAssertFalse(verifyHandover(role: role, from: from, to: to, note: "changed", sigOld: so, sigNew: sn))
        XCTAssertFalse(verifyHandover(role: role, from: from, to: from, note: note, sigOld: so, sigNew: sn))
    }
}
