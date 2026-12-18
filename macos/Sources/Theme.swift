import AppKit
import SwiftUI

enum Theme {
    /// One brand accent for every workflow step. Steps are told apart by their SF Symbol,
    /// not by hue; colour beyond this accent is kept for status (`Status`).
    /// `AccentColor` has a darker light-mode appearance, generated from design/tokens.json.
    enum Accent {
        static let brand = Color.accentColor
        static let ingest = brand
        static let tag = brand
        static let fixTimestamps = brand
        static let organize = brand
        static let gyroflow = brand
        static let archiveSource = brand
        static let highlight = brand
    }

    /// One colour per camera make, shared with the website through design/tokens.json
    /// (`camera-*`). Keyed by the make cameras write into their files, so the iPhone is
    /// "Apple". A make with no colour gets none, and callers fall back to secondary text.
    enum Camera {
        static let colorsetNames: [String: String] = [
            "gopro": "CameraGoPro",
            "apple": "CameraApple",
            "dji": "CameraDJI",
            "insta360": "CameraInsta360",
            "sony": "CameraSony",
            "fujifilm": "CameraFujifilm",
            "canon": "CameraCanon",
        ]

        static func colorsetName(make: String?) -> String? {
            guard let make else { return nil }
            return colorsetNames[make.trimmingCharacters(in: .whitespaces).lowercased()]
        }

        static func color(make: String?) -> Color? {
            colorsetName(make: make).map { Color($0) }
        }
    }

    enum Text {
        static let primary = HierarchicalShapeStyle.primary
        static let secondary = HierarchicalShapeStyle.secondary
        static let tertiary = HierarchicalShapeStyle.tertiary
        static let primaryColor = Color.primary
        static let secondaryColor = Color.secondary
        static let log = NSColor.labelColor
    }

    enum Status {
        static let success = Color.green
        static let warning = Color.orange
        static let failure = Color.red
    }

    enum Surface {
        static let bar = Material.bar
        static let background = BackgroundStyle.background
        static let clear = Color.clear
        static let separator = SeparatorShapeStyle.separator
        static let log = Color(nsColor: .textBackgroundColor).opacity(Tint.logBackground)
        static let logTextView = NSColor.clear
    }

    enum Tint {
        static let stripe = 0.06
        static let tick = 0.25
        static let headerAlwaysOn = 0.03
        static let header = 0.05
        static let borderAlwaysOn = 0.12
        static let border = 0.2
        static let borderInactive = 0.15
        static let selectedSegment = 0.12
        static let timelineSpan = 0.15
        static let dimmedHighlight = 0.7
        static let logBackground = 0.5
    }

    enum Radius {
        static let card = 8.0
        static let field = 6.0
        static let tick = 0.5
    }

    enum Space {
        static let hairline = 1.0
        static let xxs = 2.0
        static let xs = 3.0
        static let sm = 4.0
        static let md = 6.0
        static let lg = 8.0
        static let xl = 10.0
        static let xxl = 12.0
        static let xxxl = 16.0
        static let section = 20.0
        static let page = 24.0
    }

    enum Size {
        static let form: CGFloat = 600
        static let helpPopover = 240.0
        static let headerIcon = 16.0
        static let numberField = 90.0
        static let profileList = 200.0
        static let listIcon = 14.0
        static let iconButton = 24.0
        static let typePicker = 160.0
        static let zoomMethodPicker = 200.0
        static let settingsWidth = 500.0
        static let upgradeWidth = 420.0
        static let timezoneListMin = 180.0
        static let timezonePopoverWidth = 250.0
        static let timezonePopoverHeight = 380.0
        static let timelineTickWidth = 2.0
        static let timelineTickHeight = 10.0
        /// A file's thumbnail in the import's Thumbnails view, and the most of the
        /// card the file list takes before it scrolls.
        static let thumbnail = 88.0
        static let thumbnailHeight = 58.0
        static let importListHeight = 260.0
        static let checkbox = 16.0
    }

    enum Stroke {
        static let hairline = 1.0
    }

    enum Typography {
        static let body = Font.body
        static let bodyMono = Font.system(.body, design: .monospaced)
        static let subheadline = Font.subheadline
        static let subheadlineMedium = Font.subheadline.weight(.medium)
        static let title = Font.title2.bold()
        static let caption = Font.caption
        static let captionMono = Font.system(.caption, design: .monospaced)
        static let hero = Font.system(size: 28)
        static let step = Font.system(size: 12)
        static let stepMedium = Font.system(size: 12, weight: .medium)
        static let file = Font.system(size: 11)
        static let fileMono = Font.system(size: 11, design: .monospaced)
        /// 10 pt is the smallest text macOS's guidelines allow; nothing here goes below it.
        static let minimumSize: CGFloat = 10
        static let detailIcon = Font.system(size: minimumSize)
        static let detail = Font.system(size: minimumSize)
        static let chip = Font.system(size: minimumSize, weight: .medium)
        static let badge = Font.system(size: 10, weight: .medium)

        static let nsFileMono = NSFont.monospacedSystemFont(ofSize: 11, weight: .regular)
        static let nsFile = NSFont.systemFont(ofSize: 11)
        static let nsDetail = NSFont.systemFont(ofSize: minimumSize)
        static let nsLog = nsFileMono
    }
}
