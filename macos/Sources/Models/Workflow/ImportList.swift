import Foundation
import Observation

/// One media file a source holds, as `scan-source --list` reports it. Nothing is
/// read from the file itself: no date, no metadata, only where it is and its size.
struct ImportFile: Decodable, Hashable, Identifiable {
    let path: String
    let name: String
    let size: Int64

    var id: String { path }
}

/// The folders and files added to an import beside the profile's source, the files
/// scan-source found in all of them, and which of those the user ticked or left out.
///
/// It decides nothing about the files: the list and its camera order are the
/// script's answer, and what it holds is turned into `--source` and `--files-from`
/// by the session.
@Observable
final class ImportList {
    /// Folders and single files added with Add… or by dropping, in the order added.
    private(set) var added: [String] = []
    /// The added paths that are single files rather than folders. A file is listed
    /// for the run by itself, under its folder as the source.
    private(set) var addedFiles: Set<String> = []
    /// What scan-source listed, in camera order, for `scannedSources`.
    private(set) var files: [ImportFile] = []
    /// The sources the listed files were read from; nil until a scan has answered.
    private(set) var scannedSources: [String]?
    /// Files the user took out of the import. They stay on the card, untouched.
    private(set) var removed: Set<String> = []
    /// The ticked files, which the selection bar acts on.
    private(set) var ticked: Set<String> = []
    /// The file last ticked or unticked without Shift, where a Shift-tick's range starts.
    private var anchor: String?

    /// Add folders and files. One already added is not added twice.
    func add(_ path: String, isFolder: Bool) {
        let path = Self.normalized(path)
        guard !path.isEmpty, !added.contains(path) else { return }
        added.append(path)
        if !isFolder {
            addedFiles.insert(path)
        }
    }

    /// Take an added folder or file back out of the import.
    func removeSource(_ path: String) {
        added.removeAll { $0 == path }
        addedFiles.remove(path)
    }

    /// The scan's answer for `sources`. An answer for sources that have since
    /// changed is dropped: it lists files that are no longer what the import holds.
    /// Ticks and removals of files the new answer still lists are kept.
    func noteScan(_ listed: [ImportFile], for sources: [String]) {
        files = listed
        scannedSources = sources
        let present = Set(listed.map(\.path))
        removed.formIntersection(present)
        ticked.formIntersection(present)
        if let anchor, !present.contains(anchor) {
            self.anchor = nil
        }
    }

    /// Whether the listed files are the scan of exactly these sources.
    func isScanCurrent(for sources: [String]) -> Bool {
        scannedSources == sources
    }

    /// The listed files still in the import, in camera order.
    var included: [ImportFile] {
        files.filter { !removed.contains($0.path) }
    }

    // MARK: - Ticking

    func isTicked(_ path: String) -> Bool {
        ticked.contains(path)
    }

    /// Tick or untick a file. With Shift, every included file from the last one
    /// ticked or unticked to this one takes the state this one takes, as a range
    /// is selected in a Finder list.
    func tick(_ path: String, extendingRange: Bool = false) {
        let becomesTicked = !ticked.contains(path)
        let visible = included.map(\.path)
        if extendingRange, let anchor,
           let from = visible.firstIndex(of: anchor), let to = visible.firstIndex(of: path) {
            let range = visible[min(from, to)...max(from, to)]
            if becomesTicked {
                ticked.formUnion(range)
            } else {
                ticked.subtract(range)
            }
            return
        }
        if becomesTicked {
            ticked.insert(path)
        } else {
            ticked.remove(path)
        }
        anchor = path
    }

    func selectAll() {
        ticked = Set(included.map(\.path))
    }

    func unselectAll() {
        ticked = []
        anchor = nil
    }

    /// Leave the ticked files out of the import, and return them so the removal can
    /// be undone.
    @discardableResult
    func removeTicked() -> Set<String> {
        let taken = ticked
        removed.formUnion(taken)
        ticked = []
        anchor = nil
        return taken
    }

    /// Put files taken out of the import back in.
    func restore(_ paths: Set<String>) {
        removed.subtract(paths)
    }

    /// A path as the scripts will be given it: no trailing slash, `.` and `..` resolved.
    static func normalized(_ path: String) -> String {
        guard !path.isEmpty else { return "" }
        return URL(fileURLWithPath: path).standardizedFileURL.path
    }
}
