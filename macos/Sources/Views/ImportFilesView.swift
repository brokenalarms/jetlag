import AppKit
import QuickLook
import QuickLookThumbnailing
import SwiftUI
import UniformTypeIdentifiers

/// The Import card: the folders and files in the import, the files scan-source
/// found in them, and the controls that leave files out. Everything here is a way
/// of choosing `--source` and `--files-from`; the files themselves are only shown.
struct ImportFilesView: View {
    @Bindable var state: AppState

    enum Layout: Hashable { case thumbnails, details }
    @State private var layout: Layout = .details
    @State private var lastRemoved: Set<String> = []
    @State private var previewURL: URL?
    @State private var isDropTargeted = false

    private var session: WorkflowSession { state.workflowSession }
    private var list: ImportList { state.workflowSession.importList }

    var body: some View {
        VStack(alignment: .leading, spacing: Theme.Space.xl) {
            sourcesSection
            if !list.files.isEmpty {
                fileToolbar
                fileList
                if !list.ticked.isEmpty || !lastRemoved.isEmpty {
                    selectionBar
                }
            } else if session.sources.isEmpty {
                Text(Strings.Workflow.importEmptyState)
                    .font(Theme.Typography.caption)
                    .foregroundStyle(Theme.Text.secondary)
            }
        }
        .padding(isDropTargeted ? Theme.Space.sm : 0)
        .overlay {
            if isDropTargeted {
                RoundedRectangle(cornerRadius: Theme.Radius.card)
                    .strokeBorder(Theme.Accent.highlight, lineWidth: Theme.Stroke.hairline)
            }
        }
        .onDrop(of: [.fileURL], isTargeted: $isDropTargeted) { providers in
            accept(providers)
            return true
        }
        .task(id: ScanKey(session: ObjectIdentifier(session), sources: session.sources)) {
            await state.scanImport()
        }
        .quickLookPreview($previewURL, in: list.included.map { URL(fileURLWithPath: $0.path) })
    }

    /// A new session or a change to the import's sources is read afresh.
    private struct ScanKey: Hashable {
        let session: ObjectIdentifier
        let sources: [String]
    }

    // MARK: - Sources

    private var sourcesSection: some View {
        @Bindable var session = state.workflowSession
        return VStack(alignment: .leading, spacing: Theme.Space.md) {
            PathField(
                placeholder: Strings.Workflow.sourceDirPlaceholder,
                path: $session.sourceDir.value,
                error: session.listsFiles ? nil : validateDirectory(session.sourceDir.current),
                onCommit: { session.chooseSource() })
            ForEach(list.added, id: \.self) { path in
                HStack(spacing: Theme.Space.md) {
                    Image(systemName: list.addedFiles.contains(path) ? "doc" : "folder")
                        .foregroundStyle(Theme.Text.secondary)
                    Text(path)
                        .font(Theme.Typography.file)
                        .lineLimit(1)
                        .truncationMode(.head)
                        .help(path)
                    Spacer()
                    Button {
                        list.removeSource(path)
                    } label: {
                        Image(systemName: "xmark.circle.fill")
                    }
                    .buttonStyle(.borderless)
                    .help(Strings.Workflow.importRemoveSource)
                }
            }
            HStack(spacing: Theme.Space.md) {
                Button(Strings.Workflow.importAdd) { add() }
                    .controlSize(.small)
                HelpButton(Strings.Workflow.importAddHelp)
                Spacer()
            }
            if session.listsFiles, let error = session.validateImport() {
                Text(error)
                    .font(Theme.Typography.caption)
                    .foregroundStyle(error == Strings.Workflow.importReading
                                     ? AnyShapeStyle(Theme.Text.secondary)
                                     : AnyShapeStyle(Theme.Status.failure))
            }
        }
    }

