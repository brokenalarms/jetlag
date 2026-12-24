import Foundation

enum Strings {

    // MARK: - Common

    enum Common {
        static let cancel = String(localized: "common.cancel", defaultValue: "Cancel")
        static let delete = String(localized: "common.delete", defaultValue: "Delete")
        static let browse = String(localized: "common.browse", defaultValue: "Browse...")
        static let done = String(localized: "common.done", defaultValue: "Done")
        static let revealInFinder = String(localized: "common.revealInFinder", defaultValue: "Reveal in Finder")
        static let noCameraRecorded = String(localized: "profiles.noCameraRecorded",
            defaultValue: "None recorded by these files")
    }

    // MARK: - Navigation

    enum Nav {
        static let workflow = String(localized: "nav.workflow", defaultValue: "Workflow")
        static let profiles = String(localized: "nav.profiles", defaultValue: "Profiles")
        static let verify = String(localized: "nav.verify", defaultValue: "Verify")
        static let mediaProfiles = String(localized: "nav.mediaProfiles", defaultValue: "Media Profiles")
    }

    // MARK: - Pipeline steps

    enum Pipeline {
        static let ingestLabel = String(localized: "pipeline.ingest.label", defaultValue: "Ingest")
        static let tagLabel = String(localized: "pipeline.tag.label", defaultValue: "Tag")
        static let fixTimestampsLabel = String(localized: "pipeline.fixTimestamps.label", defaultValue: "Set Timestamps")
        static let organizeLabel = String(localized: "pipeline.organize.label", defaultValue: "Organize")
        static let gyroflowLabel = String(localized: "pipeline.gyroflow.label", defaultValue: "Gyroflow")
        static let archiveSourceLabel = String(localized: "pipeline.archiveSource.label", defaultValue: "Archive Source")
        /// Set Timestamps' name in a results row's status column, where the full
        /// label does not fit.
        static let fixTimestampsStageLabel = String(localized: "pipeline.fixTimestamps.stageLabel", defaultValue: "Set TS")

        static let ingestHelp = String(localized: "pipeline.ingest.help",
            defaultValue: "Copy files from source to working directory for processing")
        static let tagHelp = String(localized: "pipeline.tag.help",
            defaultValue: "Apply Finder tags and EXIF metadata from profile")
        static let fixTimestampsHelp = String(localized: "pipeline.fixTimestamps.help",
            defaultValue: "Stamp every file with the time it was shot, in the zone it was shot in; a file already right is left as it is")
        static let organizeHelp = String(localized: "pipeline.organize.help",
            defaultValue: "Move processed files into date-based folders in ready directory")
        static let gyroflowHelp = String(localized: "pipeline.gyroflow.help",
            defaultValue: "Generate Gyroflow stabilization project files (requires gyro data)")
        static let archiveSourceHelp = String(localized: "pipeline.archiveSource.help",
            defaultValue: "Archive the source folder once every file has been processed. A cancelled or failed run archives nothing and leaves the source untouched.")
    }

    // MARK: - Workflow

    enum Workflow {
        static let profileLabel = String(localized: "workflow.profile.label", defaultValue: "Profile")
        static let stepsLabel = String(localized: "workflow.steps.label", defaultValue: "Steps")
        static let stepOnValue = String(localized: "workflow.steps.on", defaultValue: "On")
        static let stepOffValue = String(localized: "workflow.steps.off", defaultValue: "Off")
        /// A steps-row entry's name for VoiceOver: it scrolls to the card, unlike the
        /// card header of the same step, which turns it on and off.
        static func stepGoToLabel(_ step: String) -> String {
            String(localized: "workflow.steps.goTo", defaultValue: "Go to \(step)")
        }
        static func stepOffHelp(_ step: String) -> String {
            String(localized: "workflow.steps.offHelp", defaultValue: "\(step) is off for this run")
        }
        static let requiredLabel = String(localized: "workflow.required.label", defaultValue: "Required")
        static let tagsLabel = String(localized: "workflow.tags.label", defaultValue: "Tags")
        static let cameraLabel = String(localized: "workflow.camera.label", defaultValue: "Camera")
        static let groupLabel = String(localized: "workflow.group.label", defaultValue: "Group")

        static let sourceDirPlaceholder = String(localized: "workflow.sourceDir.placeholder", defaultValue: "SD card or directory path")
        static let readyDirPlaceholder = String(localized: "workflow.readyDir.placeholder", defaultValue: "Ready directory path")
        static let archiveDestinationPlaceholder = String(localized: "workflow.archiveDestination.placeholder", defaultValue: "Archive destination path")
        static let tagPlaceholder = String(localized: "workflow.tag.placeholder", defaultValue: "tag1, tag2")
        static let groupPlaceholder = String(localized: "workflow.group.placeholder", defaultValue: "Optional")
        static let selectProfile = String(localized: "workflow.selectProfile", defaultValue: "Select...")
        static let selectTimezone = String(localized: "workflow.selectTimezone", defaultValue: "Select timezone...")
        static let searchTimezones = String(localized: "workflow.searchTimezones", defaultValue: "Search timezones...")

        static let copyCompanionToggle = String(localized: "workflow.copyCompanion.toggle", defaultValue: "Copy companion files")
        static let renameSourceDirToggle = String(localized: "workflow.renameSourceDir.toggle", defaultValue: "Rename source dir")

        /// The name archive-source.sh gives a folder it archives with no name of
        /// its own; the app prefills the field with it so the default is editable.
        static func archivedNameDefault(source: String, date: String) -> String {
            String(localized: "workflow.archivedName.default",
                defaultValue: "\(source) - copied \(date)")
        }
        static let noCompanionFiles = String(localized: "workflow.noCompanionFiles", defaultValue: "No companion files noted for this device")
        static let readyDirRequired = String(localized: "workflow.readyDirRequired", defaultValue: "Set ready directory above")

        static let dryRunOption = String(localized: "workflow.dryRun.option", defaultValue: "Dry Run")
        static let applyOption = String(localized: "workflow.apply.option", defaultValue: "Apply")

        static let runButton = String(localized: "workflow.run.button", defaultValue: "Run")
        static let runningButton = String(localized: "workflow.running.button", defaultValue: "Running...")

