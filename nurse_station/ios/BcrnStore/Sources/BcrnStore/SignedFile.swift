import Foundation
#if canImport(CryptoKit)
import CryptoKit
#endif

/// The signature document written by deck/sign_measured_file.py (format "signed-file/1", Ed25519 over b"signed-file/1\0" + SHA-256 of the file).
/// The private key is never here: this package only VERIFIES. Verify against the holder's PUBLIC key received through another channel (for example the separate signature domain), not only the key inside the document.
public struct SignedFileDocument: Codable, Equatable {
    public var format: String
    public var scheme: String
    public var file: String
    public var sha256: String
    public var signature_b64: String
    public var public_key_b64: String
    public var signed_at: String
    public var signed_by_claude: Bool
}

public enum VerifyResult: Equatable {
    case valid                       // the signature matches the public key you passed
    case validForDocumentKeyOnly     // no key was passed: this proves little, check the key elsewhere
    case failed(String)
    case unavailableOnThisPlatform   // CryptoKit is not present (for example Linux test runs)
}

public enum Hashes {
    /// SHA-256 as lower-case hex, or nil where CryptoKit is not available.
    public static func sha256Hex(_ data: Data) -> String? {
        #if canImport(CryptoKit)
        return SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        #else
        return nil
        #endif
    }
}

public enum SignedFile {
    public static func verify(file: Data, document doc: SignedFileDocument, publicKeyBase64: String?) -> VerifyResult {
        #if canImport(CryptoKit)
        guard doc.format == "signed-file/1", doc.scheme == "Ed25519" else { return .failed("not a signed-file/1 Ed25519 document") }
        let digest = Array(SHA256.hash(data: file))
        guard digest.map({ String(format: "%02x", $0) }).joined() == doc.sha256 else { return .failed("the file does not match the signed SHA-256 (it was changed)") }
        guard let keyData = Data(base64Encoded: publicKeyBase64 ?? doc.public_key_b64), let sig = Data(base64Encoded: doc.signature_b64),
              let key = try? Curve25519.Signing.PublicKey(rawRepresentation: keyData) else { return .failed("malformed input") }
        let message = Data(Array("signed-file/1".utf8) + [0] + digest)
        return key.isValidSignature(sig, for: message) ? (publicKeyBase64 == nil ? .validForDocumentKeyOnly : .valid) : .failed("the signature does not match")
        #else
        return .unavailableOnThisPlatform
        #endif
    }
}