    /// The open panel takes folders and files together, and Quick Look works in it.
    private func add() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = true
        panel.allowsMultipleSelection = true
        guard panel.runModal() == .OK else { return }
        for url in panel.urls {
            addURL(url)
        }
    }

    private func accept(_ providers: [NSItemProvider]) {
        for provider in providers {
            _ = provider.loadObject(ofClass: URL.self) { url, _ in
                guard let url else { return }
                DispatchQueue.main.async { addURL(url) }
            }
        }
    }

    private func addURL(_ url: URL) {
        let isFolder = (try? url.resourceValues(forKeys: [.isDirectoryKey]))?.isDirectory ?? false
        list.add(url.path, isFolder: isFolder)
    }

    // MARK: - Files

    private var fileToolbar: some View {
        HStack(spacing: Theme.Space.lg) {
            Text(Strings.Workflow.importFileCount(list.included.count, removed: list.removed.count))
                .font(Theme.Typography.caption)
                .foregroundStyle(Theme.Text.secondary)
            Spacer()
            Button(Strings.Workflow.importSelectAll) { list.selectAll() }
                .controlSize(.small)
            Picker("", selection: $layout) {
                Image(systemName: "square.grid.2x2").help(Strings.Workflow.importThumbnails).tag(Layout.thumbnails)
                Image(systemName: "list.bullet").help(Strings.Workflow.importDetails).tag(Layout.details)
            }
            .labelsHidden()
            .pickerStyle(.segmented)
            .fixedSize()
        }
    }

    private var fileList: some View {
        ScrollView {
            switch layout {
            case .details:
                LazyVStack(alignment: .leading, spacing: 0) {
                    ForEach(list.included) { file in
                        detailRow(file)
                    }
                }
            case .thumbnails:
                LazyVGrid(columns: [GridItem(.adaptive(minimum: Theme.Size.thumbnail), spacing: Theme.Space.lg)],
                          spacing: Theme.Space.lg) {
                    ForEach(list.included) { file in
                        thumbnailCell(file)
                    }
                }
                .padding(Theme.Space.sm)
            }
        }
        .frame(maxHeight: Theme.Size.importListHeight)
        .background(Theme.Surface.background, in: RoundedRectangle(cornerRadius: Theme.Radius.field))
        .overlay(RoundedRectangle(cornerRadius: Theme.Radius.field).strokeBorder(Theme.Surface.separator))
        .focusable()
        .onKeyPress(.space) {
            guard let path = list.included.first(where: { list.isTicked($0.path) })?.path else { return .ignored }
            previewURL = URL(fileURLWithPath: path)
            return .handled
        }
        .help(Strings.Workflow.importQuickLookHelp)
    }

    private func checkbox(_ file: ImportFile) -> some View {
        Button {
            list.tick(file.path, extendingRange: NSEvent.modifierFlags.contains(.shift))
        } label: {
            Image(systemName: list.isTicked(file.path) ? "checkmark.square.fill" : "square")
                .foregroundStyle(list.isTicked(file.path) ? AnyShapeStyle(Theme.Accent.brand)
                                                          : AnyShapeStyle(Theme.Text.secondary))
                .frame(width: Theme.Size.checkbox, height: Theme.Size.checkbox)
        }
        .buttonStyle(.borderless)
    }

    private func detailRow(_ file: ImportFile) -> some View {
        HStack(spacing: Theme.Space.lg) {
            checkbox(file)
            Text(file.name)
                .font(Theme.Typography.fileMono)
            Spacer()
            Text(ByteCountFormatter.string(fromByteCount: file.size, countStyle: .file))
                .font(Theme.Typography.file)
                .foregroundStyle(Theme.Text.secondary)
        }
        .padding(.horizontal, Theme.Space.lg)
        .padding(.vertical, Theme.Space.xs)
        .background(list.isTicked(file.path) ? Theme.Accent.brand.opacity(Theme.Tint.selectedSegment) : Theme.Surface.clear)
        .contentShape(Rectangle())
        .onTapGesture(count: 2) { previewURL = URL(fileURLWithPath: file.path) }
    }

    private func thumbnailCell(_ file: ImportFile) -> some View {
        VStack(spacing: Theme.Space.sm) {
            ZStack(alignment: .topLeading) {
                FileThumbnail(path: file.path)
                    .frame(width: Theme.Size.thumbnail, height: Theme.Size.thumbnailHeight)
                    .clipShape(RoundedRectangle(cornerRadius: Theme.Radius.field))
                checkbox(file)
                    .padding(Theme.Space.xs)
            }
            Text(file.name)
                .font(Theme.Typography.file)
                .lineLimit(1)
                .truncationMode(.middle)
        }
        .padding(Theme.Space.xs)
        .background(list.isTicked(file.path) ? Theme.Accent.brand.opacity(Theme.Tint.selectedSegment) : Theme.Surface.clear,
                    in: RoundedRectangle(cornerRadius: Theme.Radius.field))
        .onTapGesture(count: 2) { previewURL = URL(fileURLWithPath: file.path) }
    }

    // MARK: - Selection bar

    private var selectionBar: some View {
        HStack(spacing: Theme.Space.lg) {
            if !list.ticked.isEmpty {
                Text(Strings.Workflow.importTickedCount(list.ticked.count))
                    .font(Theme.Typography.caption)
                Button(Strings.Workflow.importRemoveTicked) {
                    lastRemoved = list.removeTicked()
                }
                .controlSize(.small)
            }
            if !lastRemoved.isEmpty {
                Button(Strings.Workflow.importUndoRemove) {
                    list.restore(lastRemoved)
                    lastRemoved = []
                }
                .controlSize(.small)
            }
            Spacer()
            if !list.ticked.isEmpty {
                Button(Strings.Workflow.importUnselectAll) { list.unselectAll() }
                    .controlSize(.small)
            }
        }
        .padding(Theme.Space.md)
        .background(Theme.Surface.bar, in: RoundedRectangle(cornerRadius: Theme.Radius.field))
    }
}

/// A file's Quick Look thumbnail: shown only, never read for anything.
private struct FileThumbnail: View {
    let path: String
    @State private var image: NSImage?

    var body: some View {
        ZStack {
            Rectangle().fill(Theme.Text.secondaryColor.opacity(Theme.Tint.stripe))
            if let image {
                Image(nsImage: image)
                    .resizable()
                    .aspectRatio(contentMode: .fill)
            } else {
                Image(systemName: "film")
                    .foregroundStyle(Theme.Text.tertiary)
            }
        }
        .task(id: path) {
            let request = QLThumbnailGenerator.Request(
                fileAt: URL(fileURLWithPath: path),
                size: CGSize(width: Theme.Size.thumbnail, height: Theme.Size.thumbnail),
                scale: NSScreen.main?.backingScaleFactor ?? 2,
                representationTypes: .thumbnail)
            if let representation = try? await QLThumbnailGenerator.shared.generateBestRepresentation(for: request) {
                image = representation.nsImage
            }
        }
    }
}