        static let hideInspectorHelp = String(localized: "workflow.hideInspector.help", defaultValue: "Hide inspector")
        static let showInspectorHelp = String(localized: "workflow.showInspector.help", defaultValue: "Show inspector")
        static let hideLogOutputHelp = String(localized: "workflow.hideLogOutput.help", defaultValue: "Hide output log")
        static let showLogOutputHelp = String(localized: "workflow.showLogOutput.help", defaultValue: "Show output log")
        static let inspectorEmptyLabel = String(localized: "workflow.inspectorEmpty.label", defaultValue: "Run a workflow to see results")
        static func inspectorNoMediaLabel(extensions: [String]) -> String {
            let list = extensions.joined(separator: ", ")
            return String(localized: "workflow.inspectorNoMedia.label",
                defaultValue: "No \(list) files found")
        }
        static let inspectorStartingLabel = String(localized: "workflow.inspectorStarting.label", defaultValue: "Scanning files…")

        static let timezoneUnknown = String(localized: "workflow.timezoneUnknown", defaultValue: "Unrecognized timezone")
        static let timezoneRequired = String(localized: "workflow.timezoneRequired", defaultValue: "Timezone required")
        static let archiveNoChange = String(localized: "workflow.archiveNoChange",
            defaultValue: "Nothing to archive — rename the source folder or pick another destination")

        // The import's files
        static let importReading = String(localized: "workflow.import.reading", defaultValue: "Reading the files…")
        static let importEmpty = String(localized: "workflow.import.empty",
            defaultValue: "No files left in the import — add folders or files, or put removed ones back")
        static let importFileMissing = String(localized: "workflow.import.fileMissing", defaultValue: "File not found")
        /// The folder on the card a group's originals are filed into when the group
        /// has no name: the date they were copied.
        static func archiveFolderDefault(date: String) -> String {
            String(localized: "workflow.archiveFolder.default", defaultValue: "copied \(date)")
        }
        static let archiveFolderRequired = String(localized: "workflow.archiveFolder.required",
            defaultValue: "Name the folder the files are filed into")
        static let archiveFolderNested = String(localized: "workflow.archiveFolder.nested",
            defaultValue: "A folder name, not a path")
        static let importEmptyState = String(localized: "workflow.import.emptyState",
            defaultValue: "Add folders or files from every card. Move the clips of each place into its own group, and each group gets its own local time and folder.")
        static let importAdd = String(localized: "workflow.import.add", defaultValue: "Add…")
        static let importAddHelp = String(localized: "workflow.import.add.help",
            defaultValue: "Add folders or single files to this import. You can also drop them here from Finder.")
        static let importRemoveSource = String(localized: "workflow.import.removeSource", defaultValue: "Take out of the import")
        static let importThumbnails = String(localized: "workflow.import.thumbnails", defaultValue: "Thumbnails")
        static let importDetails = String(localized: "workflow.import.details", defaultValue: "Details")
        static let importSelectAll = String(localized: "workflow.import.selectAll", defaultValue: "Select all")
        static let importUnselectAll = String(localized: "workflow.import.unselectAll", defaultValue: "Unselect all")
        static let importRemoveTicked = String(localized: "workflow.import.removeTicked", defaultValue: "Remove from import")
        static let importUndoRemove = String(localized: "workflow.import.undoRemove", defaultValue: "Undo")
        static let importQuickLookHelp = String(localized: "workflow.import.quickLook.help",
            defaultValue: "Press Space to preview the ticked file with Quick Look")
        static func importFileCount(_ count: Int, removed: Int) -> String {
            removed == 0
                ? String(localized: "workflow.import.fileCount", defaultValue: "\(count) files")
                : String(localized: "workflow.import.fileCountRemoved",
                         defaultValue: "\(count) files · \(removed) left out")
        }
        static func importTickedCount(_ count: Int) -> String {
            String(localized: "workflow.import.tickedCount", defaultValue: "\(count) selected")
        }
        static let archiveFolderLabel = String(localized: "workflow.archiveFolder.label", defaultValue: "Folder on the card")
        static let archiveFolderHelp = String(localized: "workflow.archiveFolder.help",
            defaultValue: "Each file moves into this folder on the card it came from, keeping its name. A file already there under that name is left where it is and reported.")
        static let showCommands = String(localized: "workflow.showCommands", defaultValue: "Show commands")
        static let copyCommands = String(localized: "workflow.copyCommands", defaultValue: "Copy")
        static let showCommandsHelp = String(localized: "workflow.showCommands.help",
            defaultValue: "The exact command Run starts with these settings. Pasted into Terminal it does the same.")

        // Help text
        static let groupHelp = String(localized: "workflow.group.help",
            defaultValue: "Optional group folder for organizing files (e.g. trip name like 'Japan'). Creates YYYY/Group/YYYY-MM-DD structure.")
        static let copyCompanionHelp = String(localized: "workflow.copyCompanionFiles.help",
            defaultValue: "Companion files are sidecar files generated alongside the main media — e.g. .thm (thumbnail), .lrv (low-res proxy), .srt (subtitles/telemetry). When enabled, companions are copied alongside the main file to the ready directory.")
        static let archiveSourceHelp = String(localized: "workflow.archiveSource.help",
            defaultValue: """
What happens to the source folder after processing:
• Destination — the folder is moved here; leave it where it is to archive in place
• Rename source dir — renames the folder to the name shown; uncheck to keep its own name

Runs once, after the whole batch: if the run is cancelled or a file fails, the source is left exactly as it was — re-run the folder to finish and archive it.
""")
        static let timestampSourceLabel = String(localized: "workflow.timestampSource.label", defaultValue: "Source")
        static let timestampSourceMetadata = String(localized: "workflow.timestampSource.metadata", defaultValue: "Metadata")
        static let timestampSourceFilenames = String(localized: "workflow.timestampSource.filenames", defaultValue: "From filenames")
        static let timeOffsetLabel = String(localized: "workflow.timeOffset.label", defaultValue: "Clock correction")
        static let timeOffsetPlaceholder = String(localized: "workflow.timeOffset.placeholder", defaultValue: "seconds")
        static let timeOffsetHelp = String(localized: "workflow.timeOffset.help",
            defaultValue: "Shift all timestamps by this many seconds to correct camera clock drift. Positive = forward, negative = backward.")
        static let updateFilenameDatesToggle = String(localized: "workflow.updateFilenameDates.toggle", defaultValue: "Update filename dates")
        static let updateFilenameDatesHelp = String(localized: "workflow.updateFilenameDates.help",
            defaultValue: "Rename files to reflect corrected timestamps after fixing. Only affects files with parseable date patterns in their names.")

        // Set Timestamps preview
        static let fixTimestampSourceFilenamesHint = String(localized: "workflow.fixTimestampPreview.sourceFilenames",
            defaultValue: "Use filename dates as timestamp source")
        static let fixTimestampRenameHint = String(localized: "workflow.fixTimestampPreview.rename",
            defaultValue: "Rename files to match corrected dates")

        static func fixTimestampShiftHint(sign: String, offset: Int) -> String {
            String(localized: "workflow.fixTimestampPreview.shift",
                   defaultValue: "Shift timestamps by \(sign)\(offset)s")
        }

