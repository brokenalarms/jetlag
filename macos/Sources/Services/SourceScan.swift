import Foundation

/// Asks scan-source what a source holds, so the media count and the filename-date
/// check are answered by the scripts that define media files and filename dates.
enum SourceScan {
    private struct Count: Decodable {
        let mediaFiles: Int
        enum CodingKeys: String, CodingKey { case mediaFiles = "media_files" }
    }

    private struct TimestampedNames: Decodable {
        let hasTimestampedNames: Bool
        enum CodingKeys: String, CodingKey { case hasTimestampedNames = "has_timestamped_names" }
    }

    static func mediaFileCount(source: String, extensions: [String],
                               launcher: any ScriptLaunching) async -> Int? {
        await scan(Count.self, flag: "--count", source: source, extensions: extensions,
                   launcher: launcher)?.mediaFiles
    }

    static func hasTimestampedNames(source: String, extensions: [String],
                                    launcher: any ScriptLaunching) async -> Bool {
        await scan(TimestampedNames.self, flag: "--timestamped-names", source: source, extensions: extensions,
                   launcher: launcher)?.hasTimestampedNames ?? false
    }

    /// Every media file in the sources, folders and single files alike, in camera
    /// order and each once. A source that cannot be read lists nothing; nil when
    /// there is nothing to ask.
    static func listFiles(sources: [String], extensions: [String],
                          launcher: any ScriptLaunching) async -> [ImportFile]? {
        guard !sources.isEmpty, !extensions.isEmpty else { return nil }
        let (process, stream) = launcher.run(
            script: "scan-source.sh",
            args: sources + ["--list", "--extensions"] + extensions
        )
        return await withTaskCancellationHandler {
            var files: [ImportFile] = []
            for await line in stream where line.stream == .stdout && line.isMachineReadable {
                if let data = line.text.data(using: .utf8),
                   let file = try? JSONDecoder().decode(ImportFile.self, from: data) {
                    files.append(file)
                }
            }
            process.waitUntilExit()
            return files
        } onCancel: {
            process.terminateGroup()
        }
    }

    private static func scan<Result: Decodable>(
        _ type: Result.Type, flag: String, source: String, extensions: [String],
        launcher: any ScriptLaunching
    ) async -> Result? {
        guard !source.isEmpty, !extensions.isEmpty else { return nil }
        let (process, stream) = launcher.run(
            script: "scan-source.sh",
            args: [source, flag, "--extensions"] + extensions
        )
        return await withTaskCancellationHandler {
            var result: Result?
            for await line in stream where line.stream == .stdout && line.isMachineReadable {
                if let data = line.text.data(using: .utf8),
                   let decoded = try? JSONDecoder().decode(Result.self, from: data) {
                    result = decoded
                }
            }
            process.waitUntilExit()
            return result
        } onCancel: {
            process.terminateGroup()
        }
    }
}
