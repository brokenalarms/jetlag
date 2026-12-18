import Foundation
import Observation

@Observable
final class WorkflowSession {
    var profileName: String
    var workingProfile: MediaProfile

    /// A new source folder is a new batch of footage, so any zone declared for
    /// the previous one is dropped: the declaration has to be made against the
    /// files it will label, never inherited from an earlier, unrelated import.
    var sourceDir: Dirtyable<String> {
        didSet {
            guard sourceDir.current != oldValue.current else { return }
            timezone = Dirtyable("")
        }
    }
    /// The source as last chosen — the profile's own, a folder browsed to, or a
    /// typed path once it is entered — not each keystroke on the way to it.
    /// Whatever reads the source keys on this, so a half-typed path is never walked.
    private(set) var chosenSource: String
    /// Whether the chosen source holds files with a timestamp in their names;
    /// false until it has been read.
    private(set) var sourceHasTimestampedNames = false
    var readyDir: Dirtyable<String>
    var tags: Dirtyable<[String]?>
    var timezone: Dirtyable<String>

    var group: String = ""
    var copyCompanionFiles: Bool = false
    var applyMode: Bool = false
    var inferFromFilenames: Bool = false
    var timeOffsetSeconds: Int?
    var updateFilenameDates: Bool = false

    /// What the last run's batch checks found. The findings outlive the run that
    /// made them, because they are the preview the user reads before deciding to
    /// apply, and an apply asks about them first.
    private(set) var reportedChecks: [BatchCheck] = []
    /// The findings the user is being asked about: the ones a run stopped on, or,
    /// before an apply, the ones its preview found.
    var pendingChecks: [BatchCheck] = []
    /// The assent flags answered for this click, which the next run carries.
    var grantedAssent: Set<String> = []

    /// Whether the run a conflict alert asks about was an apply. A finished
    /// apply has dropped back to preview mode before the user answers, so the
    /// answer needs this to re-run what was actually refused.
    private var conflictedRunWasApply = false

    /// Where the archived source folder lands and what it is called. Both are
    /// overrides on top of archiving in place under "<source> - copied <date>",
    /// which is what the folder does when the user changes neither.
    var archiveDestinationOverride: String?
    var renameSourceDir: Bool = true
    var archivedNameOverride: String?
    /// The folder on the card the listed files are filed into, when the user named
    /// it; otherwise the group, or the date they were copied.
    var archiveFolderOverride: String?

    /// Folders and files added beside the profile's source, and which of their
    /// files the user left out.
    let importList = ImportList()

    /// Why the apply about to start was never previewed, which is the whole of
    /// what the question asks.
    enum DryRunStaleReason {
        case noDryRun
        case settingsChanged
    }

    /// The settings the last completed dry run previewed. A run that was
    /// cancelled never becomes one: it stopped partway through the files, so
    /// the table it left is not a preview of the whole batch.
    private var lastDryRunArgs: [String]?
    private var runningDryRunArgs: [String]?

    var dryRunStaleReason: DryRunStaleReason?
    var showDryRunStale: Bool = false
    var applyWithoutDryRun: Bool = false

    var enabledSteps: Set<PipelineStep> = []

    /// Whether a Gyroflow install was found on this machine. Without one the
    /// step could only ever skip files, so it is not offered at all. An install
    /// found while the session is open offers the step as a new session would:
    /// on, if the profile asks for it. A re-check that finds the same install
    /// leaves the user's choice alone.
    var gyroflowAvailable: Bool {
        didSet {
            if !gyroflowAvailable {
                enabledSteps.remove(.gyroflow)
            } else if !oldValue, availableSteps.contains(.gyroflow),
                      Self.isOnByDefault(.gyroflow, profile: workingProfile) {
                enabledSteps.insert(.gyroflow)
            }
        }
    }

