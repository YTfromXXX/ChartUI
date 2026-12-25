import Foundation

/// Minimal JSON value: only what the project's formats use (no floats). Offline, no I/O.
public indirect enum JSONValue: Equatable {
    case null
    case bool(Bool)
    case int(Int64)
    case string(String)
    case array([JSONValue])
    case object([String: JSONValue])

    public var string: String? { if case .string(let s) = self { return s }; return nil }
    public var int: Int64? { if case .int(let i) = self { return i }; return nil }
    public var array: [JSONValue]? { if case .array(let a) = self { return a }; return nil }
    public var object: [String: JSONValue]? { if case .object(let o) = self { return o }; return nil }
    public subscript(key: String) -> JSONValue? { object?[key] }
}

public struct CoreError: Error, Equatable { public let message: String; public init(_ m: String) { message = m } }

/// Parses JSON text. Integers only (a number with a fraction or exponent is an error); strings may use \uXXXX escapes including surrogate pairs.
public func parseJSON(_ text: String) throws -> JSONValue {
    var p = Parser(Array(text.unicodeScalars))
    let v = try p.value()
    p.skip()
    guard p.i == p.s.count else { throw CoreError("trailing data") }
    return v
}

private struct Parser {
    let s: [Unicode.Scalar]
    var i = 0
    init(_ s: [Unicode.Scalar]) { self.s = s }

    mutating func skip() { while i < s.count, s[i] == " " || s[i] == "\n" || s[i] == "\r" || s[i] == "\t" { i += 1 } }
    func peek() -> Unicode.Scalar? { i < s.count ? s[i] : nil }
    mutating func expect(_ c: Unicode.Scalar) throws { guard peek() == c else { throw CoreError("expected \(c)") }; i += 1 }

    mutating func value() throws -> JSONValue {
        skip()
        guard let c = peek() else { throw CoreError("unexpected end") }
        switch c {
        case "{": return try object()
        case "[": return try array()
        case "\"": return .string(try string())
        case "t": try word("true"); return .bool(true)
        case "f": try word("false"); return .bool(false)
        case "n": try word("null"); return .null
        default: return try number()
        }
    }

    mutating func word(_ w: String) throws {
        for ch in w.unicodeScalars { try expect(ch) }
    }

    mutating func number() throws -> JSONValue {
        var t = ""
        if peek() == "-" { t.unicodeScalars.append("-"); i += 1 }
        while let c = peek(), c.value >= 48, c.value <= 57 { t.unicodeScalars.append(c); i += 1 }
        if let c = peek(), c == "." || c == "e" || c == "E" { throw CoreError("non-integer number") }
        guard let n = Int64(t) else { throw CoreError("bad number") }
        return .int(n)
    }

    mutating func hex4() throws -> UInt32 {
        guard i + 4 <= s.count else { throw CoreError("bad \\u escape") }
        var v: UInt32 = 0
        for _ in 0..<4 {
            guard let d = Int(String(s[i]), radix: 16) else { throw CoreError("bad \\u escape") }
            v = v * 16 + UInt32(d); i += 1
        }
        return v
    }

    mutating func string() throws -> String {
        try expect("\"")
        var out = String.UnicodeScalarView()
        while true {
            guard let c = peek() else { throw CoreError("unterminated string") }
            i += 1
            if c == "\"" { break }
            if c != "\\" { out.append(c); continue }
            guard let e = peek() else { throw CoreError("bad escape") }
            i += 1
            switch e {
            case "\"": out.append("\"")
            case "\\": out.append("\\")
            case "/": out.append("/")
            case "n": out.append("\n")
            case "r": out.append("\r")
            case "t": out.append("\t")
            case "b": out.append(Unicode.Scalar(8))
            case "f": out.append(Unicode.Scalar(12))
            case "u":
                var cp = try hex4()
                if cp >= 0xD800 && cp < 0xDC00 {
                    guard peek() == "\\" else { throw CoreError("lone surrogate") }
                    i += 1
                    try expect("u")
                    let lo = try hex4()
                    guard lo >= 0xDC00 && lo < 0xE000 else { throw CoreError("lone surrogate") }
                    cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00)
                }
                guard let u = Unicode.Scalar(cp) else { throw CoreError("bad code point") }
                out.append(u)
            default: throw CoreError("bad escape")
            }
        }
        return String(out)
    }

    mutating func array() throws -> JSONValue {
        try expect("[")
        var a: [JSONValue] = []
        skip()
        if peek() == "]" { i += 1; return .array(a) }
        while true {
            a.append(try value())
            skip()
            if peek() == "," { i += 1; continue }
            try expect("]")
            return .array(a)
        }
    }

    mutating func object() throws -> JSONValue {
        try expect("{")
        var o: [String: JSONValue] = [:]
        skip()
        if peek() == "}" { i += 1; return .object(o) }
        while true {
            skip()
            let k = try string()
            skip()
            try expect(":")
            o[k] = try value()
            skip()
            if peek() == "," { i += 1; continue }
            try expect("}")
            return .object(o)
        }
    }
}
