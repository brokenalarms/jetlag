import XCTest
@testable import Jetlag

/// The import's list of files: what scan-source answered, the ticks the selection
/// bar acts on, and the files left out of the run.
final class ImportListTests: XCTestCase {

    private func file(_ name: String) -> ImportFile {
        ImportFile(path: "/Volumes/Card/DCIM/\(name)", name: name, size: 1)
    }

    private func list(_ names: [String]) -> ImportList {
        let list = ImportList()
        list.noteScan(names.map(file), for: ["/Volumes/Card/DCIM"])
        return list
    }

    private func path(_ name: String) -> String { "/Volumes/Card/DCIM/\(name)" }

    func testAScanLineDecodesWithNothingButPathNameAndSize() throws {
        let line = #"{"path": "/Volumes/Card/C0001.MP4", "name": "C0001.MP4", "size": 4096}"#
        let decoded = try JSONDecoder().decode(ImportFile.self, from: Data(line.utf8))
        XCTAssertEqual(decoded, ImportFile(path: "/Volumes/Card/C0001.MP4", name: "C0001.MP4", size: 4096))
    }

    func testFilesKeepTheOrderTheScanGaveThem() {
        let list = list(["C0999.MP4", "C1000.MP4", "C0001.MP4"])
        XCTAssertEqual(list.included.map(\.name), ["C0999.MP4", "C1000.MP4", "C0001.MP4"])
    }

    func testAPathAddedTwiceIsAddedOnce() {
        let list = ImportList()
        list.add("/Volumes/Card/DCIM/", isFolder: true)
        list.add("/Volumes/Card/DCIM", isFolder: true)
        XCTAssertEqual(list.added, ["/Volumes/Card/DCIM"])
    }

    func testAnAddedFileIsKnownAsAFile() {
        let list = ImportList()
        list.add("/Volumes/Card/DCIM/C0001.MP4", isFolder: false)
        list.add("/Volumes/Other/DCIM", isFolder: true)
        XCTAssertEqual(list.addedFiles, ["/Volumes/Card/DCIM/C0001.MP4"])

        list.removeSource("/Volumes/Card/DCIM/C0001.MP4")
        XCTAssertEqual(list.added, ["/Volumes/Other/DCIM"])
        XCTAssertTrue(list.addedFiles.isEmpty)
    }

    func testTickingTogglesOneFile() {
        let list = list(["A.MP4", "B.MP4"])
        list.tick(path("A.MP4"))
        XCTAssertEqual(list.ticked, [path("A.MP4")])
        list.tick(path("A.MP4"))
        XCTAssertTrue(list.ticked.isEmpty)
    }

    func testShiftTickingTicksTheRangeFromTheLastTick() {
        let list = list(["A.MP4", "B.MP4", "C.MP4", "D.MP4", "E.MP4"])
        list.tick(path("B.MP4"))
        list.tick(path("D.MP4"), extendingRange: true)
        XCTAssertEqual(list.ticked, Set(["B.MP4", "C.MP4", "D.MP4"].map(path)))
    }

    func testShiftTickingUpwardsTicksTheSameRange() {
        let list = list(["A.MP4", "B.MP4", "C.MP4", "D.MP4"])
        list.tick(path("D.MP4"))
        list.tick(path("B.MP4"), extendingRange: true)
        XCTAssertEqual(list.ticked, Set(["B.MP4", "C.MP4", "D.MP4"].map(path)))
    }

    func testShiftTickingATickedFileUnticksTheRange() {
        let list = list(["A.MP4", "B.MP4", "C.MP4", "D.MP4"])
        list.selectAll()
        list.tick(path("A.MP4"))
        list.tick(path("C.MP4"), extendingRange: true)
        XCTAssertEqual(list.ticked, [path("D.MP4")])
    }

    func testShiftTickingWithNothingTickedBeforeTicksOneFile() {
        let list = list(["A.MP4", "B.MP4", "C.MP4"])
        list.tick(path("C.MP4"), extendingRange: true)
        XCTAssertEqual(list.ticked, [path("C.MP4")])
    }

    func testSelectAllTicksEveryIncludedFileAndUnselectAllClearsThem() {
        let list = list(["A.MP4", "B.MP4", "C.MP4"])
        list.tick(path("B.MP4"))
        list.removeTicked()
        list.selectAll()
        XCTAssertEqual(list.ticked, Set(["A.MP4", "C.MP4"].map(path)))
        list.unselectAll()
        XCTAssertTrue(list.ticked.isEmpty)
    }

    func testRemovedFilesLeaveTheImportAndCanBePutBack() {
        let list = list(["A.MP4", "B.MP4", "C.MP4"])
        list.tick(path("A.MP4"))
        list.tick(path("C.MP4"))
        let taken = list.removeTicked()

        XCTAssertEqual(list.included.map(\.name), ["B.MP4"])
        XCTAssertTrue(list.ticked.isEmpty)

        list.restore(taken)
        XCTAssertEqual(list.included.map(\.name), ["A.MP4", "B.MP4", "C.MP4"])
    }

    func testARescanKeepsTheTicksAndRemovalsOfFilesItStillLists() {
        let list = list(["A.MP4", "B.MP4", "C.MP4"])
        list.tick(path("A.MP4"))
        list.removeTicked()
        list.tick(path("B.MP4"))

        list.noteScan(["B.MP4", "D.MP4"].map(file), for: ["/Volumes/Card/DCIM", "/Volumes/Other"])

        XCTAssertTrue(list.removed.isEmpty)
        XCTAssertEqual(list.ticked, [path("B.MP4")])
        XCTAssertTrue(list.isScanCurrent(for: ["/Volumes/Card/DCIM", "/Volumes/Other"]))
        XCTAssertFalse(list.isScanCurrent(for: ["/Volumes/Card/DCIM"]))
    }
}