    init(profile: MediaProfile? = nil, profileName: String = "", gyroflowAvailable: Bool = false) {
        self.profileName = profileName
        self.workingProfile = profile ?? MediaProfile()
        self.sourceDir = Dirtyable(profile?.sourceDir ?? "")
        self.chosenSource = profile?.sourceDir ?? ""
        self.readyDir = Dirtyable(profile?.readyDir ?? "")
        self.tags = Dirtyable(profile?.tags)
        self.timezone = Dirtyable("")
        self.gyroflowAvailable = gyroflowAvailable
        let availableSteps = Self.computeAvailableSteps(
            profile: profile, gyroflowAvailable: gyroflowAvailable
        )
        self.enabledSteps = Set(availableSteps.filter { Self.isOnByDefault($0, profile: profile) })
    }

    /// Whether a step the session offers starts switched on: every one, except
    /// Tag for a profile with no tags to write.
    private static func isOnByDefault(_ step: PipelineStep, profile: MediaProfile?) -> Bool {
        guard step == .tag else { return true }
        return !(profile?.tags ?? []).allSatisfy(\.isEmpty)
    }

    var availableSteps: [PipelineStep] {
        Self.computeAvailableSteps(profile: workingProfile, gyroflowAvailable: gyroflowAvailable)
    }

    func toggle(_ step: PipelineStep) {
        guard !step.isAlwaysOn else { return }
        if enabledSteps.contains(step) {
            enabledSteps.remove(step)
        } else {
            enabledSteps.insert(step)
        }
    }

    /// A finding the running pipeline reported. One it stopped on is asked about
    /// at once; every one is kept for the apply that follows a preview.
    func noteBatchCheck(_ check: BatchCheck) {
        reportedChecks.append(check)
        guard check.refused else { return }
        conflictedRunWasApply = applyMode
        pendingChecks.append(check)
    }

    /// The refused apply had already passed the dry-run question, so its
    /// re-run is not asked again.
    private func resumeConflictedRun() {
        guard conflictedRunWasApply else { return }
        applyMode = true
        applyWithoutDryRun = true
    }

    /// Whether the apply has to stop and ask first: every finding its preview
    /// reported that has an assent flag is something the apply would do to files
    /// the user has not agreed to. Returns true when the question was raised and
    /// the run must not start.
    func requestCheckAssentIfNeeded() -> Bool {
        guard applyMode else { return false }
        let unanswered = reportedChecks.filter { check in
            check.assentFlag.map { !grantedAssent.contains($0) } ?? false
        }
        guard !unanswered.isEmpty else { return false }
        pendingChecks = unanswered
        return true
    }

    /// Whether the user can agree to every finding being asked about; one with no
    /// assent flag can only be fixed at the source.
    var canGrantPendingChecks: Bool {
        !pendingChecks.isEmpty && pendingChecks.allSatisfy { $0.assentFlag != nil }
    }

    /// Record the user's answer, so the next run carries the flags that let it go
    /// on past every finding asked about.
    func grantPendingAssent() {
        grantedAssent.formUnion(pendingChecks.compactMap(\.assentFlag))
        pendingChecks = []
        resumeConflictedRun()
    }

    /// The settings a run would carry, with the answers given for this click
    /// taken out: an override the user just granted is not a setting they
    /// changed, so it never makes the preview they read look stale.
    func comparableArgs() -> [String] {
        buildPipelineArgs().args.filter { !grantedAssent.contains($0) && $0 != Self.applyFlag }
    }

    /// Whether the apply has to stop and ask first: an apply moves and replaces
    /// real files, so the only thing that makes it safe is a preview of this
    /// exact run. Returns true when the question was raised and the run must
    /// not start.
    func requestDryRunAssentIfNeeded() -> Bool {
        guard applyMode, !applyWithoutDryRun else { return false }
        guard let previewed = lastDryRunArgs else {
            dryRunStaleReason = .noDryRun
            showDryRunStale = true
            return true
        }
        guard previewed != comparableArgs() else { return false }
        dryRunStaleReason = .settingsChanged
        showDryRunStale = true
        return true
    }

    /// Record the user's answer, so the apply they insisted on goes ahead.
    func grantDryRunStaleAssent() {
        applyWithoutDryRun = true
        showDryRunStale = false
    }

