import XCTest
@testable import FairyLessons

/// The Python reference (deck/alto_clef_lesson.py) writes play/alto_clef_lesson.json. These tests read that file and check that the Swift arithmetic gives the same answers for every clef and every quiz question.
private struct ClefInfo: Decodable { let lines: [String]; let spaces: [String]; let middle_c_on_line: Int? }
private struct Viola: Decodable { let string: String; let position: Int; let position_name: String; let on_a_space: Bool }
private struct Alto: Decodable { let lines_bottom_to_top: [String]; let spaces_bottom_to_top: [String]; let middle_c_on_line: Int; let viola_open_strings: [Viola] }
private struct Conv: Decodable { let alto_vs_treble_steps_lower: Int; let alto_vs_bass_steps_higher: Int }
private struct Q: Decodable { let kind: String; let position: Int?; let answer: String?; let full: String?; let note: String?; let answer_position: Int?; let answer_text: String?; let steps_lower: Int? }
private struct Lesson: Decodable { let all_clefs: [String: ClefInfo]; let alto: Alto; let conversions: Conv; let quiz: [Q] }

final class FairyLessonsTests: XCTestCase {
    private func lesson() throws -> Lesson {
        var dir = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { dir.deleteLastPathComponent() }          // .../nurse_station
        return try JSONDecoder().decode(Lesson.self, from: Data(contentsOf: dir.appendingPathComponent("play/alto_clef_lesson.json")))
    }

    func testAltoStaffMatchesTheLessonAndThePicture() throws {
        let (lines, spaces) = StaffMath.staffNames(.alto)
        XCTAssertEqual(lines, ["F3", "A3", "C4", "E4", "G4"])
        XCTAssertEqual(spaces, ["G3", "B3", "D4", "F4"])
        XCTAssertEqual(StaffMath.middleCLine(.alto), 3)
        let l = try lesson()
        XCTAssertEqual(lines, l.alto.lines_bottom_to_top)
        XCTAssertEqual(spaces, l.alto.spaces_bottom_to_top)
    }

    func testEveryClefAgreesWithPython() throws {
        let l = try lesson()
        XCTAssertEqual(Set(l.all_clefs.keys), Set(Clef.allCases.map { $0.rawValue }))
        for clef in Clef.allCases {
            let want = try XCTUnwrap(l.all_clefs[clef.rawValue])
            let got = StaffMath.staffNames(clef)
            XCTAssertEqual(got.lines, want.lines, clef.rawValue)
            XCTAssertEqual(got.spaces, want.spaces, clef.rawValue)
            XCTAssertEqual(StaffMath.middleCLine(clef), want.middle_c_on_line, clef.rawValue)
        }
    }

    func testConversionsAndSameStaffAsFClefOnLine3() throws {
        let l = try lesson()
        XCTAssertEqual(-StaffMath.shift(from: .treble, to: .alto), l.conversions.alto_vs_treble_steps_lower)
        XCTAssertEqual(StaffMath.shift(from: .bass, to: .alto), l.conversions.alto_vs_bass_steps_higher)
        XCTAssertEqual(StaffMath.staffNames(.baritone).lines, ["B2", "D3", "F3", "A3", "C4"])            // the baritone C clef reads like an F clef on line 3
    }

    func testEveryQuizAnswerIsWhatSwiftComputes() throws {
        let l = try lesson()
        XCTAssertEqual(l.quiz.count, 17)
        var kinds = Set<String>()
        for q in l.quiz {
            kinds.insert(q.kind)
            switch q.kind {
            case "alto_position_to_note":
                let p = StaffMath.pitch(clef: .alto, position: try XCTUnwrap(q.position))
                XCTAssertEqual(String(p.letter), q.answer)
                XCTAssertEqual(p.name, q.full)
            case "alto_note_to_position":
                let p = try XCTUnwrap(Pitch(name: try XCTUnwrap(q.note)))
                let pos = StaffMath.position(clef: .alto, pitch: p)
                XCTAssertEqual(pos, q.answer_position)
                XCTAssertEqual(StaffMath.positionName(pos), q.answer_text)
            case "treble_vs_alto":
                let pos = try XCTUnwrap(q.position)
                XCTAssertEqual(StaffMath.pitch(clef: .alto, position: pos).name, q.answer)
                XCTAssertEqual(StaffMath.pitch(clef: .treble, position: pos).step - StaffMath.pitch(clef: .alto, position: pos).step, q.steps_lower)
            default: XCTFail("unknown kind \(q.kind)")
            }
        }
        XCTAssertEqual(kinds, ["alto_position_to_note", "alto_note_to_position", "treble_vs_alto"])
    }

