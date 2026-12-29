import Foundation
import WatchConnectivity

struct WatchReplyItem: Identifiable, Hashable {
    let id = UUID()
    let text: String
    let timestamp: Date
}

@MainActor
final class WatchSessionManager: NSObject, ObservableObject {
    static let shared = WatchSessionManager()

    @Published var isReachable = false
    @Published var statusText = "Initializing..."
    @Published var replies: [WatchReplyItem] = []

    private override init() {
        super.init()
        activate()
    }

    func activate() {
        guard WCSession.isSupported() else {
            statusText = "WatchConnectivity unsupported"
            return
        }
        let session = WCSession.default
        if session.delegate !== self {
            session.delegate = self
        }
        session.activate()
    }

    func sendCommand(_ text: String) {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return }
        dispatchPayload([
            "type": "voice_command",
            "text": trimmed,
            "sentAt": Date().timeIntervalSince1970
        ])
    }

    func sendQuickAction(_ action: String) {
        dispatchPayload([
            "type": "quick_action",
            "action": action,
            "sentAt": Date().timeIntervalSince1970
        ])
    }

    func requestSync() {
        dispatchPayload([
            "type": "sync_request",
            "sentAt": Date().timeIntervalSince1970
        ])
    }

    private func dispatchPayload(_ payload: [String: Any]) {
        let session = WCSession.default
        guard session.activationState == .activated else {
            session.transferUserInfo(payload)
            statusText = "Queued (activating)"
            return
        }

        if session.isReachable {
            statusText = "Sending to iPhone..."
            session.sendMessage(payload, replyHandler: { [weak self] response in
                Task { @MainActor in
                    self?.consumeResponse(response, fallbackStatus: "Synced")
                }
            }, errorHandler: { [weak self] error in
                Task { @MainActor in
                    session.transferUserInfo(payload)
                    self?.statusText = "Queued (\(error.localizedDescription))"
                }
            })
        } else {
            session.transferUserInfo(payload)
            statusText = "Queued for background sync"
        }
    }

    private func consumeResponse(_ payload: [String: Any], fallbackStatus: String) {
        if let text = payload["reply"] as? String, !text.isEmpty {
            replies.insert(WatchReplyItem(text: text, timestamp: Date()), at: 0)
            replies = Array(replies.prefix(30))
        }
        statusText = (payload["status"] as? String) ?? fallbackStatus
    }
}

extension WatchSessionManager: WCSessionDelegate {
    nonisolated func session(
        _ session: WCSession,
        activationDidCompleteWith activationState: WCSessionActivationState,
        error: Error?
    ) {
        Task { @MainActor in
            self.isReachable = session.isReachable
            if let error {
                self.statusText = "Activation error: \(error.localizedDescription)"
            } else {
                self.statusText = activationState == .activated ? "Connected" : "Inactive"
            }
        }
    }

    nonisolated func sessionReachabilityDidChange(_ session: WCSession) {
        Task { @MainActor in
            self.isReachable = session.isReachable
            self.statusText = session.isReachable ? "iPhone Reachable" : "Background Mode"
        }
    }

    nonisolated func session(_ session: WCSession, didReceiveMessage message: [String: Any]) {
        Task { @MainActor in
            self.consumeResponse(message, fallbackStatus: "New message")
        }
    }

    nonisolated func session(
        _ session: WCSession,
        didReceiveMessage message: [String: Any],
        replyHandler: @escaping ([String: Any]) -> Void
    ) {
        Task { @MainActor in
            self.consumeResponse(message, fallbackStatus: "New message")
            replyHandler(["status": "ok"])
        }
    }

    nonisolated func session(
        _ session: WCSession,
        didReceiveApplicationContext applicationContext: [String: Any]
    ) {
        Task { @MainActor in
            self.consumeResponse(applicationContext, fallbackStatus: "Context updated")
        }
    }

    nonisolated func session(_ session: WCSession, didReceiveUserInfo userInfo: [String: Any] = [:]) {
        Task { @MainActor in
            self.consumeResponse(userInfo, fallbackStatus: "Queued reply received")
        }
    }
}

