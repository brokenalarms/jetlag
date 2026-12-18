import XCTest
@testable import Jetlag

/// Every control of the import maps to a parameter of the command line, and the
/// app does nothing with the files itself: added folders and files become
/// `--source`, the files left in the import become the `--files-from` list, and
/// Archive Source files them into a folder on the source they came from.
final class ImportArgsTests: XCTestCase {

    private var tempDirs: [String] = []

    override func tearDown() {
        super.tearDown()
        for dir in tempDirs {
            try? FileManager.default.removeItem(atPath: dir)
        }
        tempDirs = []
    }

    /// A folder standing in for a card, holding empty files with these names.
    private func makeCard(_ names: [String] = []) throws -> String {
        let path = ImportList.normalized(NSTemporaryDirectory() + UUID().uuidString)
        try FileManager.default.createDirectory(atPath: path, withIntermediateDirectories: true)
        for name in names {
            FileManager.default.createFile(atPath: path + "/" + name, contents: Data())
        }
        tempDirs.append(path)
        return path
    }

    private func makeSession(source: String = "/Volumes/TestCard/DCIM") -> WorkflowSession {
        let profile = MediaProfile(type: .video, sourceDir: source, readyDir: "/tmp/ready",
                                   fileExtensions: [".mp4"])
        let session = WorkflowSession(profile: profile, profileName: "test-profile")
        session.enabledSteps = Set(session.availableSteps)
        return session
    }

    /// The scan's answer for the session's current sources, as scan-source gives it.
    private func scan(_ session: WorkflowSession, _ paths: [String]) {
        let files = paths.map { ImportFile(path: $0, name: ($0 as NSString).lastPathComponent, size: 0) }
        session.importList.noteScan(files, for: session.sources)
    }

    private func values(of flag: String, in args: [String]) -> [String] {
        args.indices.filter { args[$0] == flag && $0 + 1 < args.count }.map { args[$0 + 1] }
    }

    // MARK: - The profile's source alone

    func testTheProfilesSourceAloneRunsAsAWholeFolder() {
        let session = makeSession()
        scan(session, ["/Volumes/TestCard/DCIM/C0001.MP4"])
        let args = session.buildPipelineArgs().args

        XCTAssertEqual(values(of: "--source", in: args), ["/Volumes/TestCard/DCIM"])
        XCTAssertFalse(args.contains("--files-from"))
        XCTAssertFalse(session.listsFiles)
        XCTAssertNil(session.importedFileCount)
    }

    func testTicksAndTheViewChangeNoParameter() {
        let session = makeSession()
        scan(session, ["/Volumes/TestCard/DCIM/C0001.MP4", "/Volumes/TestCard/DCIM/C0002.MP4"])
        let before = session.buildPipelineArgs().args

        session.importList.tick("/Volumes/TestCard/DCIM/C0001.MP4")
        session.importList.selectAll()
        session.importList.unselectAll()

        XCTAssertEqual(session.buildPipelineArgs().args, before)
    }

    // MARK: - Files left out, folders and files added

    func testRemovingAFileListsTheRestForTheRun() throws {
        let card = try makeCard(["C0001.MP4", "C0002.MP4", "C0003.MP4"])
        let session = makeSession(source: card)
        scan(session, ["C0001.MP4", "C0002.MP4", "C0003.MP4"].map { card + "/" + $0 })

        session.importList.tick(card + "/C0002.MP4")
        session.importList.removeTicked()
        let args = session.buildPipelineArgs().args

        XCTAssertEqual(values(of: "--source", in: args), [card])
        XCTAssertEqual(values(of: "--files-from", in: args), [try XCTUnwrap(session.fileListPath)])
        XCTAssertEqual(session.fileListContents, "\(card)/C0001.MP4\n\(card)/C0003.MP4\n")
        XCTAssertEqual(session.importedFileCount, 2)
    }

    func testEachAddedFolderIsASourceAndAnAddedFileIsListedUnderItsFolder() throws {
        let card = try makeCard(["C0001.MP4"])
        let second = try makeCard(["GOPR0001.MP4"])
        let loose = try makeCard(["DJI_0001.MP4"])
        let session = makeSession(source: card)
        session.importList.add(second, isFolder: true)
        session.importList.add(loose + "/DJI_0001.MP4", isFolder: false)
        scan(session, [card + "/C0001.MP4", second + "/GOPR0001.MP4", loose + "/DJI_0001.MP4"])

        let args = session.buildPipelineArgs().args

        XCTAssertEqual(values(of: "--source", in: args), [card, second, loose])
        XCTAssertEqual(session.listedFiles,
                       [card + "/C0001.MP4", second + "/GOPR0001.MP4", loose + "/DJI_0001.MP4"])
    }

    func testTheSameFilesAlwaysNameTheSameListAndOtherFilesAnother() throws {
        let card = try makeCard(["A.MP4", "B.MP4"])
        let session = makeSession(source: card)
        session.importList.add(card + "/A.MP4", isFolder: false)
        scan(session, [card + "/A.MP4", card + "/B.MP4"])
        let first = try XCTUnwrap(session.fileListPath)

        let again = makeSession(source: card)
        again.importList.add(card + "/A.MP4", isFolder: false)
        scan(again, [card + "/A.MP4", card + "/B.MP4"])
        XCTAssertEqual(again.fileListPath, first)

        again.importList.tick(card + "/B.MP4")
        again.importList.removeTicked()
        XCTAssertNotEqual(again.fileListPath, first)
    }