    func testViolaOpenStringsAreAllOnSpacesAndAgreeWithPython() throws {
        let l = try lesson()
        XCTAssertEqual(l.alto.viola_open_strings.map { $0.string }, ["C3", "G3", "D4", "A4"])
        for s in l.alto.viola_open_strings {
            let p = try XCTUnwrap(Pitch(name: s.string))
            let pos = StaffMath.position(clef: .alto, pitch: p)
            XCTAssertEqual(pos, s.position, s.string)
            XCTAssertEqual(StaffMath.positionName(pos), s.position_name, s.string)
            XCTAssertTrue(pos % 2 != 0 && s.on_a_space, s.string)
        }
    }

    private struct TBClef: Decodable { let lines: [String]; let spaces: [String]; let middle_c_position: Int }
    private struct TBQ: Decodable { let kind: String; let clef: String?; let position: Int?; let answer: String?; let full: String?; let note: String?; let answer_position: Int?; let treble: String?; let steps_lower: Int? }
    private struct TB: Decodable { let clefs: [String: TBClef]; let quiz: [TBQ]; let bass_vs_treble_steps_lower: Int }

    func testTrebleAndBassUnitAgreesWithPython() throws {
        var dir = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { dir.deleteLastPathComponent() }
        let tb = try JSONDecoder().decode(TB.self, from: Data(contentsOf: dir.appendingPathComponent("play/treble_bass_lesson.json")))
        for clef in [Clef.treble, Clef.bass] {
            let want = try XCTUnwrap(tb.clefs[clef.rawValue])
            XCTAssertEqual(StaffMath.staffNames(clef).lines, want.lines)
            XCTAssertEqual(StaffMath.staffNames(clef).spaces, want.spaces)
            XCTAssertEqual(StaffMath.position(clef: clef, pitch: Pitch(step: Pitch.middleC)), want.middle_c_position)
        }
        XCTAssertEqual(-StaffMath.shift(from: .treble, to: .bass), tb.bass_vs_treble_steps_lower)
        XCTAssertEqual(tb.quiz.count, 27)
        for q in tb.quiz {
            switch q.kind {
            case "position_to_note":
                let clef = try XCTUnwrap(Clef(rawValue: try XCTUnwrap(q.clef)))
                let p = StaffMath.pitch(clef: clef, position: try XCTUnwrap(q.position))
                XCTAssertEqual(String(p.letter), q.answer)
                XCTAssertEqual(p.name, q.full)
            case "note_to_position":
                let clef = try XCTUnwrap(Clef(rawValue: try XCTUnwrap(q.clef)))
                XCTAssertEqual(StaffMath.position(clef: clef, pitch: try XCTUnwrap(Pitch(name: try XCTUnwrap(q.note)))), q.answer_position)
            case "treble_vs_bass":
                let pos = try XCTUnwrap(q.position)
                XCTAssertEqual(StaffMath.pitch(clef: .treble, position: pos).name, q.treble)
                XCTAssertEqual(StaffMath.pitch(clef: .bass, position: pos).name, q.answer)
                XCTAssertEqual(StaffMath.pitch(clef: .treble, position: pos).step - StaffMath.pitch(clef: .bass, position: pos).step, q.steps_lower)
            default: XCTFail("unknown kind \(q.kind)")
            }
        }
    }

    func testPitchNamesRoundTripAndBadNamesAreNil() {
        for step in 0..<60 { XCTAssertEqual(Pitch(name: Pitch(step: step).name)?.step, step) }
        XCTAssertEqual(Pitch(name: "C4")?.step, 28)
        for bad in ["", "C", "H4", "c4", "C-1", "4C", "C4x", "CC"] { XCTAssertNil(Pitch(name: bad), bad) }
    }

    func testLedgerPositionNames() {
        XCTAssertEqual(StaffMath.positionName(-2), "2 below line 1")
        XCTAssertEqual(StaffMath.positionName(10), "2 above line 5")
        XCTAssertEqual(StaffMath.positionName(0), "line 1")
        XCTAssertEqual(StaffMath.positionName(7), "space 4")
        XCTAssertEqual(StaffMath.pitch(clef: .alto, position: -2).name, "D3")                  // two steps below line 1 in the alto clef
    }
}