        static func fixTimestampSourceFilenamesZoneHint(city: String, offsetLabel: String) -> String {
            String(localized: "workflow.fixTimestampPreview.sourceFilenamesZone",
                   defaultValue: "Use filename dates as \(city) local time (\(offsetLabel))")
        }

        static func fixTimestampSourceFilenamesZoneMultiHint(city: String) -> String {
            String(localized: "workflow.fixTimestampPreview.sourceFilenamesZoneMulti",
                   defaultValue: "Use filename dates as \(city) local time, resolved per file")
        }

        static func fixTimestampZoneHint(city: String, offsetLabel: String) -> String {
            String(localized: "workflow.fixTimestampPreview.zone",
                   defaultValue: "Apply \(city) time (\(offsetLabel))")
        }

        static func fixTimestampZoneMultiHint(city: String) -> String {
            String(localized: "workflow.fixTimestampPreview.zoneMulti",
                   defaultValue: "Apply \(city) time, resolved per file")
        }

        // Run completion popup
        static let runCompleteAppliedTitle = String(localized: "workflow.runComplete.applied.title",
            defaultValue: "Run Complete")
        static let runCompleteDryRunTitle = String(localized: "workflow.runComplete.dryRun.title",
            defaultValue: "Dry Run Complete")

        static func runSummaryCounts(processed: Int, changed: Int, mode: PipelineSummary.Mode) -> String {
            let processedPlural = processed == 1 ? "" : "s"
            let changedPlural = changed == 1 ? "" : "s"
            let processedLine = String(localized: "workflow.runSummary.counts.processed",
                defaultValue: "\(processed) file\(processedPlural) processed")
            let changedLine: String
            switch mode {
            case .applied:
                changedLine = String(localized: "workflow.runSummary.counts.applied",
                    defaultValue: "\(changed) file\(changedPlural) changed")
            case .dryRun:
                changedLine = String(localized: "workflow.runSummary.counts.dryRun",
                    defaultValue: "\(changed) file\(changedPlural) would change")
            }
            return "\(processedLine)\n\(changedLine)"
        }

        static let runSummaryApplied = String(localized: "workflow.runSummary.applied",
            defaultValue: "The changes were written to the destination.")
        static let runSummaryDryRun = String(localized: "workflow.runSummary.dryRun",
            defaultValue: "Nothing was written — run again in Apply mode to make these changes.")

        static func runSummaryCheck(_ check: BatchCheck) -> String {
            let title = BatchChecks.title(check.kind)
            if check.kind == .sourceReadOnly {
                return String(localized: "workflow.runSummary.check.sourceReadOnly",
                              defaultValue: "\(title): \(check.files.joined(separator: ", ")). Applying stops before any file is copied.")
            }
            let count = BatchChecks.fileCount(check.files.count)
            return check.assentFlag == nil
                ? String(localized: "workflow.runSummary.check",
                         defaultValue: "\(title): \(count).")
                : String(localized: "workflow.runSummary.check.asks",
                         defaultValue: "\(title): \(count). Applying asks first.")
        }

        static func runSummaryFailed(count: Int, files: [String]) -> String {
            let maxListed = 5
            var listed = files.prefix(maxListed).map { "  \($0)" }.joined(separator: "\n")
            if files.count > maxListed {
                let remaining = files.count - maxListed
                listed += "\n  … and \(remaining) more (see output)"
            }
            return String(localized: "workflow.runSummary.failed",
                          defaultValue: "\(count) failed:\n\(listed)")
        }

        static func runSummaryDestinationLost(count: Int) -> String {
            String(localized: "workflow.runSummary.destinationLost",
                   defaultValue: "The destination disconnected: \(count) file\(count == 1 ? "" : "s") not processed and the source not archived. Reconnect it and run again.")
        }

        static let runSummarySourceActionFailed = String(localized: "workflow.runSummary.sourceActionFailed",
            defaultValue: "Archive Source failed: the source was left where it was. Show Output says why.")

        static let showOutputButton = String(localized: "workflow.runSummary.showOutput",
            defaultValue: "Show Output")

        // Unpreviewed apply dialog
        static let dryRunStaleTitle = String(localized: "workflow.dryRunStale.title",
            defaultValue: "Settings Changed Since the Last Dry Run")
        static let noDryRunTitle = String(localized: "workflow.noDryRun.title",
            defaultValue: "No Dry Run Yet")
        static let dryRunStaleMessage = String(localized: "workflow.dryRunStale.message",
            defaultValue: "The table is a preview of different settings. Applying now moves and replaces files against a plan you have not seen.")
        static let noDryRunMessage = String(localized: "workflow.noDryRun.message",
            defaultValue: "A dry run of these settings has not been completed. Applying now moves and replaces files against a plan you have not seen.")
        static let dryRunFirstButton = String(localized: "workflow.dryRunFirst.button",
            defaultValue: "Dry Run First")
        static let applyAnywayButton = String(localized: "workflow.applyAnyway.button",
            defaultValue: "Apply Anyway")
    }

    /// The batch-check alert: the only per-check code in the app, keyed by the
    /// `batch_check.check` token.
    enum BatchChecks {
        static func title(_ kind: BatchCheck.Kind) -> String {
            switch kind {
            case .protectedSources:
                String(localized: "batchCheck.protectedSources.title", defaultValue: "Protected Files")
            case .cameraMismatch:
                String(localized: "batchCheck.cameraMismatch.title", defaultValue: "Different Camera")
            case .mixedTimezones:
                String(localized: "batchCheck.mixedTimezones.title", defaultValue: "Mixed Timezones")
            case .zoneRelabel:
                String(localized: "batchCheck.zoneRelabel.title", defaultValue: "Timezone Conflict")
            case .filenameUnparseable:
                String(localized: "batchCheck.filenameUnparseable.title", defaultValue: "No Time in Filenames")
            case .sourceReadOnly:
                String(localized: "batchCheck.sourceReadOnly.title", defaultValue: "Source Is Read-Only")
            case .destinationOccupied:
                String(localized: "batchCheck.destinationOccupied.title", defaultValue: "Files Already at Destination")
            }
        }

        static func confirmButton(_ kind: BatchCheck.Kind) -> String {
            switch kind {
            case .protectedSources:
                String(localized: "batchCheck.protectedSources.button", defaultValue: "Import Unlocked")
            case .cameraMismatch:
                String(localized: "batchCheck.cameraMismatch.button", defaultValue: "Import Anyway")
            case .mixedTimezones:
                String(localized: "batchCheck.mixedTimezones.button", defaultValue: "Process Together")
            case .zoneRelabel:
                String(localized: "batchCheck.zoneRelabel.button", defaultValue: "Override Timezone")
            case .filenameUnparseable, .sourceReadOnly:
                ""
            case .destinationOccupied:
                String(localized: "batchCheck.destinationOccupied.button", defaultValue: "Overwrite")
            }
        }

