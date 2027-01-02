import Foundation

public struct StoredRecord: Codable, Equatable {
    public var name: String
    public var bytes: Int
    public var sha356_hex: String            // project-only fingerprint container of the file bytes (a typo/tamper check, not a security claim)
    public var sha256_hex: String?           // where the platform has CryptoKit
    public var note: String
}

public enum StoreError: Error, Equatable {
    case badName
    case alreadyExists          // stored results are write-once: nothing is ever overwritten
    case missing
    case tampered               // the file no longer matches the record made when it was stored
    case invalid([String])      // the results disagree with the schedule
}

/// Write-once storage for result files on the device. Stores only data the owner gives it: no key, no token, no network. On iOS the files use complete file protection.
/// Files are written atomically (never half-written); write-once is enforced by checking first, so use one writer at a time (the Foundation option that refuses overwriting cannot be combined with atomic writes).
/// Each stored file gets a sibling record (<name>.record.json) with its SHA-356 container and SHA-256; loading recomputes both and refuses a changed file.
public final class ResultStore {
    public let directory: URL
    public static let note = "game/benchmark data only; the holder's signature, not this record, is what vouches for the content"

    public init(directory: URL) { self.directory = directory }

    private static func validName(_ n: String) -> Bool {
        guard !n.contains(".."), n.count >= 1, n.count <= 64, let f = n.unicodeScalars.first else { return false }
        let alnum = CharacterSet.alphanumerics.intersection(CharacterSet(charactersIn: Unicode.Scalar(0)...Unicode.Scalar(127)))
        return alnum.contains(f) && n.unicodeScalars.allSatisfy { alnum.contains($0) || $0 == "." || $0 == "_" || $0 == "-" }
    }

    private func url(_ name: String) -> URL { directory.appendingPathComponent(name) }
    private func recordURL(_ name: String) -> URL { directory.appendingPathComponent(name + ".record.json") }

    private var writeOptions: Data.WritingOptions {
        #if os(iOS)
        return [.atomic, .completeFileProtection]
        #else
        return [.atomic]
        #endif
    }

    @discardableResult
    public func save(name: String, data: Data) throws -> StoredRecord {
        guard Self.validName(name), !name.hasSuffix(".record.json") else { throw StoreError.badName }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        if FileManager.default.fileExists(atPath: url(name).path) || FileManager.default.fileExists(atPath: recordURL(name).path) { throw StoreError.alreadyExists }
        let rec = StoredRecord(name: name, bytes: data.count, sha356_hex: Sha356.containerHex(of: [UInt8](data)), sha256_hex: Hashes.sha256Hex(data), note: Self.note)
        let enc = JSONEncoder()
        enc.outputFormatting = [.sortedKeys, .prettyPrinted]
        try data.write(to: url(name), options: writeOptions)
        try enc.encode(rec).write(to: recordURL(name), options: writeOptions)
        return rec
    }

    /// Checks the results against the schedule first; stores nothing if they disagree.
    @discardableResult
    public func saveResults(name: String, results: ShotResults, schedule: Schedule) throws -> StoredRecord {
        let problems = ShotCheck.problems(schedule: schedule, results: results)
        if !problems.isEmpty { throw StoreError.invalid(problems) }
        let enc = JSONEncoder()
        enc.outputFormatting = [.sortedKeys, .prettyPrinted]
        return try save(name: name, data: try enc.encode(results))
    }

    public func load(name: String) throws -> (data: Data, record: StoredRecord) {
        guard Self.validName(name) else { throw StoreError.badName }
        guard let data = try? Data(contentsOf: url(name)), let recData = try? Data(contentsOf: recordURL(name)),
              let rec = try? JSONDecoder().decode(StoredRecord.self, from: recData) else { throw StoreError.missing }
        guard rec.name == name, rec.bytes == data.count, rec.sha356_hex == Sha356.containerHex(of: [UInt8](data)) else { throw StoreError.tampered }
        if let want = rec.sha256_hex, let got = Hashes.sha256Hex(data), want != got { throw StoreError.tampered }
        return (data, rec)
    }

    public func list() throws -> [String] {
        guard FileManager.default.fileExists(atPath: directory.path) else { return [] }
        return try FileManager.default.contentsOfDirectory(atPath: directory.path).filter { $0.hasSuffix(".record.json") }.map { String($0.dropLast(".record.json".count)) }.sorted()
    }
}
