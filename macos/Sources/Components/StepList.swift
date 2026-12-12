import SwiftUI

/// One entry of a `StepList`.
struct StepListItem: Identifiable {
    let id: String
    let icon: String
    let label: String
    let tint: Color
    let isOn: Bool
}

/// The steps a run will take, in order, as one line of text: a table of contents for
/// the step cards below it. Steps that are off stay in the line, dimmed, so the line
/// reads as the whole plan. Pressing a step calls `onSelect` with its id. VoiceOver
/// names each "Go to <step>", so it is never confused with the card header's toggle.
///
/// Labelled when the whole line fits; otherwise icons only, named on hover. A label
/// never wraps: squeezed, every label broke mid-word.
struct StepList: View {
    let items: [StepListItem]
    var onSelect: (String) -> Void = { _ in }

    var body: some View {
        ViewThatFits(in: .horizontal) {
            row(showsLabels: true)
            row(showsLabels: false)
        }
    }

    private func row(showsLabels: Bool) -> some View {
        HStack(spacing: Theme.Space.sm) {
            ForEach(Array(items.enumerated()), id: \.element.id) { index, item in
                Button {
                    onSelect(item.id)
                } label: {
                    HStack(spacing: Theme.Space.xs) {
                        Image(systemName: item.icon)
                            .font(Theme.Typography.detailIcon)
                            .foregroundStyle(item.isOn ? AnyShapeStyle(item.tint) : AnyShapeStyle(Theme.Text.tertiary))
                        if showsLabels {
                            Text(item.label)
                                .font(Theme.Typography.subheadline)
                                .foregroundStyle(item.isOn ? Theme.Text.secondary : Theme.Text.tertiary)
                                .lineLimit(1)
                                .fixedSize()
                        }
                    }
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .help(item.isOn ? item.label : Strings.Workflow.stepOffHelp(item.label))
                .accessibilityLabel(Strings.Workflow.stepGoToLabel(item.label))
                .accessibilityValue(item.isOn ? Strings.Workflow.stepOnValue : Strings.Workflow.stepOffValue)

                if index < items.count - 1 {
                    Image(systemName: "chevron.forward")
                        .font(Theme.Typography.detail)
                        .foregroundStyle(Theme.Text.tertiary)
                }
            }
        }
    }
}
