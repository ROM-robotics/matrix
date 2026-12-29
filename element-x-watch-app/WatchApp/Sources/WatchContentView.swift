import SwiftUI

struct WatchContentView: View {
    @StateObject private var session = WatchSessionManager.shared
    @State private var draftText = ""

    var body: some View {
        NavigationStack {
            List {
                Section("Connection") {
                    LabeledContent("State", value: session.statusText)
                    LabeledContent("Link", value: session.isReachable ? "Live" : "Queue")
                    Button("Refresh Sync") {
                        session.requestSync()
                    }
                }

                Section("Composer Command") {
                    TextField("Dictate or type command", text: $draftText)
                        .onSubmit { submitDraft() }

                    Button("Send to Gemini") {
                        submitDraft()
                    }
                    .disabled(draftText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }

                Section("Quick Actions") {
                    Button("Summarize Room") { session.sendQuickAction("summarize") }
                    Button("Latest Status") { session.sendQuickAction("status") }
                    Button("Stop / Cancel") { session.sendQuickAction("cancel") }
                }

                Section("Responses") {
                    if session.replies.isEmpty {
                        Text("No replies yet")
                            .foregroundStyle(.secondary)
                    } else {
                        ForEach(session.replies) { item in
                            VStack(alignment: .leading, spacing: 4) {
                                Text(item.text)
                                    .font(.footnote)
                                Text(item.timestamp.formatted(date: .omitted, time: .shortened))
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                            }
                            .padding(.vertical, 2)
                        }
                    }
                }
            }
            .navigationTitle("Element X")
        }
    }

    private func submitDraft() {
        let text = draftText
        draftText = ""
        session.sendCommand(text)
    }
}

