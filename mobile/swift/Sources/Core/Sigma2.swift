import Foundation
#if canImport(CryptoKit)
import CryptoKit
#else
import Crypto
#endif

public let sigmaPrefix = "s2"
public let paperDomain = "genesis-mesh/paper/1\n"
public let handoverDomain = "genesis-mesh/handover/1\n"

func b64urlDecode(_ s: String) -> Data? {
    var t = s.replacingOccurrences(of: "-", with: "+").replacingOccurrences(of: "_", with: "/")
    guard !t.contains("=") else { return nil }              // the format has no padding
    t += String(repeating: "=", count: (4 - t.count % 4) % 4)
    return Data(base64Encoded: t)
}

public func paperDigest(_ text: String) -> String { sha256Hex(paperDomain + text) }

private struct Sig { let pub: Curve25519.Signing.PublicKey; let sig: Data; let id: String }

/// "s2:<public key b64url>:<signature b64url>"; 32-byte key, 64-byte signature.
private func parse(_ s: String) -> Sig? {
    let p = s.split(separator: ":", omittingEmptySubsequences: false).map(String.init)
    guard p.count == 3, p[0] == sigmaPrefix, let k = b64urlDecode(p[1]), let g = b64urlDecode(p[2]),
          k.count == 32, g.count == 64, let pub = try? Curve25519.Signing.PublicKey(rawRepresentation: k) else { return nil }
    return Sig(pub: pub, sig: g, id: p[1])
}

/// Number of distinct public keys whose signature over the paper text verifies.
public func distinctValidSigners(text: String, sigs: [String]) -> Int {
    let msg = Data((paperDomain + paperDigest(text)).utf8)
    var seen = Set<String>()
    for s in sigs { if let g = parse(s), g.pub.isValidSignature(g.sig, for: msg) { seen.insert(g.id) } }
    return seen.count
}

/// "dual_signed" with two or more distinct valid signers, otherwise "draft".
public func paperStatus(text: String, sigs: [String]) -> String { distinctValidSigners(text: text, sigs: sigs) >= 2 ? "dual_signed" : "draft" }

public func handoverBody(role: String, from: String, to: String, note: String) -> String {
    canon(.object(["role": .string(role), "from": .string(from), "to": .string(to), "note": .string(note)]))
}

/// Accepts only if from != to, sigOld verifies under the from key and sigNew under the to key, over the same message.
public func verifyHandover(role: String, from: String, to: String, note: String, sigOld: String, sigNew: String) -> Bool {
    guard from != to else { return false }
    let msg = Data((handoverDomain + handoverBody(role: role, from: from, to: to, note: note)).utf8)
    func check(_ s: String, _ want: String) -> Bool {
        guard let g = parse(s), g.id == want else { return false }
        return g.pub.isValidSignature(g.sig, for: msg)
    }
    return check(sigOld, from) && check(sigNew, to)
}