    /// The offered alternative: preview these settings instead of applying them.
    func startDryRunInstead() {
        applyMode = false
        showDryRunStale = false
    }

    func chooseSource() {
        guard chosenSource != sourceDir.current else { return }
        chosenSource = sourceDir.current
        sourceHasTimestampedNames = false
    }

    /// What reading the chosen source found. Filenames cannot be the timestamp
    /// source for files whose names carry none.
    func noteTimestampedNames(_ found: Bool, in source: String) {
        guard source == chosenSource else { return }
        sourceHasTimestampedNames = found
        if !found {
            inferFromFilenames = false
        }
    }

    /// A dry run counts as the preview only once it has been through every
    /// file, so what it previewed is held until it finishes.
    func noteRunStarted() {
        runningDryRunArgs = applyMode ? nil : comparableArgs()
    }

    func noteRunFinished() {
        if let previewed = runningDryRunArgs {
            lastDryRunArgs = previewed
        }
        runningDryRunArgs = nil
        resetApplyModeAfterRun()
    }

    func noteRunCancelled() {
        if runningDryRunArgs != nil {
            lastDryRunArgs = nil
        }
        runningDryRunArgs = nil
        resetApplyModeAfterRun()
    }

    /// An apply that just finished or was cancelled leaves nothing previewed
    /// for the next one, so the stale-dry-run assent it may have needed must
    /// not carry over — the workflow defaults back to the safe preview.
    private func resetApplyModeAfterRun() {
        guard applyMode else { return }
        applyMode = false
        applyWithoutDryRun = false
    }

    /// Assent covers the run it was given for. A run the user starts themselves
    /// begins without it, so a later batch is never relabelled or replaced unasked.
    func clearRunAssent() {
        grantedAssent = []
        pendingChecks = []
        conflictedRunWasApply = false
        applyWithoutDryRun = false
        showDryRunStale = false
        dryRunStaleReason = nil
    }

    /// The conflict report describes the rows of the run that produced it, so it
    /// is discarded with them rather than carried into the next run's table.
    func clearConflictReport() {
        reportedChecks = []
    }

    private static func computeAvailableSteps(
        profile: MediaProfile?, gyroflowAvailable: Bool
    ) -> [PipelineStep] {
        guard let profile else { return [] }
        var steps: [PipelineStep] = [.ingest, .tag, .fixTimestamps]
        if gyroflowAvailable && profile.gyroflowEnabled == true {
            steps.append(.gyroflow)
        }
        steps.append(contentsOf: [.organize, .archiveSource])
        return steps
    }

    func isStepReady(_ step: PipelineStep) -> Bool {
        switch step {
        case .ingest:
            return validateImport() == nil
        case .organize:
            return validateDirectory(readyDir.current) == nil
        case .fixTimestamps:
            return validateTimezone() == nil
        case .archiveSource:
            return validateArchiveSource() == nil
        case .tag, .gyroflow:
            return true
        }
    }

    /// The source folder as the archive step will act on it: an empty or
    /// trailing-slashed path is not one, and Ingest already reports a missing one.
    private var sourceURL: URL? {
        guard !sourceDir.current.isEmpty else { return nil }
        return URL(fileURLWithPath: sourceDir.current).standardizedFileURL
    }

    var sourceDirName: String { sourceURL?.lastPathComponent ?? "" }

    var defaultArchiveDestination: String {
        sourceURL?.deletingLastPathComponent().path ?? ""
    }

    var defaultArchivedName: String {
        guard let sourceURL else { return "" }
        return Strings.Workflow.archivedNameDefault(
            source: sourceURL.lastPathComponent, date: Self.archivedNameDate(Date())
        )
    }

    static func archivedNameDate(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.string(from: date)
    }

    var archiveDestination: String {
        get { archiveDestinationOverride ?? defaultArchiveDestination }
        set { archiveDestinationOverride = newValue }
    }

    /// The name the folder is left under. Rename off keeps the name it has, so
    /// the step is a plain move into whatever destination was chosen.
    var archivedName: String {
        get { renameSourceDir ? (archivedNameOverride ?? defaultArchivedName) : sourceDirName }
        set { archivedNameOverride = newValue }
    }

