import SwiftUI

@main
struct ElementXWatchApp: App {
    @StateObject private var session = WatchSessionManager.shared

    var body: some Scene {
        WindowGroup {
            WatchContentView()
                .onAppear {
                    session.activate()
                }
        }
    }
}