        static func lead(_ kind: BatchCheck.Kind, count: Int) -> String {
            let one = count == 1
            return switch kind {
            case .protectedSources:
                one ? String(localized: "batchCheck.protectedSources.message.one",
                             defaultValue: "1 source file is protected (locked), usually by the camera's Protect setting. Its imported copy will be unlocked; the file on the source stays locked.")
                    : String(localized: "batchCheck.protectedSources.message.many",
                             defaultValue: "\(count) source files are protected (locked), usually by the camera's Protect setting. Their imported copies will be unlocked; the files on the source stay locked.")
            case .cameraMismatch:
                one ? String(localized: "batchCheck.cameraMismatch.message.one",
                             defaultValue: "1 file was not shot on this profile's camera. Check this is the right profile. Importing it leaves its camera fields as the camera wrote them.")
                    : String(localized: "batchCheck.cameraMismatch.message.many",
                             defaultValue: "\(count) files were not shot on this profile's camera. Check this is the right profile. Importing them leaves their camera fields as the camera wrote them.")
            case .mixedTimezones:
                String(localized: "batchCheck.mixedTimezones.message",
                       defaultValue: "The files span more than one timezone. Consider processing each group separately.")
            case .zoneRelabel:
                one ? String(localized: "batchCheck.zoneRelabel.message.one",
                             defaultValue: "1 file already carries a timezone that differs from the one chosen. The embedded timezone is usually correct (set by the camera). Override to use your timezone instead.")
                    : String(localized: "batchCheck.zoneRelabel.message.many",
                             defaultValue: "\(count) files already carry a timezone that differs from the one chosen. The embedded timezone is usually correct (set by the camera). Override to use your timezone instead.")
            case .filenameUnparseable:
                one ? String(localized: "batchCheck.filenameUnparseable.message.one",
                             defaultValue: "1 file has no date and time in its name, so filenames cannot be the time source for this batch.")
                    : String(localized: "batchCheck.filenameUnparseable.message.many",
                             defaultValue: "\(count) files have no date and time in their names, so filenames cannot be the time source for this batch.")
            case .sourceReadOnly:
                String(localized: "batchCheck.sourceReadOnly.message",
                       defaultValue: "Archive Source can't rename or move the source: the folders below are read-only. Unlock the card (its lock switch) or turn off Archive Source. Applying stops before any file is copied.")
            case .destinationOccupied:
                one ? String(localized: "batchCheck.destinationOccupied.message.one",
                             defaultValue: "1 file already exists at the destination with different contents. Overwrite it?")
                    : String(localized: "batchCheck.destinationOccupied.message.many",
                             defaultValue: "\(count) files already exist at the destination with different contents. Overwrite them?")
            }
        }

        static func fileCount(_ count: Int) -> String {
            count == 1
                ? String(localized: "batchCheck.fileCount.one", defaultValue: "1 file")
                : String(localized: "batchCheck.fileCount.many", defaultValue: "\(count) files")
        }

        static let noZoneGroup = String(localized: "batchCheck.group.noZone", defaultValue: "No timezone")
        static let severalTitle = String(localized: "batchCheck.several.title", defaultValue: "Before This Run")
        static let severalButton = String(localized: "batchCheck.several.button", defaultValue: "Go Ahead")

        static func groupLine(label: String, count: Int) -> String {
            let name = label == BatchCheck.noZoneGroup ? noZoneGroup : label
            return "\(name): \(fileCount(count))"
        }

        static func chosenLine(_ offsets: [String]) -> String {
            String(localized: "batchCheck.chosen", defaultValue: "Chosen timezone: \(offsets.joined(separator: ", "))")
        }

        static func fileList(_ files: [String]) -> String {
            let maxListed = 5
            var lines = files.prefix(maxListed).map { $0 }
            if files.count > maxListed {
                lines.append(String(localized: "batchCheck.fileList.more",
                                    defaultValue: "… and \(files.count - maxListed) more"))
            }
            return lines.joined(separator: "\n")
        }

        static func message(_ check: BatchCheck) -> String {
            let groupLines = check.groups.keys.sorted()
                .map { groupLine(label: $0, count: check.groups[$0]?.count ?? 0) }
            let chosenLines = check.chosen.isEmpty ? [] : [chosenLine(check.chosen)]
            let detail = check.groups.isEmpty
                ? fileList(check.files)
                : (chosenLines + groupLines).joined(separator: "\n")
            return "\(lead(check.kind, count: check.files.count))\n\n\(detail)"
        }

        static func title(_ checks: [BatchCheck]) -> String {
            checks.count == 1 ? title(checks[0].kind) : severalTitle
        }

        static func confirmButton(_ checks: [BatchCheck]) -> String {
            checks.count == 1 ? confirmButton(checks[0].kind) : severalButton
        }

        static func message(_ checks: [BatchCheck]) -> String {
            guard checks.count > 1 else { return checks.first.map(message) ?? "" }
            return checks.map { "\(title($0.kind))\n\(message($0))" }.joined(separator: "\n\n")
        }
    }

    // MARK: - Profiles    // MARK: - Profiles

    enum Gyroflow {
        static let maxZoomLabel = String(localized: "profiles.maxZoom.label", defaultValue: "Max zoom")
        static let maxZoomHelp = String(localized: "profiles.maxZoom.help",
            defaultValue: "Maximum zoom factor (percentage) Gyroflow can apply to stabilize footage. Higher values allow more aggressive stabilization but crop more of the frame.")
        static let adaptiveZoomWindowLabel = String(localized: "profiles.adaptiveZoomWindow.label", defaultValue: "Zoom window")
        static let adaptiveZoomWindowHelp = String(localized: "profiles.adaptiveZoomWindow.help",
            defaultValue: "Time window in seconds over which adaptive zoom smooths its adjustments. Longer windows produce smoother zoom transitions.")
        static let adaptiveZoomMethodLabel = String(localized: "profiles.adaptiveZoomMethod.label", defaultValue: "Zoom method")
        static let adaptiveZoomMethodHelp = String(localized: "profiles.adaptiveZoomMethod.help",
            defaultValue: "How Gyroflow adapts zoom level: None disables adaptive zoom, Dynamic adjusts zoom per-frame based on motion, Static uses a fixed crop.")
    }

