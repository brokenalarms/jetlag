import XCTest
import SwiftUI
import AppKit
@testable import Jetlag

/// The form components take plain data so that any screen can use them. These tests host
/// each one on its own, with no PipelineStep or session, and read what it actually exposes
/// through the accessibility tree: which controls exist, whether they are enabled, and what
/// pressing them does.
final class ComponentsTests: XCTestCase {

    override func setUp() {
        AccessibilityTree.setBuilt(true)
    }

    override func tearDown() {
        AccessibilityTree.setBuilt(false)
    }

    private func host<V: View>(_ view: V, width: CGFloat = 600) -> NSHostingView<V> {
        let host = NSHostingView(rootView: view)
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: width, height: 300),
                              styleMask: [.titled], backing: .buffered, defer: false)
        window.contentView = host
        host.frame = NSRect(x: 0, y: 0, width: width, height: 300)
        host.layoutSubtreeIfNeeded()
        RunLoop.main.run(until: Date().addingTimeInterval(0.2))
        host.layoutSubtreeIfNeeded()
        return host
    }

    private func nodes(_ role: NSAccessibility.Role, in view: NSView) -> [AnyObject] {
        AccessibilityTree.nodes(in: view).filter { $0.accessibilityRole?() == role }
    }

    private func button(_ title: String, in view: NSView) -> AnyObject? {
        nodes(.button, in: view).first { $0.accessibilityLabel?() == title }
    }

    private func texts(in view: NSView) -> [String] {
        nodes(.staticText, in: view).compactMap { node in
            let value: Any?? = node.accessibilityValue?()
            return (value ?? nil) as? String
        }
    }

    private func card(isRequired: Bool, isActive: Bool, onToggle: @escaping () -> Void = {}) -> some View {
        Card(title: "Step", icon: "folder", tint: .blue, help: "Help",
             isRequired: isRequired, isActive: isActive, onToggle: onToggle) {
            Text("Card body")
        }
    }

    /// An optional card's header is the control that turns it on and off.
    func testOptionalCardHeaderPressCallsOnToggle() {
        var toggles = 0
        let hosted = host(card(isRequired: false, isActive: false) { toggles += 1 })
        XCTAssertEqual(button("Step", in: hosted)?.accessibilityPerformPress?(), true)
        XCTAssertEqual(toggles, 1)
    }

    /// A required step cannot be turned off, so its header is not a button at all: it
    /// says Required instead.
    func testRequiredCardHeaderIsNotAControl() {
        let hosted = host(card(isRequired: true, isActive: true))
        XCTAssertNil(button("Step", in: hosted))
        XCTAssertTrue(texts(in: hosted).contains(Strings.Workflow.requiredLabel))
    }

    /// An inactive card is a header alone: its options are not part of the form.
    func testCardShowsItsBodyOnlyWhileActive() {
        XCTAssertTrue(texts(in: host(card(isRequired: false, isActive: true))).contains("Card body"))
        XCTAssertFalse(texts(in: host(card(isRequired: false, isActive: false))).contains("Card body"))
    }

    private func steps(_ ids: [String], off: Set<String> = []) -> [StepListItem] {
        ids.map { StepListItem(id: $0, icon: "folder", label: $0, tint: .blue, isOn: !off.contains($0)) }
    }

    /// Wide enough, every step shows its label with a chevron between each pair; too
    /// narrow, the labels give way and the steps and chevrons remain.
    func testStepListCollapsesLabelsWhenNarrow() {
        let items = steps(["One", "Two", "Three"])
        func chevrons(in view: NSView) -> Int {
            nodes(.image, in: view).filter { $0.accessibilityLabel?() == "Forward" }.count
        }

        let wide = host(StepList(items: items))
        let labels = nodes(.button, in: wide).compactMap { node -> String? in node.accessibilityLabel?() }
        XCTAssertEqual(labels, ["One", "Two", "Three"].map(Strings.Workflow.stepGoToLabel))
        XCTAssertEqual(chevrons(in: wide), 2)

        let narrow = host(StepList(items: items), width: 120)
        XCTAssertEqual(nodes(.button, in: narrow).count, 3)
        XCTAssertEqual(chevrons(in: narrow), 2)
    }

    /// A step that is off stays in the list, marked off, so the list reads as the whole
    /// run; pressing any step, on or off, selects it.
    func testStepListKeepsOffStepsAndSelectsWhicheverIsPressed() {
        var selected: [String] = []
        let hosted = host(StepList(items: steps(["One", "Two"], off: ["Two"])) { selected.append($0) })
        let values = nodes(.button, in: hosted).map { node -> String? in
            let value: Any?? = node.accessibilityValue?()
            return (value ?? nil) as? String
        }
        XCTAssertEqual(values, [Strings.Workflow.stepOnValue, Strings.Workflow.stepOffValue])
        XCTAssertEqual(button(Strings.Workflow.stepGoToLabel("Two"), in: hosted)?.accessibilityPerformPress?(), true)
        XCTAssertEqual(button(Strings.Workflow.stepGoToLabel("One"), in: hosted)?.accessibilityPerformPress?(), true)
        XCTAssertEqual(selected, ["Two", "One"])
    }

    /// The validation error is shown under the field only while there is one.
    func testPathFieldShowsItsErrorOnlyWhenThereIsOne() {
        func field(error: String?) -> some View {
            PathField(placeholder: "Path", path: .constant(""), error: error)
        }
        XCTAssertTrue(texts(in: host(field(error: "No such folder"))).contains("No such folder"))
        XCTAssertFalse(texts(in: host(field(error: nil))).contains("No such folder"))
        XCTAssertNotNil(button(Strings.Common.browse, in: host(field(error: nil))))
    }

    /// Rows in one group share a control column however long their labels are, with or
    /// without help.
    func testOptionGroupLinesUpControlsOfRowsWithDifferentLabels() {
        let hosted = host(OptionGroup {
            OptionRow(label: "A") { Button("First") {} }
            OptionRow(label: "Clock correction", help: "Help") { Button("Second") {} }
            OptionRow(label: "Camera") { Button("Third") {} }
        })
        let edges = ["First", "Second", "Third"].map { button($0, in: hosted)?.accessibilityFrame?().minX }
        XCTAssertNotNil(edges[0])
        XCTAssertEqual(edges[0], edges[1])
        XCTAssertEqual(edges[1], edges[2])
    }

    /// The checkbox writes its binding, unless the row is disabled.
    func testToggleRowWritesItsBindingOnlyWhileEnabled() {
        var isOn = false
        let binding = Binding(get: { isOn }, set: { isOn = $0 })

        let enabled = host(ToggleRow(title: "Option", caption: "Detail", isOn: binding))
        XCTAssertEqual(nodes(.checkBox, in: enabled).first?.isAccessibilityEnabled?(), true)
        XCTAssertEqual(nodes(.checkBox, in: enabled).first?.accessibilityPerformPress?(), true)
        XCTAssertTrue(isOn)

        let disabled = host(ToggleRow(title: "Option", isOn: binding, isEnabled: false))
        XCTAssertEqual(nodes(.checkBox, in: disabled).first?.isAccessibilityEnabled?(), false)
    }

    /// How much of the row's label side is drawn, on a white ground: the sum of each
    /// pixel's darkness across the left half, where the label sits in a grouped form.
    private func labelInk<V: View>(_ row: V) throws -> CGFloat {
        let hosted = host(Form { row }.formStyle(.grouped).environment(\.colorScheme, .light), width: 400)
        hosted.appearance = NSAppearance(named: .aqua)
        HostedWindow.settle(hosted)
        let labelSide = NSRect(x: 0, y: 0, width: hosted.bounds.width / 2, height: hosted.bounds.height)
        let bitmap = try XCTUnwrap(hosted.bitmapImageRepForCachingDisplay(in: labelSide))
        hosted.cacheDisplay(in: labelSide, to: bitmap)
        var ink: CGFloat = 0
        for x in 0..<bitmap.pixelsWide {
            for y in 0..<bitmap.pixelsHigh {
                ink += 1 - (bitmap.colorAt(x: x, y: y)?.usingColorSpace(.deviceGray)?.whiteComponent ?? 1)
            }
        }
        return ink
    }

    /// A disabled switch keeps its label at full strength, and in dark mode an off switch
    /// looks the same either way, so a disabled row must dim its own label: whether it is
    /// disabled itself, or sits in a form disabled around it, as Workflow's is mid-run.
    func testDisabledToggleRowDimsItsLabel() throws {
        let enabled = try labelInk(ToggleRow(title: "Include network locations", isOn: .constant(false)))
        let disabled = try labelInk(ToggleRow(title: "Include network locations", isOn: .constant(false),
                                              isEnabled: false))
        let disabledAround = try labelInk(ToggleRow(title: "Include network locations", isOn: .constant(false))
            .disabled(true))
        XCTAssertLessThan(disabled, enabled * 0.8)
        XCTAssertLessThan(disabledAround, enabled * 0.8)
    }

    private func actionBar(isRunning: Bool, canRun: Bool,
                           onRun: @escaping () -> Void = {}, onCancel: @escaping () -> Void = {}) -> some View {
        ActionBar(modes: [ActionMode(title: "Preview", value: false), ActionMode(title: "Commit", value: true)],
                  mode: .constant(false), primaryTitle: "Go", cancelTitle: "Stop",
                  isRunning: isRunning, canRun: canRun, onRun: onRun, onCancel: onCancel)
    }

    /// Idle, the primary button runs and there is nothing to cancel.
    func testActionBarRunsWhenIdle() {
        var runs = 0
        let hosted = host(actionBar(isRunning: false, canRun: true, onRun: { runs += 1 }))
        XCTAssertEqual(button("Go", in: hosted)?.accessibilityPerformPress?(), true)
        XCTAssertEqual(runs, 1)
        XCTAssertNil(button("Stop", in: hosted))
    }

    /// A form that is not ready cannot be run.
    func testActionBarPrimaryIsDisabledUntilItCanRun() {
        let hosted = host(actionBar(isRunning: false, canRun: false))
        XCTAssertEqual(button("Go", in: hosted)?.isAccessibilityEnabled?(), false)
    }

    /// While running, the primary button is inert and Cancel is the one live control.
    func testActionBarOffersCancelWhileRunning() {
        var cancels = 0
        let hosted = host(actionBar(isRunning: true, canRun: true, onCancel: { cancels += 1 }))
        XCTAssertEqual(button("Go", in: hosted)?.isAccessibilityEnabled?(), false)
        XCTAssertEqual(button("Stop", in: hosted)?.accessibilityPerformPress?(), true)
        XCTAssertEqual(cancels, 1)
    }

    /// Clicking an optional step's card header turns the step on and off in the session,
    /// and with it the card's options. A required step has no such control, and the
    /// session refuses to turn one off whoever asks.
    func testStepToggling() {
        let state = AppState()
        state.selectedTab = .workflow
        state.workflowSession = WorkflowSession(profileName: "probe", gyroflowAvailable: false)
        let hosted = host(WorkflowView(state: state), width: WorkflowView.formWidth)
        let session = state.workflowSession

        XCTAssertFalse(session.enabledSteps.contains(.archiveSource))
        XCTAssertEqual(button(PipelineStep.archiveSource.label, in: hosted)?.accessibilityPerformPress?(), true)
        XCTAssertTrue(session.enabledSteps.contains(.archiveSource))

        session.toggle(.archiveSource)
        XCTAssertFalse(session.enabledSteps.contains(.archiveSource))

        XCTAssertTrue(PipelineStep.ingest.isAlwaysOn)
        XCTAssertNil(button(PipelineStep.ingest.label, in: hosted))
        // The steps row above the cards lists every step, required ones too, under its own name.
        XCTAssertNotNil(button(Strings.Workflow.stepGoToLabel(PipelineStep.ingest.label), in: hosted))
        session.enabledSteps.insert(.ingest)
        session.toggle(.ingest)
        XCTAssertTrue(session.enabledSteps.contains(.ingest))
    }

    /// A camera is shown by name; with none recorded the row says so, on both screens.
    func testCameraValueShowsCameraNameOrNoneRecorded() {
        let withCamera = host(CameraValue(make: "SONY", model: "ILCE-7M5"))
        XCTAssertEqual(texts(in: withCamera), ["SONY ILCE-7M5"])

        let without = host(CameraValue(make: nil, model: ""))
        XCTAssertEqual(texts(in: without), [Strings.Common.noCameraRecorded])
    }
}
