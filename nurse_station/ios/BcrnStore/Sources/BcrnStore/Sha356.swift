import Foundation

/// The project-only names SHA-(n), SHA-350 and the SHA-356 container. NOT NIST standards and not a security claim: for real integrity the store also uses SHA-256 where the platform has it.
/// The SHA-356 container holds the 350-bit fingerprint in its upper 350 bits and a 6-bit typo-check tag in its lower 6 bits: 89 lower-case hexadecimal digits.
public enum Sha356 {
    public static let digestBits = 350, tagBits = 6, containerBits = 356, hexDigits = 89, fingerprintBytes = 44, containerBytes = 45

    /// n-bit digest (1...512) right-aligned in ceil(n/8) big-endian bytes: SHAKE256("SHA-<n>" 0x00 data) truncated to n bits.
    public static func shaN(_ data: [UInt8], bits n: Int) -> [UInt8] {
        precondition((1...512).contains(n))
        let nbytes = (n + 7) / 8
        let raw = Keccak.shake256(Array("SHA-\(n)".utf8) + [0] + data, outputLength: nbytes)
        return shiftRight(raw, by: 8 * nbytes - n)
    }

    public static func fingerprint350(_ data: [UInt8]) -> [UInt8] { shaN(data, bits: digestBits) }

    private static func tag(of fp350: [UInt8]) -> UInt8 { shaN(Array("SHA-356-tag".utf8) + [0] + fp350, bits: tagBits)[0] }

    /// (fingerprint << 6) | tag, as 45 big-endian bytes (the top 4 bits of the first byte are zero).
    public static func pack(_ fp350: [UInt8]) -> [UInt8] {
        precondition(fp350.count == fingerprintBytes && fp350[0] >> 6 == 0, "a 350-bit fingerprint is 44 bytes whose top 2 bits are zero")
        // shift the 44-byte value (as a 45-byte number) left by 6 bits
        var out = [UInt8](repeating: 0, count: containerBytes)
        let ext = [UInt8(0)] + fp350
        for i in 0..<containerBytes {
            let next: UInt8 = i + 1 < containerBytes ? ext[i + 1] : 0
            out[i] = (ext[i] << 6) | (next >> 2)
        }
        out[containerBytes - 1] |= tag(of: fp350)
        return out
    }

    public static func unpack(_ container: [UInt8]) -> (fingerprint: [UInt8], tag: UInt8)? {
        guard container.count == containerBytes, container[0] >> 4 == 0 else { return nil }
        let shifted = shiftRight(container, by: tagBits)
        guard shifted[0] == 0 else { return nil }
        return (Array(shifted[1...]), container[containerBytes - 1] & 0x3f)
    }

    /// True when the container's tag matches its fingerprint (a typo check that misses about 1 in 64 random changes).
    public static func verify(_ container: [UInt8]) -> Bool {
        guard let u = unpack(container) else { return false }
        return u.tag == tag(of: u.fingerprint)
    }

    public static func hex(_ container: [UInt8]) -> String {
        let h = container.map { String(format: "%02x", $0) }.joined()
        return String(h.dropFirst())                                  // 90 digits with a leading 0 -> 89
    }

    public static func container(fromHex text: String) -> [UInt8]? {
        guard text.count == hexDigits, text.utf8.allSatisfy({ ($0 >= 48 && $0 <= 57) || ($0 >= 97 && $0 <= 102) }) else { return nil }
        let padded = Array(("0" + text).utf8)
        var out = [UInt8]()
        for i in stride(from: 0, to: padded.count, by: 2) {
            out.append(UInt8(String(decoding: padded[i...i + 1], as: UTF8.self), radix: 16)!)
        }
        return out
    }

    /// SHA-350 fingerprint of `data`, stored in a SHA-356 container, as 89 hex digits.
    public static func containerHex(of data: [UInt8]) -> String { hex(pack(fingerprint350(data))) }

    static func shiftRight(_ b: [UInt8], by k: Int) -> [UInt8] {
        precondition((0..<8).contains(k))
        if k == 0 { return b }
        var out = [UInt8](repeating: 0, count: b.count)
        for i in 0..<b.count {
            let prev: UInt8 = i > 0 ? b[i - 1] : 0
            out[i] = (b[i] >> UInt8(k)) | (prev << UInt8(8 - k))
        }
        return out
    }
}