    enum Profiles {
        static let cameraLabel = String(localized: "profiles.camera.label", defaultValue: "Camera")
        static let cameraHelp = String(localized: "profiles.camera.help",
            defaultValue: "Read from the media the profile was made from. A profile is its camera and kind of media, so each camera has one photo profile and one video profile, and every file imported is checked against it.")
        static let duplicateCameraHelp = String(localized: "profiles.duplicateCamera.help",
            defaultValue: "Another profile is for the same camera and kind of media. Delete one of them.")
        static let chooseCameraTitle = String(localized: "profiles.chooseCamera.title",
            defaultValue: "This source holds several cameras' media. Create a profile for:")
        static let noMediaFoundTitle = String(localized: "profiles.noMediaFound.title",
            defaultValue: "No Media Found")
        static let noMediaFoundMessage = String(localized: "profiles.noMediaFound.message",
            defaultValue: "No photos or videos were recognised in the folder chosen. Choose the folder the camera's media is in, or create the profile by hand.")
        static let createManually = String(localized: "profiles.createManually", defaultValue: "Create Manually")
        static let newProfilePanelMessage = String(localized: "profiles.newProfilePanel.message",
            defaultValue: "Choose the profile's source: the folder its camera's media is in. The camera and file types are read from its files.")
        static let selectPrompt = String(localized: "profiles.selectPrompt", defaultValue: "Select a profile to edit")
        static let nameLabel = String(localized: "profiles.name.label", defaultValue: "Name")
        static let namePlaceholder = String(localized: "profiles.name.placeholder", defaultValue: "profile-name")
        static let typeLabel = String(localized: "profiles.type.label", defaultValue: "Type")
        static let videoOption = String(localized: "profiles.video.option", defaultValue: "Video")
        static let photoOption = String(localized: "profiles.photo.option", defaultValue: "Photo")
        static let sourceDirLabel = String(localized: "profiles.sourceDir.label", defaultValue: "Source dir")
        static let readyDirLabel = String(localized: "profiles.readyDir.label", defaultValue: "Ready dir")
        static let fileTypesLabel = String(localized: "profiles.fileTypes.label", defaultValue: "File types")
        static let companionLabel = String(localized: "profiles.companion.label", defaultValue: "Companion")
        static let tagsLabel = String(localized: "profiles.tags.label", defaultValue: "Tags")
        static let tagPlaceholder = String(localized: "profiles.tag.placeholder", defaultValue: "tag1, tag2")
        static let gyroflowToggle = String(localized: "profiles.gyroflow.toggle", defaultValue: "Generate Gyroflow project files")
        static let saveButton = String(localized: "profiles.save.button", defaultValue: "Save")
        static let deleteConfirmationMessage = String(localized: "profiles.deleteConfirmation.message",
            defaultValue: "This will remove the profile from media-profiles.yaml. This cannot be undone.")

        static func deleteConfirmationTitle(_ name: String) -> String {
            String(localized: "profiles.deleteConfirmation.title",
                   defaultValue: "Delete profile \"\(name)\"?")
        }

        static let nameTakenTitle = String(localized: "profiles.nameTaken.title",
            defaultValue: "Profile not saved")

        static func nameTakenMessage(_ name: String) -> String {
            String(localized: "profiles.nameTaken.message",
                   defaultValue: "Another profile is already called \"\(name)\". Choose a different name.")
        }

        // Help text
        static let typeHelp = String(localized: "profiles.type.help",
            defaultValue: "Whether this profile handles photo or video files from the camera")
        static let companionHelp = String(localized: "profiles.companion.help",
            defaultValue: "Sidecar files generated alongside the main video — e.g. .thm (thumbnail), .lrv (low-res proxy), .srt (subtitle/telemetry). Imported together with the main file unless skipped.")
        static let gyroflowHelp = String(localized: "profiles.gyroflow.help",
            defaultValue: "Generate Gyroflow stabilization project files during pipeline processing. Requires the camera to record gyroscope data (e.g. GoPro, Insta360).")
        static let fileExtensionsHelp = String(localized: "profiles.fileExtensions.help",
            defaultValue: "File types this profile processes (e.g. .mp4, .mov, .insv)")
        static let tagsHelp = String(localized: "profiles.tags.help",
            defaultValue: "macOS Finder tags applied to imported files for organization")

        static let zoomMethodNone = String(localized: "profiles.zoomMethod.none", defaultValue: "None")
        static let zoomMethodDynamic = String(localized: "profiles.zoomMethod.dynamic", defaultValue: "Dynamic")
        static let zoomMethodStatic = String(localized: "profiles.zoomMethod.static", defaultValue: "Static")

        static let unsavedChangesTitle = String(localized: "profiles.unsavedChanges.title",
            defaultValue: "You have unsaved changes")
        static let unsavedChangesMessage = String(localized: "profiles.unsavedChanges.message",
            defaultValue: "Your changes will be lost if you don't save them.")
        static let saveAndContinue = String(localized: "profiles.saveAndContinue.button",
            defaultValue: "Save Changes")
        static let discardChanges = String(localized: "profiles.discardChanges.button",
            defaultValue: "Discard Changes")
    }

    // MARK: - Settings

