import Foundation

/// The result file the owner brings back from AWS (format "b-results/1") and the schedule it must agree with (play/b_schedule.json). Mirrors deck/b_schedule.py check_results.
public struct ShotTask: Codable, Equatable {
    public var index: Int
    public var shots: Int
    public var counts: [String: Int]?
    public var elapsed_s: Double?
}

public struct ShotResults: Codable, Equatable {
    public var format: String
    public var tasks: [ShotTask]
}

public struct ScheduledTask: Codable, Equatable {
    public var index: Int
    public var shots: Int
}

public struct Schedule: Codable, Equatable {
    public var tasks: [ScheduledTask]          // other keys of the schedule file are ignored
}

public enum ShotCheck {
    /// A list of problems (empty when the result agrees with the schedule). It never judges the counts themselves.
    public static func problems(schedule: Schedule, results: ShotResults) -> [String] {
        guard results.format == "b-results/1" else { return ["not a b-results/1 document"] }
        var out = [String]()
        if results.tasks.count != schedule.tasks.count { out.append("expected \(schedule.tasks.count) tasks, got \(results.tasks.count)") }
        for (want, got) in zip(schedule.tasks, results.tasks) {
            let i = want.index
            guard got.index == i else { out.append("task \(i): index mismatch"); continue }
            if got.shots != want.shots { out.append("task \(i): shots \(got.shots), scheduled \(want.shots)") }
            if let counts = got.counts, !counts.isEmpty {
                if counts.contains(where: { !isBits12($0.key) || $0.value < 0 }) {
                    out.append("task \(i): counts must map 12-bit strings to non-negative integers")
                } else if counts.values.reduce(0, +) != want.shots {
                    out.append("task \(i): counts add up to \(counts.values.reduce(0, +)), scheduled \(want.shots)")
                }
            } else {
                out.append("task \(i): no counts")
            }
            if let e = got.elapsed_s, e >= 0 {} else { out.append("task \(i): elapsed_s must be a non-negative number") }
        }
        return out
    }

    private static func isBits12(_ s: String) -> Bool { s.utf8.count == 12 && s.utf8.allSatisfy { $0 == 48 || $0 == 49 } }
}