    var archivedPath: String {
        URL(fileURLWithPath: archiveDestination)
            .appendingPathComponent(archivedName)
            .standardizedFileURL.path
    }

    /// An archive that resolves back to the source path moves nothing and
    /// renames nothing, so it is not a step that can be run.
    func validateArchiveSource() -> String? {
        if !enabledSteps.contains(.archiveSource) { return nil }
        if listsFiles { return validateArchiveFolder() }
        guard let sourceURL else { return nil }
        if let error = validateDirectory(archiveDestination) { return error }
        if archivedPath == sourceURL.path { return Strings.Workflow.archiveNoChange }
        return nil
    }

    // MARK: - The import's files

    /// Every folder and file in the import: the profile's source first, then what
    /// was added, each once.
    var sources: [String] {
        var seen = Set<String>()
        let primary = ImportList.normalized(sourceDir.current)
        return ([primary] + importList.added).filter { !$0.isEmpty && seen.insert($0).inserted }
    }

    /// Whether the run is given its files one by one rather than a whole folder:
    /// once anything is added beside the profile's source, or any file is left out.
    /// An import of just the profile's source, whole, runs exactly as it always has.
    var listsFiles: Bool {
        !importList.added.isEmpty || !importList.removed.isEmpty
    }

    /// The folders handed to the run as `--source`: each added folder, and the
    /// folder each added file is in. The archive step files a file away within
    /// the one it came from.
    var sourceRoots: [String] {
        var seen = Set<String>()
        return sources
            .map { importList.addedFiles.contains($0) ? ($0 as NSString).deletingLastPathComponent : $0 }
            .filter { seen.insert($0).inserted }
    }

    /// The files the run is given, in camera order, or nil when it is given the
    /// whole of the profile's source. Empty until the import's sources are read.
    var listedFiles: [String]? {
        guard listsFiles else { return nil }
        guard importList.isScanCurrent(for: sources) else { return [] }
        return importList.included.map(\.path)
    }

    /// How many files the run is given, when the import lists them, so the
    /// free-tier check needs no second walk of the sources.
    var importedFileCount: Int? { listedFiles?.count }

    /// The `--files-from` text: one path per line.
    var fileListContents: String? {
        listedFiles.map { $0.map { $0 + "\n" }.joined() }
    }

    /// Where the `--files-from` list is written. The name is taken from what it
    /// lists, so the same files are always the same argument and different files
    /// never are: the dry-run check compares arguments, not the list's contents.
    var fileListPath: String? {
        guard let contents = fileListContents else { return nil }
        return Self.fileListDirectory
            .appendingPathComponent("files-\(Self.stableHash(contents)).txt").path
    }

    static var fileListDirectory: URL {
        FileManager.default.temporaryDirectory.appendingPathComponent("jetlag-import", isDirectory: true)
    }

    /// Write the `--files-from` list the run's arguments name. Nothing to write
    /// when the run is given a whole folder.
    func writeFileList() throws {
        guard let contents = fileListContents, let path = fileListPath else { return }
        try FileManager.default.createDirectory(at: Self.fileListDirectory, withIntermediateDirectories: true)
        try contents.write(toFile: path, atomically: true, encoding: .utf8)
    }

    /// FNV-1a over the text's bytes: the same text gives the same name on every
    /// launch, which `Hasher` does not.
    static func stableHash(_ text: String) -> String {
        var hash: UInt64 = 0xcbf2_9ce4_8422_2325
        for byte in text.utf8 {
            hash ^= UInt64(byte)
            hash = hash &* 0x0000_0100_0000_01b3
        }
        return String(format: "%016llx", hash)
    }