    enum Verify {
        static let sourceSection = String(localized: "verify.source.section", defaultValue: "Card")
        static let sourcePlaceholder = String(localized: "verify.source.placeholder",
            defaultValue: "Folder to check, usually the card")
        static let sourceHelp = String(localized: "verify.source.help",
            defaultValue: "Every file under this folder must be on each backup location ticked below before the card is wiped.")
        static let locationsSection = String(localized: "verify.locations.section", defaultValue: "Backup locations")
        static let noLocations = String(localized: "verify.locations.none",
            defaultValue: "No backup locations yet. Add the drives and NAS folders your library is mirrored to.")
        static let local = String(localized: "verify.location.local", defaultValue: "Local")
        static let network = String(localized: "verify.location.network", defaultValue: "Network")
        static let addLocation = String(localized: "verify.location.add", defaultValue: "Add Location")
        static let removeLocation = String(localized: "verify.location.remove", defaultValue: "Remove")
        static let locationNamePlaceholder = String(localized: "verify.location.name", defaultValue: "Name")
        static let locationPathPlaceholder = String(localized: "verify.location.path",
            defaultValue: "/Volumes/Drive/Videos or host:/path")
        static let editLocations = String(localized: "verify.locations.edit", defaultValue: "Edit Locations…")
        static let saveLocations = String(localized: "verify.locations.save", defaultValue: "Save")
        static let duplicateLocationName = String(localized: "verify.location.duplicate",
            defaultValue: "Each location needs its own name")
        static let optionsSection = String(localized: "verify.options.section", defaultValue: "Options")
        static let includeCompanions = String(localized: "verify.includeCompanions", defaultValue: "Include companion files")
        static let includeCompanionsCaption = String(localized: "verify.includeCompanions.caption",
            defaultValue: "Also require .lrv, .thm and similar files on every location")
        static let verifyHashes = String(localized: "verify.verifyHashes", defaultValue: "Verify hashes")
        static let verifyHashesCaption = String(localized: "verify.verifyHashes.caption",
            defaultValue: "Hash every copy on a Local location and compare it with the card")
        static let includeNetwork = String(localized: "verify.includeNetwork", defaultValue: "Include network locations (slow)")
        static let runButton = String(localized: "verify.run", defaultValue: "Verify")
        static let stopButton = String(localized: "verify.stop", defaultValue: "Stop")
        static let showMatched = String(localized: "verify.showMatched", defaultValue: "Show matched")
        static let fileColumn = String(localized: "verify.column.file", defaultValue: "File")
        static let allClear = String(localized: "verify.allClear",
            defaultValue: "Every checked file is on every enabled location.")
        static let recordedHashesDisagree = String(localized: "verify.recordedHashesDisagree",
            defaultValue: "Copies recorded different hashes; the card settled it")
        static let resultsTitle = String(localized: "verify.results.title", defaultValue: "Card check")
        static let idleLabel = String(localized: "verify.results.idle",
            defaultValue: "Choose a card and backup locations, then Verify")
        static let checkingLabel = String(localized: "verify.results.checking",
            defaultValue: "Checking backup locations…")
        static let detailsColumn = String(localized: "verify.column.details", defaultValue: "Details")
        static func copiesFound(_ count: Int) -> String {
            String(localized: "verify.copiesFound", defaultValue: "\(count) copies")
        }
        static let hashMatch = String(localized: "verify.hash.match", defaultValue: "hash ✓")
        static let hashNotHashable = String(localized: "verify.hash.notHashable", defaultValue: "no hash")

        static let verdictMatched = String(localized: "verify.verdict.matched", defaultValue: "On location")
        static let verdictMissing = String(localized: "verify.verdict.missing", defaultValue: "Missing")
        static let verdictDuplicate = String(localized: "verify.verdict.duplicate", defaultValue: "Duplicates")
        static let verdictDataDiffers = String(localized: "verify.verdict.dataDiffers", defaultValue: "Footage differs")
        static let verdictSizeDiffers = String(localized: "verify.verdict.sizeDiffers", defaultValue: "Size differs")
        static let verdictUnverifiable = String(localized: "verify.verdict.unverifiable", defaultValue: "Can't verify")
        static let verdictUnreachable = String(localized: "verify.verdict.unreachable", defaultValue: "Not reachable")
        static let verdictHashMismatch = String(localized: "verify.verdict.hashMismatch", defaultValue: "Hash mismatch")

        static let doesNotOpen = String(localized: "verify.clip.doesNotOpen",
            defaultValue: "Does not open: no duration, likely a broken recording")
        static let neighboursBackedUp = String(localized: "verify.clip.neighboursBackedUp",
            defaultValue: "the clip numbered next to it is backed up")
        static let neighboursNotBackedUp = String(localized: "verify.clip.neighboursNotBackedUp",
            defaultValue: "the clip numbered next to it is not backed up either")

        /// The size, length and neighbour note for a clip not on every location.
        static func clipDetails(_ file: VerifyFileDetails) -> String {
            var parts = [ByteCountFormatter.string(fromByteCount: Int64(file.size), countStyle: .file)]
            if file.opens == false {
                parts.append(doesNotOpen)
            } else if let seconds = file.durationSeconds {
                let formatter = DateComponentsFormatter()
                formatter.allowedUnits = seconds >= 3600 ? [.hour, .minute, .second] : [.minute, .second]
                formatter.zeroFormattingBehavior = .pad
                parts.append(formatter.string(from: seconds) ?? "")
            }
            if let backedUp = file.neighboursBackedUp {
                parts.append(backedUp ? neighboursBackedUp : neighboursNotBackedUp)
            }
            return file.opens == nil && file.durationSeconds == nil && file.neighboursBackedUp == nil
                ? "" : parts.joined(separator: " · ")
        }

        static func summary(checked: Int, onEvery: Int, attention: Int, notChecked: Int, kinds: [String]) -> String {
            let skipped = notChecked > 0
                ? " · \(notChecked) not checked (\(kinds.joined(separator: ", ")))" : ""
            return String(localized: "verify.summary",
                defaultValue: "\(checked) files on card · \(onEvery) on every enabled location · \(attention) need attention\(skipped)")
        }
    }

    enum Settings {
        static let licenseSection = String(localized: "settings.license.section", defaultValue: "License")
        static let scriptsSection = String(localized: "settings.scripts.section", defaultValue: "Scripts")
        static let proActivated = String(localized: "settings.pro.activated", defaultValue: "Jetlag Pro — Activated")
        static let planLabel = String(localized: "settings.plan.label", defaultValue: "Plan")
        static let scriptsDirLabel = String(localized: "settings.scriptsDir.label", defaultValue: "Scripts directory")
        static let profilesFileLabel = String(localized: "settings.profilesFile.label", defaultValue: "Profiles file")
        static let reloadProfilesButton = String(localized: "settings.reloadProfiles.button", defaultValue: "Reload Profiles")
        static let licenseKeyPlaceholder = String(localized: "settings.licenseKey.placeholder", defaultValue: "License key")
        static let activateButton = String(localized: "settings.activate.button", defaultValue: "Activate")
        static let activatingButton = String(localized: "settings.activating.button", defaultValue: "Activating…")
        static let buyProButton = String(localized: "settings.buyPro.button", defaultValue: "Buy Jetlag Pro")
        static let debugUnlockToggle = String(localized: "settings.debugUnlock.toggle", defaultValue: "Unlock Pro (debug builds only)")

        static let gyroflowSection = String(localized: "settings.gyroflow.section", defaultValue: "Stabilization (Gyroflow)")
        static let gyroflowInstalled = String(localized: "settings.gyroflow.installed", defaultValue: "Gyroflow installed")
        static let gyroflowMissing = String(localized: "settings.gyroflow.missing",
            defaultValue: "Gyroflow is not installed — stabilization options are hidden")
        static let gyroflowInstallButton = String(localized: "settings.gyroflow.install.button", defaultValue: "Install Gyroflow")
        static let gyroflowInstallingButton = String(localized: "settings.gyroflow.installing.button", defaultValue: "Installing…")
        static let gyroflowDownloadNote = String(localized: "settings.gyroflow.downloadNote",
            defaultValue: "Downloads Gyroflow (about 200 MB) and installs it alongside Jetlag.")
        static let gyroflowSourceApplications = String(localized: "settings.gyroflow.source.applications", defaultValue: "/Applications")
        static let gyroflowSourceJetlag = String(localized: "settings.gyroflow.source.jetlag", defaultValue: "installed by Jetlag")
        static let gyroflowSourcePath = String(localized: "settings.gyroflow.source.path", defaultValue: "found on PATH")
        static let gyroflowSourceLabel = String(localized: "settings.gyroflow.source.label", defaultValue: "Location")

