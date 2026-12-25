import Foundation
#if canImport(CryptoKit)
import CryptoKit
#else
import Crypto
#endif

/// Canonical JSON: keys sorted by code point (UTF-8 byte order), no spaces, non-ASCII written as itself,
/// no HTML or slash escaping; control characters below U+0020 escaped as Python's json.dumps(ensure_ascii=False) does.
public func canon(_ v: JSONValue) -> String {
    var out = ""
    write(v, &out)
    return out
}

private func write(_ v: JSONValue, _ out: inout String) {
    switch v {
    case .null: out += "null"
    case .bool(let b): out += b ? "true" : "false"
    case .int(let i): out += String(i)
    case .string(let s): writeString(s, &out)
    case .array(let a):
        out += "["
        for (n, e) in a.enumerated() { if n > 0 { out += "," }; write(e, &out) }
        out += "]"
    case .object(let o):
        let keys = o.keys.sorted { Array($0.utf8).lexicographicallyPrecedes(Array($1.utf8)) }
        out += "{"
        for (n, k) in keys.enumerated() {
            if n > 0 { out += "," }
            writeString(k, &out); out += ":"; write(o[k]!, &out)
        }
        out += "}"
    }
}

private func writeString(_ s: String, _ out: inout String) {
    out += "\""
    for u in s.unicodeScalars {   // scalars, not Characters: a grapheme cluster must not be treated as one unit
        switch u {
        case "\"": out += "\\\""
        case "\\": out += "\\\\"
        case "\n": out += "\\n"
        case "\r": out += "\\r"
        case "\t": out += "\\t"
        case Unicode.Scalar(8): out += "\\b"
        case Unicode.Scalar(12): out += "\\f"
        default:
            if u.value < 0x20 {
                let h = String(u.value, radix: 16)
                out += "\\u" + String(repeating: "0", count: 4 - h.count) + h
            } else {
                out.unicodeScalars.append(u)
            }
        }
    }
    out += "\""
}

/// Lowercase hex SHA-256 of the UTF-8 bytes of s.
public func sha256Hex(_ s: String) -> String {
    SHA256.hash(data: Data(s.utf8)).map { String(format: "%02x", $0) }.joined()
}
