import XCTest
@testable import Jetlag

/// Stands in for scan-source: records what it was asked and replays the lines
/// given for it.
private final class RecordingScanLauncher: ScriptLaunching {
    private let lines: [String]
    private(set) var calls: [(script: String, args: [String])] = []

    init(_ lines: [String]) {
        self.lines = lines
    }

    func run(script: String, args: [String]) -> (process: ScriptProcess, stream: AsyncStream<LogLine>) {
        calls.append((script, args))
        let lines = self.lines
        let stream = AsyncStream<LogLine> { continuation in
            for line in lines {
                continuation.yield(LogLine(text: line, stream: .stdout))
            }
            continuation.finish()
        }
        return (ScriptProcess(processIdentifier: -1), stream)
    }
}

/// The import's list is scan-source's answer: the app asks it about every source
/// and shows what it lists, in the order it lists it.
final class ImportScanTests: XCTestCase {

    private func session(source: String) -> WorkflowSession {
        WorkflowSession(
            profile: MediaProfile(type: .video, sourceDir: source, fileExtensions: [".mp4", ".mov"]),
            profileName: "test-profile")
    }

    func testEverySourceIsAskedForInOneListing() async {
        let launcher = RecordingScanLauncher([])
        let state = AppState(launcher: launcher)
        state.workflowSession = session(source: "/Volumes/A/DCIM")
        state.workflowSession.importList.add("/Volumes/B/DCIM/C0001.MP4", isFolder: false)

        await state.scanImport()

        XCTAssertEqual(launcher.calls.map(\.script), ["scan-source.sh"])
        XCTAssertEqual(launcher.calls.first?.args,
                       ["/Volumes/A/DCIM", "/Volumes/B/DCIM/C0001.MP4", "--list", "--extensions", ".mp4", ".mov"])
    }

    func testTheListIsWhatTheScriptPrintedInItsOrder() async {
        let launcher = RecordingScanLauncher([
            #"{"path": "/Volumes/A/DCIM/GOPR9.MP4", "name": "GOPR9.MP4", "size": 10}"#,
            "Scanning…",
            #"{"path": "/Volumes/A/DCIM/GOPR10.MP4", "name": "GOPR10.MP4", "size": 20}"#,
        ])
        let state = AppState(launcher: launcher)
        state.workflowSession = session(source: "/Volumes/A/DCIM")

        await state.scanImport()

        let list = state.workflowSession.importList
        XCTAssertEqual(list.files.map(\.name), ["GOPR9.MP4", "GOPR10.MP4"])
        XCTAssertTrue(list.isScanCurrent(for: ["/Volumes/A/DCIM"]))
    }

    func testAnImportWithNoSourceAsksNothing() async {
        let launcher = RecordingScanLauncher([])
        let state = AppState(launcher: launcher)
        state.workflowSession = session(source: "")

        await state.scanImport()

        XCTAssertTrue(launcher.calls.isEmpty)
        XCTAssertTrue(state.workflowSession.importList.files.isEmpty)
    }

    func testARunGivenItsFilesIsCountedFromTheListNotByAnotherScan() throws {
        let card = ImportList.normalized(NSTemporaryDirectory() + UUID().uuidString)
        try FileManager.default.createDirectory(atPath: card, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(atPath: card) }
        let session = session(source: card)
        session.importList.add(card + "/A.MP4", isFolder: false)
        session.importList.noteScan(
            [ImportFile(path: card + "/A.MP4", name: "A.MP4", size: 0),
             ImportFile(path: card + "/B.MP4", name: "B.MP4", size: 0)],
            for: session.sources)

        XCTAssertEqual(session.importedFileCount, 2)
    }
}