        static func licensedTo(_ name: String) -> String {
            String(localized: "settings.licensedTo", defaultValue: "Licensed to \(name)")
        }

        static func freePlan(fileLimit: Int) -> String {
            String(localized: "settings.freePlan",
                   defaultValue: "Free — up to \(fileLimit) files per run")
        }

        static func profilesLoaded(count: Int) -> String {
            String(localized: "settings.profilesLoaded",
                   defaultValue: "\(count) profiles loaded")
        }
    }

    // MARK: - Upgrade

    enum Upgrade {
        static let title = String(localized: "upgrade.title", defaultValue: "Jetlag Pro")
        static let subtitle = String(localized: "upgrade.subtitle", defaultValue: "Unlimited file processing")
        static let valueProp = String(localized: "upgrade.valueProp",
            defaultValue: "Unlock Jetlag Pro for unlimited processing — one-time purchase, no subscription.")
        static let alreadyPurchased = String(localized: "upgrade.alreadyPurchased", defaultValue: "Already purchased?")

        static func jobFileCount(_ count: Int) -> String {
            String(localized: "upgrade.jobFileCount",
                   defaultValue: "This job has \(count) files.")
        }

        static func freeLimit(fileLimit: Int) -> String {
            String(localized: "upgrade.freeLimit",
                   defaultValue: "The free version processes up to \(fileLimit) files per run.")
        }
    }

    // MARK: - Diff table

    enum DiffTable {
        static let title = String(localized: "diffTable.title", defaultValue: "Files")
        static let fileColumn = String(localized: "diffTable.file.column", defaultValue: "File")
        static let originalColumn = String(localized: "diffTable.original.column", defaultValue: "Original")
        static let correctedColumn = String(localized: "diffTable.corrected.column", defaultValue: "Corrected")
        static let timelineColumn = String(localized: "diffTable.timeline.column", defaultValue: "Timeline")
        static let timestampColumn = String(localized: "diffTable.timestamp.column", defaultValue: "Timestamp")
        static let destinationColumn = String(localized: "diffTable.destination.column", defaultValue: "Destination")
        static let statusColumn = String(localized: "diffTable.status.column", defaultValue: "Status")
        static let changedStatus = String(localized: "diffTable.changed.status", defaultValue: "Changed")
        static let noChangeStatus = String(localized: "diffTable.noChange.status", defaultValue: "No change")
        static let failedStatus = String(localized: "diffTable.failed.status", defaultValue: "Failed")
        static let wouldChangeStatus = String(localized: "diffTable.wouldChange.status", defaultValue: "Would change")
        static let wouldFixStatus = String(localized: "diffTable.wouldFix.status", defaultValue: "Would fix")
        static let wouldCopyStatus = String(localized: "diffTable.wouldCopy.status", defaultValue: "Would copy")
        static let wouldMoveStatus = String(localized: "diffTable.wouldMove.status", defaultValue: "Would move")
        static let fixedStatus = String(localized: "diffTable.fixed.status", defaultValue: "Fixed")
        static let wouldAddStatus = String(localized: "diffTable.wouldAdd.status", defaultValue: "Would add metadata")
        static let addedStatus = String(localized: "diffTable.added.status", defaultValue: "Added metadata")
        static let metadataSkippedStatus = String(localized: "diffTable.metadataSkipped.status",
            defaultValue: "File times set")
        static let copiedStatus = String(localized: "diffTable.copied.status", defaultValue: "Copied")
        static let movedStatus = String(localized: "diffTable.moved.status", defaultValue: "Moved")
        static let moveSkippedStatus = String(localized: "diffTable.moveSkipped.status", defaultValue: "Move skipped")
        static let moveFailedStatus = String(localized: "diffTable.moveFailed.status", defaultValue: "Move failed")

        /// A file the destination already held, replaced. "at destination" is what
        /// separates it from a plain copy: something that was there is gone.
        static let overwroteStatus = String(
            localized: "diffTable.overwrote.status", defaultValue: "Replaced at destination")
        static let wouldOverwriteStatus = String(
            localized: "diffTable.wouldOverwrite.status", defaultValue: "Would replace at destination")

        /// A dry run's conflicting file, standalone: what Apply will actually do — prompt,
        /// then replace — not what "skipped" would suggest on its own.
        static let wouldReplaceStatus = String(
            localized: "diffTable.wouldReplace.status", defaultValue: "Would replace at destination (asks first)")

        // The same outcomes phrased to follow a correction, as in "Would fix + copy".
        static let wouldCopyStatusAfterFix = String(localized: "diffTable.wouldCopy.afterFix", defaultValue: "copy")
        static let wouldMoveStatusAfterFix = String(localized: "diffTable.wouldMove.afterFix", defaultValue: "move")
        static let copiedStatusAfterFix = String(localized: "diffTable.copied.afterFix", defaultValue: "copied")
        static let movedStatusAfterFix = String(localized: "diffTable.moved.afterFix", defaultValue: "moved")
        static let moveSkippedStatusAfterFix = String(localized: "diffTable.moveSkipped.afterFix", defaultValue: "move skipped")
        static let moveFailedStatusAfterFix = String(localized: "diffTable.moveFailed.afterFix", defaultValue: "move failed")
        static let overwroteStatusAfterFix = String(
            localized: "diffTable.overwrote.afterFix", defaultValue: "replaced at destination")
        static let wouldOverwriteStatusAfterFix = String(
            localized: "diffTable.wouldOverwrite.afterFix", defaultValue: "replace at destination")
        static let wouldReplaceStatusAfterFix = String(
            localized: "diffTable.wouldReplace.afterFix", defaultValue: "replace at destination (asks first)")

        static func combinedStatus(_ correction: String, _ movement: String) -> String {
            String(localized: "diffTable.combined.status", defaultValue: "\(correction) + \(movement)")
        }

        /// A dry run's identical-file conflict: nothing to apply, so it reads as a fact
        /// rather than a pending action — "·" instead of "+" marks that difference.
        static func wouldFixIdenticalStatus(_ correction: String) -> String {
            String(localized: "diffTable.wouldFixIdentical.status",
                   defaultValue: "\(correction) · destination already has it")
        }

