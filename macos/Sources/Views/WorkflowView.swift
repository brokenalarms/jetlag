import AppKit
import SwiftUI

struct WorkflowView: View {
    @Bindable var state: AppState

    /// The form's one design width. Its controls are text fields, which have no
    /// intrinsic width, so the form cannot be sized from its content; everything around
    /// it — the panel's share, the window's minimum — is derived from this by the layout
    /// system rather than declared again.
    static let formWidth = Theme.Size.form

    @State private var showCommands = false

    private var companionExtensions: String {
        state.workflowSession.workingProfile.companionExtensions?.joined(separator: ", ") ?? ""
    }

    var body: some View {
        @Bindable var session = state.workflowSession
        ScrollViewReader { scroller in
            VStack(spacing: 0) {
                VStack(spacing: 0) {
                    profileSelector(scroller)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.vertical, Theme.Space.xxxl)
                    if !session.profileName.isEmpty {
                        // The system divider, not a drawn rule and shadow: on macOS 26 the scroll
                        // view below adds its own edge effect, which a drawn shadow would double.
                        Divider()
                    }
                }
                .padding(.horizontal, Theme.Space.xxxl)
                // The steps take whatever height the window has, scrolling when they need
                // more: the window keeps the size it opened at, or the user gave it, however
                // many steps a profile has or how many are expanded.
                ScrollView {
                    VStack(spacing: Theme.Space.xxxl) {
                        if !session.profileName.isEmpty {
                            stepsPipeline
                                .disabled(state.isRunning)
                        }
                    }
                    .padding(Theme.Space.xxxl)
                }
                .scrollBounceBehavior(.basedOnSize)
                if !session.profileName.isEmpty {
                    commandsDisclosure
                    executionBar
                }
            }
        }
        .frame(width: Self.formWidth)
        .navigationTitle(Strings.Nav.workflow)
        .toolbar {
            ToolbarItem(placement: .primaryAction) {
                Button {
                    state.showInspector.toggle()
                } label: {
                    Image(systemName: "sidebar.trailing")
                }
                .help(state.showInspector ? Strings.Workflow.hideInspectorHelp : Strings.Workflow.showInspectorHelp)
            }
        }
        .sheet(item: $state.upgradePrompt) { prompt in
            UpgradeView(
                fileCount: prompt.fileCount,
                store: state.licenseStore,
                onDismiss: { state.upgradePrompt = nil },
                onUnlocked: {
                    state.upgradePrompt = nil
                    state.runWorkflow()
                }
            )
        }
        .alert(
            Strings.BatchChecks.title(state.workflowSession.pendingChecks),
            isPresented: Binding(
                get: { !state.workflowSession.pendingChecks.isEmpty },
                set: { if !$0 { state.workflowSession.pendingChecks = [] } }
            )
        ) {
            if state.workflowSession.canGrantPendingChecks {
                Button(Strings.BatchChecks.confirmButton(state.workflowSession.pendingChecks),
                       role: .destructive) {
                    state.workflowSession.grantPendingAssent()
                    state.runWorkflow()
                }
            }
            Button(Strings.Common.cancel, role: .cancel) {
                state.workflowSession.pendingChecks = []
            }
        } message: {
            Text(Strings.BatchChecks.message(state.workflowSession.pendingChecks))
        }
        .alert(
            state.workflowSession.dryRunStaleReason == .settingsChanged
                ? Strings.Workflow.dryRunStaleTitle
                : Strings.Workflow.noDryRunTitle,
            isPresented: $state.workflowSession.showDryRunStale
        ) {
            Button(Strings.Workflow.dryRunFirstButton) {
                state.workflowSession.startDryRunInstead()
                state.runWorkflow()
            }
            .keyboardShortcut(.defaultAction)
            Button(Strings.Workflow.applyAnywayButton, role: .destructive) {
                state.workflowSession.grantDryRunStaleAssent()
                state.runWorkflow()
            }
            Button(Strings.Common.cancel, role: .cancel) {
                state.workflowSession.showDryRunStale = false
            }
        } message: {
            Text(state.workflowSession.dryRunStaleReason == .settingsChanged
                 ? Strings.Workflow.dryRunStaleMessage
                 : Strings.Workflow.noDryRunMessage)
        }
        .alert(
            state.runSummary?.mode == .applied
                ? Strings.Workflow.runCompleteAppliedTitle
                : Strings.Workflow.runCompleteDryRunTitle,
            isPresented: $state.showRunSummary
        ) {
            Button(Strings.Common.done) { state.showRunSummary = false }
                .keyboardShortcut(.defaultAction)
            if state.runSummary?.hasFailures == true {
                Button(Strings.Workflow.showOutputButton) {
                    state.showOutputForRunSummary()
                }
            }
        } message: {
            Text(state.runSummary?.message(checks: state.workflowSession.reportedChecks) ?? "")
        }
        .alert(
            Strings.Errors.commandLineToolsTitle,
            isPresented: Binding(
                get: { state.pythonRuntimeAlert != nil },
                set: { if !$0 { state.pythonRuntimeAlert = nil } }
            )
        ) {
            Button(Strings.Common.done) { state.pythonRuntimeAlert = nil }
        } message: {
            Text(state.pythonRuntimeAlert ?? "")
        }
    }

    // MARK: - Profile selection

    /// The profile, and under it the steps that profile's run takes. Pressing a step
    /// scrolls its card into view.
    private func profileSelector(_ scroller: ScrollViewProxy) -> some View {
        VStack(alignment: .leading, spacing: Theme.Space.xl) {
            if let error = state.profileLoadError {
                VStack(alignment: .leading, spacing: Theme.Space.md) {
                    Label(error.message, systemImage: "exclamationmark.triangle.fill")
                        .foregroundStyle(Theme.Status.failure)
                    if let detail = error.detail {
                        Text(detail)
                            .font(Theme.Typography.caption)
                            .foregroundStyle(Theme.Text.secondary)
                            .textSelection(.enabled)
                    }
                    HStack(spacing: Theme.Space.lg) {
                        Text(error.filePath)
                            .font(Theme.Typography.caption)
                            .foregroundStyle(Theme.Text.tertiary)
                            .textSelection(.enabled)
                        Button(Strings.Common.revealInFinder) {
                            NSWorkspace.shared.selectFile(error.filePath, inFileViewerRootedAtPath: "")
                        }
                        .controlSize(.small)
                    }
                }
            }

            OptionGroup {
                OptionRow(label: Strings.Workflow.profileLabel) {
                    ProfilePicker(
                        selection: Binding(
                            get: { state.workflowSession.profileName },
                            set: { state.selectProfile($0) }),
                        state: state)
                    .disabled(state.isRunning)
                }
                if !state.workflowSession.profileName.isEmpty {
                    OptionRow(label: Strings.Workflow.stepsLabel) {
                        StepList(items: stepListItems) { id in
                            withAnimation { scroller.scrollTo(id, anchor: .top) }
                        }
                    }
                }
            }
        }
    }

    /// Every step this profile offers, in run order, marked on or off.
    private var stepListItems: [StepListItem] {
        let session = state.workflowSession
        return session.availableSteps.map { step in
            StepListItem(id: step.id, icon: step.systemImage, label: step.label, tint: step.iconColor,
                         isOn: step.isAlwaysOn || session.enabledSteps.contains(step))
        }
    }

    // MARK: - Pipeline steps

    private var stepsPipeline: some View {
        let session = state.workflowSession
        return VStack(spacing: Theme.Space.lg) {
            ForEach(session.availableSteps) { step in
                Card(
                    title: step.label,
                    icon: step.systemImage,
                    tint: step.iconColor,
                    help: step.help,
                    isRequired: step.isAlwaysOn,
                    isActive: step.isAlwaysOn || session.enabledSteps.contains(step),
                    onToggle: { session.toggle(step) }
                ) {
                    stepOptionsContent(step)
                }
                .id(step.id)
            }
        }
    }

    @ViewBuilder
    private func stepOptionsContent(_ step: PipelineStep) -> some View {
        switch step {
        case .ingest:
            ingestOptions
        case .tag:
            tagOptions
        case .organize:
            organizeOptions
        case .fixTimestamps:
            fixTimestampsOptions
        case .gyroflow:
            gyroflowOptions
        case .archiveSource:
            archiveSourceOptions
        }
    }

    // MARK: - Inline step options

    private var ingestOptions: some View {
        @Bindable var session = state.workflowSession
        return VStack(alignment: .leading, spacing: Theme.Space.xl) {
            ImportFilesView(state: state)
            ToggleRow(
                title: Strings.Workflow.copyCompanionToggle,
                caption: companionExtensions.isEmpty ? Strings.Workflow.noCompanionFiles : companionExtensions,
                isOn: $session.copyCompanionFiles,
                isEnabled: !companionExtensions.isEmpty,
                help: Strings.Workflow.copyCompanionHelp)
        }
    }

    private var tagOptions: some View {
        @Bindable var session = state.workflowSession
        return VStack(alignment: .leading, spacing: Theme.Space.xl) {
            OptionGroup {
                OptionRow(label: Strings.Workflow.tagsLabel) {
                    CommaSeparatedField(items: $session.tags.value, placeholder: Strings.Workflow.tagPlaceholder)
                }
                OptionRow(label: Strings.Workflow.cameraLabel) {
                    CameraValue(make: session.workingProfile.exif?.make, model: session.workingProfile.exif?.model)
                }
            }
        }
    }

    private var organizeOptions: some View {
        @Bindable var session = state.workflowSession
        return VStack(alignment: .leading, spacing: Theme.Space.xl) {
            PathField(
                placeholder: Strings.Workflow.readyDirPlaceholder,
                path: $session.readyDir.value,
                error: validateDirectory(session.readyDir.current))
            Text(session.readyDir.current.isEmpty ? Strings.Workflow.readyDirRequired : session.destinationPreview)
                .font(Theme.Typography.caption)
                .foregroundStyle(Theme.Text.secondary)
            OptionGroup {
                OptionRow(label: Strings.Workflow.groupLabel, help: Strings.Workflow.groupHelp) {
                    TextField(Strings.Workflow.groupPlaceholder, text: $session.group)
                        .textFieldStyle(.roundedBorder)
                }
            }
        }
    }

    private var fixTimestampsOptions: some View {
        @Bindable var session = state.workflowSession
        let parseable = session.sourceHasTimestampedNames
        return VStack(alignment: .leading, spacing: Theme.Space.xl) {
            HStack(spacing: Theme.Space.md) {
                TimezonePickerView(selectedTimezone: $session.timezone.value)
                Spacer()
            }
            .fieldError(session.validateTimezone())
            OptionGroup {
                if parseable {
                    OptionRow(label: Strings.Workflow.timestampSourceLabel) {
                        Picker("", selection: $session.inferFromFilenames) {
                            Text(Strings.Workflow.timestampSourceMetadata).tag(false)
                            Text(Strings.Workflow.timestampSourceFilenames).tag(true)
                        }
                        .labelsHidden()
                        .pickerStyle(.segmented)
                        .fixedSize()
                    }
                }

                OptionRow(label: Strings.Workflow.timeOffsetLabel, help: Strings.Workflow.timeOffsetHelp) {
                    TextField(Strings.Workflow.timeOffsetPlaceholder, value: $session.timeOffsetSeconds, format: .number)
                        .textFieldStyle(.roundedBorder)
                        .frame(width: Theme.Size.numberField)
                }
            }

            ToggleRow(
                title: Strings.Workflow.updateFilenameDatesToggle,
                isOn: $session.updateFilenameDates,
                isEnabled: parseable,
                help: Strings.Workflow.updateFilenameDatesHelp)

            if let preview = session.fixTimestampPreview {
                Text(preview)
                    .font(Theme.Typography.caption)
                    .foregroundStyle(Theme.Text.tertiary)
            }
        }
        .task(id: SourceRead(session: ObjectIdentifier(session), source: session.chosenSource)) {
            let source = session.chosenSource
            let found = await SourceScan.hasTimestampedNames(
                source: source,
                extensions: session.workingProfile.fileExtensions ?? [],
                launcher: state.launcher)
            guard !Task.isCancelled else { return }
            session.noteTimestampedNames(found, in: source)
        }
    }

    /// A new session (a profile picked) or a newly chosen source is read afresh.
    private struct SourceRead: Hashable {
        let session: ObjectIdentifier
        let source: String
    }

    @ViewBuilder
    private var archiveSourceOptions: some View {
        if state.workflowSession.listsFiles {
            archiveListedFilesOptions
        } else {
            archiveFolderOptions
        }
    }

    /// Files given to the run one by one are filed into a folder on the card each
    /// came from; the card lists where they go before anything runs.
    private var archiveListedFilesOptions: some View {
        @Bindable var session = state.workflowSession
        return VStack(alignment: .leading, spacing: Theme.Space.xl) {
            OptionGroup {
                OptionRow(label: Strings.Workflow.archiveFolderLabel, help: Strings.Workflow.archiveFolderHelp) {
                    TextField("", text: $session.archiveFolder)
                        .textFieldStyle(.roundedBorder)
                }
            }
            .fieldError(session.validateArchiveFolder())
            ForEach(session.archiveFolderPreview, id: \.self) { destination in
                Text(destination)
                    .font(Theme.Typography.captionMono)
                    .foregroundStyle(Theme.Text.secondary)
                    .lineLimit(1)
                    .truncationMode(.head)
            }
        }
    }

    private var archiveFolderOptions: some View {
        @Bindable var session = state.workflowSession
        return VStack(alignment: .leading, spacing: Theme.Space.xl) {
            PathField(
                placeholder: Strings.Workflow.archiveDestinationPlaceholder,
                path: $session.archiveDestination,
                error: session.validateArchiveSource(),
                help: Strings.Workflow.archiveSourceHelp)
            HStack(spacing: Theme.Space.md) {
                Toggle(Strings.Workflow.renameSourceDirToggle, isOn: $session.renameSourceDir)
                TextField("", text: $session.archivedName)
                    .textFieldStyle(.roundedBorder)
                    .disabled(!session.renameSourceDir)
                    .foregroundStyle(session.renameSourceDir ? Theme.Text.primary : Theme.Text.secondary)
            }
        }
    }

    private var gyroflowOptions: some View {
        @Bindable var session = state.workflowSession
        return OptionGroup {
            GyroflowSettingsRows(settings: $session.workingProfile.gyroflowSettings)
        }
    }

    // MARK: - Execution

    /// Show commands: the exact command Run starts, ready to paste into Terminal.
    /// Revealing it writes the file list it names, so the pasted command runs.
    private var commandsDisclosure: some View {
        @Bindable var session = state.workflowSession
        let command = session.commandLine(scriptsDirectory: state.scriptsDirectory)
        return DisclosureGroup(isExpanded: $showCommands) {
            HStack(alignment: .top, spacing: Theme.Space.md) {
                Text(command)
                    .font(Theme.Typography.captionMono)
                    .textSelection(.enabled)
                    .frame(maxWidth: .infinity, alignment: .leading)
                Button(Strings.Workflow.copyCommands) {
                    try? session.writeFileList()
                    NSPasteboard.general.clearContents()
                    NSPasteboard.general.setString(command, forType: .string)
                }
                .controlSize(.small)
            }
            .onAppear { try? session.writeFileList() }
        } label: {
            HStack(spacing: Theme.Space.md) {
                Text(Strings.Workflow.showCommands)
                    .font(Theme.Typography.caption)
                HelpButton(Strings.Workflow.showCommandsHelp)
            }
        }
        .padding(.horizontal, Theme.Space.xxxl)
        .padding(.vertical, Theme.Space.md)
    }

    private var executionBar: some View {
        @Bindable var session = state.workflowSession
        return ActionBar(
            modes: [
                ActionMode(title: Strings.Workflow.dryRunOption, value: false),
                ActionMode(title: Strings.Workflow.applyOption, value: true),
            ],
            mode: $session.applyMode,
            primaryTitle: state.isRunning ? Strings.Workflow.runningButton : Strings.Workflow.runButton,
            cancelTitle: Strings.Common.cancel,
            isRunning: state.isRunning,
            canRun: session.allStepsReady,
            onRun: {
                state.workflowSession.clearRunAssent()
                state.runWorkflow()
            },
            onCancel: { state.cancelRunning() })
    }
}