    /// What stops the import from running: a source that is not there, files
    /// not read yet, or none left.
    func validateImport() -> String? {
        guard listsFiles else { return validateDirectory(sourceDir.current) }
        for source in sources {
            if importList.addedFiles.contains(source) {
                if !FileManager.default.fileExists(atPath: source) { return Strings.Workflow.importFileMissing }
            } else if let error = validateDirectory(source) {
                return error
            }
        }
        guard let listed = listedFiles, importList.isScanCurrent(for: sources) else {
            return Strings.Workflow.importReading
        }
        return listed.isEmpty ? Strings.Workflow.importEmpty : nil
    }

    // MARK: - Archiving listed files

    var defaultArchiveFolder: String {
        group.isEmpty ? Strings.Workflow.archiveFolderDefault(date: Self.archivedNameDate(Date())) : group
    }

    /// The folder each listed file is filed into, on the source it came from.
    var archiveFolder: String {
        get { archiveFolderOverride ?? defaultArchiveFolder }
        set { archiveFolderOverride = newValue }
    }

    /// Where the listed files go, one line per source folder they come from.
    var archiveFolderPreview: [String] {
        sourceRoots.map { URL(fileURLWithPath: $0).appendingPathComponent(archiveFolder).path + "/" }
    }

    func validateArchiveFolder() -> String? {
        let name = archiveFolder.trimmingCharacters(in: .whitespaces)
        if name.isEmpty { return Strings.Workflow.archiveFolderRequired }
        if name.contains("/") || name == "." || name == ".." { return Strings.Workflow.archiveFolderNested }
        return nil
    }

    // MARK: - Command lines

    /// The run as a command that can be pasted into Terminal, from the folder the
    /// scripts are in.
    func commandLine(scriptsDirectory: String) -> String {
        let (script, args) = buildPipelineArgs()
        let path = URL(fileURLWithPath: scriptsDirectory).appendingPathComponent(script).path
        return ([path] + args).map(Self.shellQuoted).joined(separator: " ")
    }