        static let skipIdenticalHelp = String(
            localized: "diffTable.skip.identical.help",
            defaultValue: "An identical copy is already at the destination.")
        static let skipExistsDiffersHelp = String(
            localized: "diffTable.skip.existsDiffers.help",
            defaultValue: "A different file of the same name is already at the destination. Nothing was moved.")
        static let skipUserChoiceHelp = String(
            localized: "diffTable.skip.userChoice.help",
            defaultValue: "You chose to keep the file already at the destination.")

        static let sourceDateTimeOriginal = String(localized: "diffTable.source.dateTimeOriginal", defaultValue: "DateTimeOriginal")
        static let sourceCreationDate = String(localized: "diffTable.source.creationDate", defaultValue: "Keys:CreationDate")
        static let sourceClockUTC = String(localized: "diffTable.source.clockUTC", defaultValue: "QuickTime:CreateDate")
        static let sourceFilename = String(localized: "diffTable.source.filename", defaultValue: "filename")
        static let sourceFileTime = String(localized: "diffTable.source.fileTime", defaultValue: "file time")
        static let utcSuffix = String(localized: "diffTable.utc.suffix", defaultValue: "UTC")

        static func sourceHelp(_ label: String) -> String {
            String(localized: "diffTable.source.help", defaultValue: "Source: \(label)")
        }

        static func wouldWrite(_ fields: String) -> String {
            String(localized: "diffTable.wouldWrite", defaultValue: "Writes \(fields)")
        }

        static let showInFinder = String(localized: "diffTable.showInFinder", defaultValue: "Show in Finder")
        static let quickLook = String(localized: "diffTable.quickLook", defaultValue: "Quick Look")
        static let showExistingAtDestination = String(
            localized: "diffTable.showExistingAtDestination",
            defaultValue: "Show Existing File at Destination")

        static let wouldFixChange = String(localized: "diffTable.wouldFix.change", defaultValue: "Would fix")
        static let fixedChange = String(localized: "diffTable.fixed.change", defaultValue: "Fixed")
        static let wouldAddChange = String(localized: "diffTable.wouldAdd.change", defaultValue: "Would add metadata")
        static let addedChange = String(localized: "diffTable.added.change", defaultValue: "Added metadata")
        static let metadataSkippedChange = String(localized: "diffTable.metadataSkipped.change",
            defaultValue: "File times only")
        static let metadataSkippedHelp = String(localized: "diffTable.metadataSkipped.help",
            defaultValue: "The camera wrote this file in a form its metadata cannot be rewritten in (a corrupted Insta360 trailer), so the metadata is left as the camera wrote it. Its birth time, name and date folder were still corrected.")
        static let noChangeChange = String(localized: "diffTable.noChange.change", defaultValue: "No change")
        static let errorChange = String(localized: "diffTable.error.change", defaultValue: "Error")
        static let birthTimeInFutureChange = String(
            localized: "diffTable.birthTimeInFuture.change",
            defaultValue: "Birth time would be in the future")
        static func cameraMismatchHelp(_ camera: String) -> String {
            String(localized: "diffTable.cameraMismatch.help",
                defaultValue: "Shot on \(camera), not this profile's camera. Its camera fields are left as they are — check this is the right profile.")
        }
        static let requiresForceTimezoneHelp = String(
            localized: "diffTable.requiresForceTimezone.help",
            defaultValue: "This file already carries a timezone from the camera. Applying relabels it, and needs confirmation.")

        static func fileCount(_ count: Int) -> String {
            String(localized: "diffTable.fileCount",
                   defaultValue: "\(count) files")
        }
    }

    // MARK: - Log output

    enum LogOutput {
        static let title = String(localized: "logOutput.title", defaultValue: "Output")
        static let clearButton = String(localized: "logOutput.clear.button", defaultValue: "Clear")
        static let copyAllButton = String(localized: "logOutput.copyAll.button", defaultValue: "Copy All")
        static let cancelled = String(localized: "logOutput.cancelled", defaultValue: "Cancelled")

        static func lineCount(_ count: Int) -> String {
            String(localized: "logOutput.lineCount",
                   defaultValue: "\(count) lines")
        }
    }

    // MARK: - Errors

    enum Errors {
        static let profilesNotFound = String(localized: "error.profilesNotFound", defaultValue: "Profiles file not found")
        static let profilesUnreadable = String(localized: "error.profilesUnreadable", defaultValue: "Could not read profiles file")
        static let profilesInvalidYAML = String(localized: "error.profilesInvalidYAML", defaultValue: "Invalid YAML structure")
        static let profilesParseFailed = String(localized: "error.profilesParseFailed", defaultValue: "Failed to parse YAML")
        static let profilesWriteFailed = String(localized: "error.profilesWriteFailed", defaultValue: "Failed to write profiles")
        static let profilesSeedFailed = String(localized: "error.profilesSeedFailed", defaultValue: "Could not create the profiles file")
        static let directoryNotFound = String(localized: "error.directoryNotFound", defaultValue: "Directory not found")
        static let pathIsFile = String(localized: "error.pathIsFile", defaultValue: "Path is a file, not a directory")
        static let licenseInvalid = String(localized: "error.licenseInvalid",
            defaultValue: "That license key isn't valid. Paste the whole key from your email, starting with JL1.")
        static let licenseNotSetUp = String(localized: "error.licenseNotSetUp",
            defaultValue: "This build of Jetlag can't check license keys yet.")
        static let commandLineToolsTitle = String(localized: "error.commandLineTools.title",
            defaultValue: "Command Line Tools required")
        static let commandLineToolsMissing = String(localized: "error.commandLineTools.message",
            defaultValue: """
            Jetlag runs its pipeline on the Python that ships with macOS, which needs the Xcode \
            Command Line Tools. Install them by running this in Terminal:

            xcode-select --install
            """)

        static func yamlTypeMismatch(path: String, expected: String) -> String {
            String(localized: "error.yaml.typeMismatch",
                   defaultValue: "Type mismatch at \(path): expected \(expected)")
        }

        static func yamlKeyMissing(key: String, path: String) -> String {
            String(localized: "error.yaml.keyMissing",
                   defaultValue: "Missing key '\(key)' at \(path)")
        }

        static func yamlValueMissing(type: String, path: String) -> String {
            String(localized: "error.yaml.valueMissing",
                   defaultValue: "Missing value of type \(type) at \(path)")
        }

        static func yamlInvalidAt(path: String, description: String) -> String {
            String(localized: "error.yaml.invalidAt",
                   defaultValue: "At \(path): \(description)")
        }

        static func scriptStartFailed(_ description: String) -> String {
            String(localized: "error.scriptStartFailed",
                   defaultValue: "Failed to start: \(description)")
        }
    }
}
