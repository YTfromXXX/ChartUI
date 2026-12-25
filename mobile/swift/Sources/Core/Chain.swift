import Foundation

public let genesis = String(repeating: "0", count: 64)

public struct ChainResult: Equatable {
    public let ok: Bool
    public let count: Int
    public let badIndex: Int      // -1 when ok
    public let reason: String
    public let head: String
}

/// sha256 of the canonical JSON of the line without its "hash" field.
public func lineHash(_ line: [String: JSONValue]) -> String {
    var body = line
    body["hash"] = nil
    return sha256Hex(canon(.object(body)))
}

/// Verifies JSONL lines of a luna-6 history. Detects edits, deletions, reordering and forged lines.
/// It cannot detect a rewrite of the whole file: record `head` outside the file (or sign it) for that.
public func verifyChain(_ lines: [String]) -> ChainResult {
    var prev = genesis
    for (i, raw) in lines.enumerated() {
        func bad(_ why: String) -> ChainResult { ChainResult(ok: false, count: lines.count, badIndex: i, reason: why, head: prev) }
        guard let parsed = try? parseJSON(raw), case .object(let m) = parsed else { return bad("not a JSON object") }
        guard m["seq"]?.int == Int64(i) else { return bad("seq out of order") }
        guard m["prev"]?.string == prev else { return bad("prev does not match the previous line") }
        if let q = m["query"]?.string, sha256Hex(q) != m["query_sha256"]?.string { return bad("query text does not match its hash") }
        if let a = m["answer"]?.string, sha256Hex(a) != m["answer_sha256"]?.string { return bad("answer text does not match its hash") }
        let want = lineHash(m)
        guard m["hash"]?.string == want else { return bad("hash mismatch") }
        guard canon(.object(m)) == raw else { return bad("line is not in canonical form") }
        prev = want
    }
    return ChainResult(ok: true, count: lines.count, badIndex: -1, reason: "", head: prev)
}