    /// An argument as a POSIX shell reads it back unchanged.
    static func shellQuoted(_ arg: String) -> String {
        let plain = CharacterSet(charactersIn:
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_./=:,+@%")
        if !arg.isEmpty, arg.unicodeScalars.allSatisfy(plain.contains) { return arg }
        return "'" + arg.replacingOccurrences(of: "'", with: "'\\''") + "'"
    }

    var timezoneOption: TimezoneOption? {
        TimezoneCatalog.option(timezone.current)
    }

    func validateTimezone() -> String? {
        if timezone.current.isEmpty { return Strings.Workflow.timezoneRequired }
        if timezoneOption == nil { return Strings.Workflow.timezoneUnknown }
        return nil
    }

    var allStepsReady: Bool {
        let active = availableSteps.filter { $0.isAlwaysOn || enabledSteps.contains($0) }
        return active.allSatisfy { isStepReady($0) }
    }

    static let applyFlag = "--apply"

    func buildPipelineArgs() -> (script: String, args: [String]) {
        var args: [String] = []
        args += ["--profile", profileName]
        if listsFiles {
            for root in sourceRoots {
                args += ["--source", root]
            }
            if let list = fileListPath {
                args += ["--files-from", list]
            }
        } else {
            args += ["--source", sourceDir.current]
        }
        args += ["--target", readyDir.current]

        let tagList = (tags.current ?? []).filter { !$0.isEmpty }.joined(separator: ",")
        if !tagList.isEmpty {
            args += ["--tags", tagList]
        }
        if let make = workingProfile.exif?.make, !make.isEmpty {
            args += ["--make", make]
        }
        if let model = workingProfile.exif?.model, !model.isEmpty {
            args += ["--model", model]
        }

        if !group.isEmpty {
            args += ["--group", group]
        }

        let tasks = availableSteps
            .filter { enabledSteps.contains($0) }
            .compactMap(\.taskToken)
        // Always passed: without it the pipeline runs its default optional steps,
        // so a run with every optional step off would get them back.
        args += ["--tasks"] + tasks

        if enabledSteps.contains(.archiveSource) {
            if listsFiles {
                // Each listed file is filed into this folder on its own source.
                args += ["--archived-name", archiveFolder]
            } else {
                args += ["--archive-destination", archiveDestination]
                args += ["--archived-name", archivedName]
            }
        }

        if copyCompanionFiles {
            args.append("--copy-companion-files")
        }
        if let option = timezoneOption {
            args += ["--timezone", option.id]
        }
        if inferFromFilenames {
            args.append("--infer-from-filename")
        }
        if let offset = timeOffsetSeconds, offset != 0 {
            args += ["--time-offset", String(offset)]
        }
        if updateFilenameDates {
            args.append("--update-filename-dates")
        }
        args += grantedAssent.sorted()
        if applyMode {
            args.append(Self.applyFlag)
        }

        if enabledSteps.contains(.gyroflow), let settings = workingProfile.gyroflowSettings {
            var stabilization: [String: Any] = [:]
            if let maxZoom = settings.maxZoom {
                stabilization["max_zoom"] = maxZoom
            }
            if let window = settings.adaptiveZoomWindow {
                stabilization["adaptive_zoom_window"] = window
            }
            if let method = settings.adaptiveZoomMethod {
                stabilization["adaptive_zoom_method"] = method
            }

            if !stabilization.isEmpty {
                let preset: [String: Any] = ["stabilization": stabilization]
                // Sorted, so the same settings are always the same argument: a
                // dictionary's key order is not stable, and the dry-run check
                // compares arguments as text.
                if let data = try? JSONSerialization.data(withJSONObject: preset, options: .sortedKeys),
                   let json = String(data: data, encoding: .utf8) {
                    args += ["--gyroflow-preset", json]
                }
            }
        }

        return (script: "media-pipeline.sh", args: args)
    }

    // MARK: - What the form previews

    /// One line under the Set Timestamps step saying what the run will do to
    /// each file's time, or nil when it changes nothing yet.
    var fixTimestampPreview: String? {
        var parts: [String] = []
        if inferFromFilenames {
            if let option = timezoneOption {
                parts.append(option.offsets.count > 1
                    ? Strings.Workflow.fixTimestampSourceFilenamesZoneMultiHint(city: option.city)
                    : Strings.Workflow.fixTimestampSourceFilenamesZoneHint(city: option.city, offsetLabel: option.offsetLabel))
            } else {
                parts.append(Strings.Workflow.fixTimestampSourceFilenamesHint)
            }
        }
        if let offset = timeOffsetSeconds, offset != 0 {
            let sign = offset > 0 ? "+" : ""
            parts.append(Strings.Workflow.fixTimestampShiftHint(sign: sign, offset: offset))
        }
        if let option = timezoneOption, !inferFromFilenames {
            parts.append(option.offsets.count > 1
                ? Strings.Workflow.fixTimestampZoneMultiHint(city: option.city)
                : Strings.Workflow.fixTimestampZoneHint(city: option.city, offsetLabel: option.offsetLabel))
        }
        if updateFilenameDates {
            parts.append(Strings.Workflow.fixTimestampRenameHint)
        }
        return parts.isEmpty ? nil : parts.joined(separator: " · ")
    }

    /// Where organized files land, laid out as the pipeline lays them out
    /// (`expand_path_template` in scripts/lib/organize_by_date.py): the profile's
    /// `folder_template` when it has one, otherwise year / [group /] date. The
    /// group is an optional folder, so without one that folder is left out.
    /// Date parts show as their placeholders (YYYY, MM, …).
    var destinationPreview: String {
        var template = "{{YYYY}}/{{GROUP}}/{{YYYY}}-{{MM}}-{{DD}}"
        if let folderTemplate = workingProfile.folderTemplate, !folderTemplate.isEmpty {
            template = folderTemplate
        }
        var relative = template.replacingOccurrences(of: "{{GROUP}}", with: group)
        for token in ["YYYY-MM-DD", "YYYY", "MMM", "MM", "DD"] {
            relative = relative.replacingOccurrences(of: "{{\(token)}}", with: token)
        }
        // Without a group its folder is empty: drop it, and any other empty folder.
        relative = relative.split(separator: "/").joined(separator: "/")
        return readyDir.current + "/" + relative
    }
}
