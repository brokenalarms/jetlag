import AppKit
import SwiftUI
import XCTest
@testable import Jetlag

/// The theme's two accessibility floors.
///
/// Text: macOS's guidelines put the smallest legible text at 10 pt. Labels at
/// 7 and 9 pt once slipped in, so every AppKit font the theme hands out is
/// checked against `Typography.minimumSize`, and that floor against 10.
///
/// Colour: the workflow steps share one brand accent (`AccentColor`, whose
/// light-mode appearance is darker so it stays readable on white) and are told
/// apart by symbol. A step given its own neon colour again would bring back
/// colours with no light-mode appearance, unreadable in light mode.
final class ThemeTests: XCTestCase {

    func testMinimumTextSizeIsTenPoints() {
        XCTAssertEqual(Theme.Typography.minimumSize, 10)
    }

    func testAppKitFontsMeetTheMinimumSize() {
        let fonts: [(String, NSFont)] = [
            ("nsFileMono", Theme.Typography.nsFileMono),
            ("nsFile", Theme.Typography.nsFile),
            ("nsDetail", Theme.Typography.nsDetail),
            ("nsLog", Theme.Typography.nsLog),
        ]
        for (name, font) in fonts {
            XCTAssertGreaterThanOrEqual(font.pointSize, Theme.Typography.minimumSize, name)
        }
    }

    func testEveryStepUsesTheBrandAccent() {
        let steps: [(String, Color)] = [
            ("ingest", Theme.Accent.ingest),
            ("tag", Theme.Accent.tag),
            ("fixTimestamps", Theme.Accent.fixTimestamps),
            ("organize", Theme.Accent.organize),
            ("gyroflow", Theme.Accent.gyroflow),
            ("archiveSource", Theme.Accent.archiveSource),
            ("highlight", Theme.Accent.highlight),
        ]
        for (name, color) in steps {
            XCTAssertEqual(color, Color.accentColor, name)
        }
    }

    /// Camera colours come from design/tokens.json by way of colour sets named here;
    /// design/tests checks every generated set is named in Theme.swift.
    func testCameraColorsAreKeyedByTheMakeFilesRecord() {
        XCTAssertEqual(Theme.Camera.colorsetName(make: "GoPro"), "CameraGoPro")
        XCTAssertEqual(Theme.Camera.colorsetName(make: "Apple"), "CameraApple")
        XCTAssertEqual(Theme.Camera.colorsetName(make: "DJI"), "CameraDJI")
        XCTAssertEqual(Theme.Camera.colorsetName(make: "FUJIFILM"), "CameraFujifilm")
        XCTAssertEqual(Theme.Camera.colorsetName(make: " Sony "), "CameraSony")
    }

    func testUnknownOrMissingMakeHasNoCameraColor() {
        XCTAssertNil(Theme.Camera.colorsetName(make: "Panasonic"))
        XCTAssertNil(Theme.Camera.colorsetName(make: nil))
        XCTAssertNil(Theme.Camera.color(make: nil))
    }
}
