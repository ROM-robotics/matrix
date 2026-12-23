import SwiftUI
import UIKit

// Color profile 4 tokens (rom_dynamics_rules/.rom_dynamics_rules/rules/07_ui_color_profile.md)
private extension Color {
    init(hex: UInt32) {
        let red = Double((hex >> 16) & 0xFF) / 255.0
        let green = Double((hex >> 8) & 0xFF) / 255.0
        let blue = Double(hex & 0xFF) / 255.0
        self.init(red: red, green: green, blue: blue)
    }

    static let profileBackground = Color(hex: 0x413D3A)
    static let profileBackgroundDeep = Color(hex: 0x2C2724)
    static let profileSurface = Color(hex: 0x4B4744)
    static let profileSurfaceAlt = Color(hex: 0xEAE9E5)
    static let profileForeground = Color(hex: 0xFFFFFF)
    static let profileForegroundMuted = Color(hex: 0xA39F9B)
    static let profileForegroundOnLight = Color(hex: 0x2C2724)
    static let profileAccentOrange = Color(hex: 0xEF7C4B)
    static let profileButtonPrimaryHover = Color(hex: 0xE26A38)
    static let profileButtonPrimaryPressed = Color(hex: 0xC9592B)
    static let profileButtonSecondary = Color(hex: 0x4B4744)
    static let profileButtonSecondaryHover = Color(hex: 0x5A5551)
    static let profileButtonDisabled = Color(hex: 0x57534F)
    static let profileButtonDisabledForeground = Color(hex: 0x8F8B87)
}

struct ContentView: View {
    @StateObject private var controller = VoiceInputController()

    var body: some View {
        NavigationStack {
            ZStack {
                Color.profileBackground
                    .ignoresSafeArea()

                VStack(alignment: .leading, spacing: 16) {
                    Picker("ASR Engine", selection: $controller.selectedEngine) {
                        ForEach(ASREngineKind.allCases) { engine in
                            Text(engine.rawValue).tag(engine)
                        }
                    }
                    .pickerStyle(.segmented)
                    .tint(Color.profileAccentOrange)
                    .disabled(controller.isRecording || controller.isBusy)

                    HStack(spacing: 8) {
                        Circle()
                            .fill(statusColor)
                            .frame(width: 10, height: 10)
                        Text(controller.statusText)
                            .font(.subheadline)
                            .foregroundStyle(Color.profileForegroundMuted)
                    }

                    Text("Burmese transcript")
                        .font(.headline)
                        .foregroundStyle(Color.profileForeground)

                    TextEditor(text: $controller.transcript)
                        .font(.title3)
                        .frame(minHeight: 180)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .scrollContentBackground(.hidden)
                        .foregroundStyle(Color.profileForegroundOnLight)
                        .background(Color.profileSurfaceAlt)
                        .overlay(
                            RoundedRectangle(cornerRadius: 8)
                                .stroke(Color.profileButtonSecondaryHover)
                        )

                    if let latency = controller.lastLatency,
                       let engine = controller.lastEngine {
                        Text(String(format: "Latency: %.2fs · Engine: %@", latency, engine.rawValue))
                            .font(.caption)
                            .foregroundStyle(Color.profileForegroundMuted)
                    }

                    HStack(spacing: 12) {
                        Button {
                            controller.toggleRecording()
                        } label: {
                            Label(
                                controller.isRecording ? "Stop & Transcribe" : "Start Recording",
                                systemImage: controller.isRecording ? "stop.circle.fill" : "mic.circle.fill"
                            )
                            .frame(maxWidth: .infinity)
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(controller.isRecording ? Color.profileButtonPrimaryPressed : Color.profileAccentOrange)
                        .foregroundStyle(Color.profileForeground)
                        .disabled(controller.isBusy)

                        if controller.isBusy {
                            ProgressView()
                                .tint(Color.profileAccentOrange)
                        }
                    }

                    HStack {
                        Button("Cancel", role: .destructive) {
                            controller.cancel()
                        }
                        .tint(Color.profileButtonPrimaryPressed)
                        .disabled(controller.state == .idle)

                        Button("Copy") {
                            UIPasteboard.general.string = controller.transcript
                        }
                        .tint(Color.profileAccentOrange)
                        .disabled(controller.transcript.isEmpty)

                        Spacer()

                        Button("Clear") {
                            controller.clear()
                        }
                        .tint(Color.profileAccentOrange)
                        .disabled(controller.transcript.isEmpty && controller.state == .idle)
                    }
                }
                .padding()
            }
            .navigationTitle("Burmese ASR Probe")
            .toolbarBackground(Color.profileBackground, for: .navigationBar)
            .toolbarBackground(.visible, for: .navigationBar)
            .toolbarColorScheme(.dark, for: .navigationBar)
        }
    }

    private var statusColor: Color {
        switch controller.state {
        case .idle:
            return .profileForegroundMuted
        case .requestingPermission:
            return .profileAccentOrange
        case .recording:
            return .profileButtonPrimaryPressed
        case .transcribing:
            return .profileAccentOrange
        case .preview:
            return .profileForeground
        case .error:
            return .profileButtonPrimaryPressed
        }
    }
}