    func testLeavingAFileOutMakesThePreviewStale() throws {
        let card = try makeCard(["A.MP4", "B.MP4"])
        let session = makeSession(source: card)
        session.importList.add(card + "/A.MP4", isFolder: false)
        scan(session, [card + "/A.MP4", card + "/B.MP4"])
        session.noteRunStarted()
        session.noteRunFinished()

        session.importList.tick(card + "/B.MP4")
        session.importList.removeTicked()
        session.applyMode = true

        XCTAssertTrue(session.requestDryRunAssentIfNeeded())
        XCTAssertEqual(session.dryRunStaleReason, .settingsChanged)
    }

    func testTheWrittenListIsTheOneTheArgumentsName() throws {
        let card = try makeCard(["A.MP4", "B.MP4"])
        let session = makeSession(source: card)
        session.importList.add(card + "/B.MP4", isFolder: false)
        scan(session, [card + "/A.MP4", card + "/B.MP4"])

        try session.writeFileList()
        let path = try XCTUnwrap(values(of: "--files-from", in: session.buildPipelineArgs().args).first)
        XCTAssertEqual(try String(contentsOfFile: path, encoding: .utf8), "\(card)/A.MP4\n\(card)/B.MP4\n")
        try? FileManager.default.removeItem(atPath: path)
    }

    // MARK: - Readiness

    func testAListedImportWaitsForItsFilesToBeRead() throws {
        let card = try makeCard(["A.MP4"])
        let second = try makeCard(["B.MP4"])
        let session = makeSession(source: card)
        session.importList.add(second, isFolder: true)

        XCTAssertEqual(session.validateImport(), Strings.Workflow.importReading)
        XCTAssertFalse(session.isStepReady(.ingest))

        scan(session, [card + "/A.MP4", second + "/B.MP4"])
        XCTAssertNil(session.validateImport())
        XCTAssertTrue(session.isStepReady(.ingest))
    }

    func testAnImportWithEveryFileLeftOutCannotRun() throws {
        let card = try makeCard(["A.MP4"])
        let session = makeSession(source: card)
        scan(session, [card + "/A.MP4"])
        session.importList.selectAll()
        session.importList.removeTicked()

        XCTAssertEqual(session.validateImport(), Strings.Workflow.importEmpty)
    }

    func testAnAddedFolderThatIsGoneStopsTheRun() throws {
        let card = try makeCard(["A.MP4"])
        let session = makeSession(source: card)
        session.importList.add("/nonexistent/card", isFolder: true)
        XCTAssertEqual(session.validateImport(), Strings.Errors.directoryNotFound)
    }

    // MARK: - Archive Source

    func testListedFilesAreFiledIntoTheGroupFolderOnTheirSource() throws {
        let card = try makeCard(["A.MP4", "B.MP4"])
        let session = makeSession(source: card)
        session.group = "Japan"
        session.importList.add(card + "/A.MP4", isFolder: false)
        scan(session, [card + "/A.MP4", card + "/B.MP4"])
        let args = session.buildPipelineArgs().args

        XCTAssertEqual(values(of: "--archived-name", in: args), ["Japan"])
        XCTAssertFalse(args.contains("--archive-destination"))
        XCTAssertEqual(session.archiveFolderPreview, [card + "/Japan/"])
        XCTAssertNil(session.validateArchiveSource())
    }

    func testWithNoGroupTheFolderIsNamedForTheDayTheFilesWereCopied() throws {
        let card = try makeCard(["A.MP4"])
        let session = makeSession(source: card)
        session.importList.add(card + "/A.MP4", isFolder: false)

        let today = WorkflowSession.archivedNameDate(Date())
        XCTAssertEqual(session.archiveFolder, "copied \(today)")
    }

    func testTheArchiveFolderIsOneFolderNotAPath() throws {
        let card = try makeCard(["A.MP4"])
        let session = makeSession(source: card)
        session.importList.add(card + "/A.MP4", isFolder: false)

        session.archiveFolder = "Japan/Tokyo"
        XCTAssertEqual(session.validateArchiveSource(), Strings.Workflow.archiveFolderNested)
        session.archiveFolder = "  "
        XCTAssertEqual(session.validateArchiveSource(), Strings.Workflow.archiveFolderRequired)
    }

    // MARK: - Show commands

    func testTheCommandLineQuotesWhatTheShellWouldSplit() {
        XCTAssertEqual(WorkflowSession.shellQuoted("/Volumes/CARD/DCIM"), "/Volumes/CARD/DCIM")
        XCTAssertEqual(WorkflowSession.shellQuoted("/Volumes/My Card"), "'/Volumes/My Card'")
        XCTAssertEqual(WorkflowSession.shellQuoted("it's"), #"'it'\''s'"#)
        XCTAssertEqual(WorkflowSession.shellQuoted(""), "''")
    }

    func testTheCommandLineIsTheScriptAndTheRunsArguments() {
        let session = makeSession(source: "/Volumes/My Card/DCIM")
        let line = session.commandLine(scriptsDirectory: "/Applications/Jetlag.app/Contents/Resources/scripts")

        XCTAssertTrue(line.hasPrefix("/Applications/Jetlag.app/Contents/Resources/scripts/media-pipeline.sh --profile test-profile"))
        XCTAssertTrue(line.contains("--source '/Volumes/My Card/DCIM'"))
    }
}
