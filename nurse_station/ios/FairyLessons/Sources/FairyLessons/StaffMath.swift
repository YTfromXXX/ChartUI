import Foundation

/// A pitch as a diatonic step number: step = 7 * octave + letter (C = 0 ... B = 6). Middle C = C4 = step 28.
public struct Pitch: Equatable {
    public static let letters = Array("CDEFGAB")
    public static let middleC = 28
    public let step: Int

    public init(step: Int) { self.step = step }

    /// Parses names such as "C4" or "F3"; nil for anything else.
    public init?(name: String) {
        guard name.count >= 2, let letter = name.first, let li = Pitch.letters.firstIndex(of: letter), let octave = Int(name.dropFirst()), octave >= 0 else { return nil }
        self.step = 7 * octave + li
    }

    public var name: String { "\(Pitch.letters[((step % 7) + 7) % 7])\(Int((Double(step) / 7).rounded(.down)))" }
    public var letter: Character { Pitch.letters[((step % 7) + 7) % 7] }
}

public enum Clef: String, CaseIterable {
    case treble, bass, soprano
    case mezzoSoprano = "mezzo-soprano"
    case alto, tenor, baritone

    /// The step of the bottom line. A C clef on line L puts middle C (28) on that line: bottom = 28 - 2 (L - 1).
    public var bottomLineStep: Int {
        switch self {
        case .treble: return 30          // E4
        case .bass: return 18            // G2
        case .soprano: return 28
        case .mezzoSoprano: return 26
        case .alto: return 24            // F3
        case .tenor: return 22
        case .baritone: return 20
        }
    }
}

public enum StaffMath {
    /// Staff position: 0 = line 1, 1 = space 1, ... 8 = line 5; below 0 and above 8 are ledger positions.
    public static func pitch(clef: Clef, position: Int) -> Pitch { Pitch(step: clef.bottomLineStep + position) }

    public static func position(clef: Clef, pitch: Pitch) -> Int { pitch.step - clef.bottomLineStep }

    public static func staffNames(_ clef: Clef) -> (lines: [String], spaces: [String]) {
        (stride(from: 0, through: 8, by: 2).map { pitch(clef: clef, position: $0).name }, stride(from: 1, through: 7, by: 2).map { pitch(clef: clef, position: $0).name })
    }

    /// The line (1 = bottom) that middle C sits on, or nil when it is not on a line of this clef.
    public static func middleCLine(_ clef: Clef) -> Int? {
        let p = position(clef: clef, pitch: Pitch(step: Pitch.middleC))
        return (p % 2 == 0 && p >= 0 && p <= 8) ? p / 2 + 1 : nil
    }

    /// How many steps higher the same position sounds in `dst` than in `src` (negative = lower).
    public static func shift(from src: Clef, to dst: Clef) -> Int { dst.bottomLineStep - src.bottomLineStep }

    public static func positionName(_ p: Int) -> String {
        if p >= 0 && p <= 8 { return p % 2 == 0 ? "line \(p / 2 + 1)" : "space \(p / 2 + 1)" }
        return p < 0 ? "\(-p) below line 1" : "\(p - 8) above line 5"
    }
}
