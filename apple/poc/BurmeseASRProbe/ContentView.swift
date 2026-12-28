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

    // Luxury blue accent for the audio waveform
    static let profileLuxuryBlueDeep = Color(hex: 0x153A78)
    static let profileLuxuryBlue = Color(hex: 0x367EC9)
    static let profileLuxuryBlueHighlight = Color(hex: 0x9AC9F0)
}

struct ContentView: View {
    @StateObject private var controller = VoiceInputController()
    @State private var apiKeyInput = ""
    @State private var apiKeyMessage: String?

    var body: some View {
        NavigationStack {
            ZStack {
                Color.profileBackground
                    .ignoresSafeArea()

                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        modelCard
                        statusRow
                        recorderSection
                        transcriptSection
                        actionsRow
                        computeCard
                    }
                    .padding(.horizontal, 16)
                    .padding(.top, 8)
                    .padding(.bottom, 28)
                }
                .scrollDismissesKeyboard(.interactively)
            }
            .navigationTitle("Burmese ASR Probe")
            .navigationBarTitleDisplayMode(.inline)
            .toolbarBackground(Color.profileBackground, for: .navigationBar)
            .toolbarBackground(.visible, for: .navigationBar)
            .toolbarColorScheme(.dark, for: .navigationBar)
        }
        .onChange(of: controller.selectedModel) { _, _ in
            apiKeyInput = ""
            apiKeyMessage = nil
        }
    }

    // MARK: - Model

    private var modelCard: some View {
        VStack(alignment: .leading, spacing: 10) {
            sectionTitle("Model")

            Picker("Model", selection: $controller.selectedModel) {
                ForEach(ASRModel.allCases) { model in
                    Text(model.title).tag(model)
                }
            }
            .pickerStyle(.menu)
            .tint(Color.profileAccentOrange)
            .disabled(controller.isRecording || controller.isBusy)

            Text(controller.selectedModel.detail)
                .font(.caption2)
                .foregroundStyle(Color.profileForegroundMuted)
                .fixedSize(horizontal: false, vertical: true)

            if controller.selectedModel.isCloud {
                cloudKeyControls(for: controller.selectedModel)
            } else {
                appleSpeechControls
            }
        }
        .cardStyle()
    }

    @ViewBuilder
    private var appleSpeechControls: some View {
        HStack(spacing: 8) {
            Image(systemName: "waveform.badge.mic")
                .foregroundStyle(Color.profileLuxuryBlueHighlight)
            Text("Apple on-device English recognizer (en-US)")
                .font(.footnote.weight(.medium))
                .foregroundStyle(Color.profileForeground)
        }
        .padding(.vertical, 2)

        Text("No model to load. The first recording asks for Speech Recognition permission. Works offline once the en-US on-device asset is available on this iPhone.")
            .font(.caption2)
            .foregroundStyle(Color.profileForegroundMuted)
            .fixedSize(horizontal: false, vertical: true)
    }

    @ViewBuilder
    private func cloudKeyControls(for model: ASRModel) -> some View {
        sectionTitle(apiKeyTitle(for: model))

        HStack(spacing: 8) {
            Image(systemName: controller.hasAPIKey(for: model) ? "checkmark.circle.fill" : "key.slash")
                .foregroundStyle(controller.hasAPIKey(for: model) ? Color.profileLuxuryBlueHighlight : Color.profileAccentOrange)
            Text(controller.hasAPIKey(for: model) ? "API key saved in Keychain" : "No API key saved")
                .font(.footnote.weight(.medium))
                .foregroundStyle(Color.profileForeground)
            Spacer()
            if controller.hasAPIKey(for: model) {
                Button("Remove") {
                    controller.removeAPIKey(for: model)
                    apiKeyMessage = nil
                }
                .font(.caption.weight(.semibold))
                .buttonStyle(.bordered)
                .tint(Color.profileButtonPrimaryPressed)
                .disabled(controller.isBusy || controller.isRecording)
            }
        }
        .padding(.vertical, 2)

        HStack(spacing: 8) {
            SecureField(apiKeyPlaceholder(for: model), text: $apiKeyInput)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .padding(8)
                .foregroundStyle(Color.profileForegroundOnLight)
                .background(Color.profileSurfaceAlt)
                .cornerRadius(8)
                .disabled(controller.isBusy || controller.isRecording)

            Button("Save") {
                let saved = controller.saveAPIKey(apiKeyInput, for: model)
                if saved {
                    apiKeyInput = ""
                    apiKeyMessage = "Saved in Keychain"
                } else {
                    apiKeyMessage = "Could not save key"
                }
            }
            .font(.caption.weight(.semibold))
            .buttonStyle(.borderedProminent)
            .tint(Color.profileAccentOrange)
            .foregroundStyle(Color.profileForeground)
            .disabled(controller.isBusy || controller.isRecording)
        }

        if let apiKeyMessage {
            Text(apiKeyMessage)
                .font(.caption2)
                .foregroundStyle(Color.profileForegroundMuted)
        }

        if let url = apiKeyURL(for: model) {
            Link(apiKeyLinkLabel(for: model), destination: url)
                .font(.caption.weight(.semibold))
                .foregroundStyle(Color.profileLuxuryBlueHighlight)
        }

        Text(apiKeyHint(for: model))
            .font(.caption2)
            .foregroundStyle(Color.profileForegroundMuted)
            .fixedSize(horizontal: false, vertical: true)
    }

    private var statusRow: some View {
        HStack(alignment: .top, spacing: 10) {
            Circle()
                .fill(statusColor)
                .frame(width: 9, height: 9)
                .padding(.top, 5)
            Text(controller.statusText)
                .font(.footnote)
                .foregroundStyle(Color.profileForegroundMuted)
                .fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 0)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
        .background(Color.profileBackgroundDeep.opacity(0.6))
        .cornerRadius(10)
    }

    // MARK: - Recorder

    private var recorderSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            GeometryReader { geometry in
                let spacing: CGFloat = 10
                let buttonWidth = max(76, (geometry.size.width - spacing) * 0.25)

                HStack(spacing: spacing) {
                    Button {
                        controller.toggleRecording()
                    } label: {
                        VStack(spacing: 2) {
                            Image(systemName: controller.isRecording ? "stop.circle.fill" : "mic.circle.fill")
                                .font(.title3)
                            Text(controller.isRecording ? "Stop" : "Record")
                                .font(.caption2.weight(.semibold))
                                .lineLimit(1)
                                .minimumScaleFactor(0.75)
                        }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(controller.isRecording ? Color.profileButtonPrimaryPressed : Color.profileAccentOrange)
                    .foregroundStyle(Color.profileForeground)
                    .disabled(!controller.canRecord)
                    .frame(width: buttonWidth, height: geometry.size.height)
                    .accessibilityLabel(controller.isRecording ? "Stop and transcribe" : "Start recording")

                    if showsWaveform {
                        WaveformView(mode: waveMode)
                            .frame(maxWidth: .infinity)
                            .frame(height: 40)
                            .transition(.opacity)
                    } else {
                        Color.clear
                            .frame(maxWidth: .infinity, maxHeight: 1)
                    }
                }
            }
            .frame(height: 54)
            .animation(.easeInOut(duration: 0.15), value: showsWaveform)

            if controller.isTranscribing {
                HStack(spacing: 6) {
                    ProgressView()
                        .tint(Color.profileAccentOrange)
                    Text(controller.transcribingMessage)
                        .font(.caption2)
                        .foregroundStyle(Color.profileForegroundMuted)
                }
            }
        }
    }

    // MARK: - Transcript

    private var transcriptSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            sectionTitle(controller.selectedModel == .appleSpeech ? "English transcript" : "Burmese transcript")

            TextEditor(text: $controller.transcript)
                .font(.body)
                .foregroundStyle(Color.profileForeground)
                .scrollContentBackground(.hidden)
                .padding(10)
                .frame(minHeight: 140)
                .background(Color.profileBackgroundDeep.opacity(0.6))
                .cornerRadius(12)
                .overlay(
                    RoundedRectangle(cornerRadius: 12)
                        .stroke(Color.profileSurface, lineWidth: 1)
                )
                .disabled(controller.isBusy || controller.isRecording)

            if let latency = controller.lastLatency, let engine = controller.lastEngine {
                Text(String(format: "Latency: %.2f s · Engine: %@", latency, engine.rawValue))
                    .font(.caption2)
                    .foregroundStyle(Color.profileForegroundMuted)
            }
        }
    }

    private var actionsRow: some View {
        HStack(spacing: 10) {
            Button("Clear") {
                controller.clear()
            }
            .font(.footnote.weight(.semibold))
            .buttonStyle(.bordered)
            .tint(Color.profileAccentOrange)
            .foregroundStyle(Color.profileForeground)
            .disabled(controller.isBusy)

            Button("Cancel") {
                controller.cancel()
            }
            .font(.footnote.weight(.semibold))
            .buttonStyle(.bordered)
            .tint(Color.profileButtonPrimaryPressed)
            .foregroundStyle(Color.profileForeground)
            .disabled(!controller.isBusy && !controller.isRecording)

            Spacer()

            Button("Copy") {
                UIPasteboard.general.string = controller.transcript
            }
            .font(.footnote.weight(.semibold))
            .buttonStyle(.borderedProminent)
            .tint(Color.profileAccentOrange)
            .foregroundStyle(Color.profileForeground)
            .disabled(controller.transcript.isEmpty)
        }
    }

    // MARK: - Compute

    private var computeCard: some View {
        VStack(alignment: .leading, spacing: 8) {
            sectionTitle("Compute & Resources")
            Text(resourceStatus)
                .font(.caption)
                .foregroundStyle(Color.profileForegroundMuted)
                .fixedSize(horizontal: false, vertical: true)

            if let report = controller.computeReport {
                Text(report.logLines.joined(separator: "\n"))
                    .font(.system(.caption2, design: .monospaced))
                    .foregroundStyle(Color.profileForegroundMuted)
                    .fixedSize(horizontal: false, vertical: true)
            }

            Button("Copy Log") {
                UIPasteboard.general.string = controller.computeReport?.logLines.joined(separator: "\n") ?? resourceStatus
            }
            .font(.caption.weight(.semibold))
            .tint(Color.profileAccentOrange)
            .disabled(controller.computeReport == nil)
        }
        .cardStyle()
    }

    // MARK: - Helpers

    private func sectionTitle(_ text: String) -> some View {
        Text(text.uppercased())
            .font(.caption2.weight(.semibold))
            .tracking(0.8)
            .foregroundStyle(Color.profileForegroundMuted)
    }

    private var showsWaveform: Bool {
        switch controller.state {
        case .requestingPermission, .recording:
            return true
        default:
            return false
        }
    }

    private var waveMode: WaveformView.Mode {
        switch controller.state {
        case .recording:
            return .live(controller.waveformSamples)
        case .requestingPermission, .transcribing:
            return .transcribing
        default:
            return .idle
        }
    }

    private var resourceStatus: String {
        if controller.isBusy {
            switch controller.selectedModel {
            case .appleSpeech:
                return "Running: Apple Speech on-device recognizer"
            case .geminiTranscribe:
                return "Running: Gemini cloud request (network + Google cloud compute)"
            case .openAITranscribe:
                return "Running: OpenAI cloud request (network + OpenAI compute)"
            case .openCodeTranscribe:
                return "Running: OpenCode cloud request (network + OpenCode compute)"
            }
        }
        switch controller.selectedModel {
        case .appleSpeech:
            return "Idle: Apple Speech on-device ready (no local model in RAM)"
        case .geminiTranscribe:
            return controller.hasAPIKey(for: .geminiTranscribe)
                ? "Idle: Gemini cloud ready · no local model in RAM"
                : "Idle: Gemini API key missing"
        case .openAITranscribe:
            return controller.hasAPIKey(for: .openAITranscribe)
                ? "Idle: OpenAI cloud ready · no local model in RAM"
                : "Idle: OpenAI API key missing"
        case .openCodeTranscribe:
            return controller.hasAPIKey(for: .openCodeTranscribe)
                ? "Idle: OpenCode cloud ready · no local model in RAM"
                : "Idle: OpenCode API key missing"
        }
    }

    private var statusColor: Color {
        switch controller.state {
        case .idle:
            return Color.profileForegroundMuted
        case .requestingPermission:
            return Color.profileAccentOrange
        case .recording:
            return Color.profileLuxuryBlueHighlight
        case .transcribing:
            return Color.profileAccentOrange
        case .preview:
            return Color.profileLuxuryBlue
        case .error:
            return Color.profileButtonPrimaryPressed
        }
    }

    private func apiKeyTitle(for model: ASRModel) -> String {
        switch model {
        case .geminiTranscribe:
            return "Gemini API Key"
        case .openAITranscribe:
            return "OpenAI API Key"
        case .openCodeTranscribe:
            return "OpenCode API Key"
        case .appleSpeech:
            return ""
        }
    }

    private func apiKeyPlaceholder(for model: ASRModel) -> String {
        switch model {
        case .geminiTranscribe:
            return "Paste AI Studio API key"
        case .openAITranscribe:
            return "Paste OpenAI API key"
        case .openCodeTranscribe:
            return "Paste OpenCode API key"
        case .appleSpeech:
            return ""
        }
    }

    private func apiKeyURL(for model: ASRModel) -> URL? {
        let urlString: String
        switch model {
        case .geminiTranscribe:
            urlString = "https://aistudio.google.com/apikey"
        case .openAITranscribe:
            urlString = "https://platform.openai.com/api-keys"
        case .openCodeTranscribe:
            urlString = "https://opencode.ai/console"
        case .appleSpeech:
            return nil
        }
        return URL(string: urlString)
    }

    private func apiKeyLinkLabel(for model: ASRModel) -> String {
        switch model {
        case .geminiTranscribe:
            return "Get a free Google AI Studio API key"
        case .openAITranscribe:
            return "Get an OpenAI API key"
        case .openCodeTranscribe:
            return "Get an OpenCode API key"
        case .appleSpeech:
            return ""
        }
    }

    private func apiKeyHint(for model: ASRModel) -> String {
        switch model {
        case .geminiTranscribe:
            return "Uses gemini-transcribe-1 free tier (30 requests/min · 100,000 tokens/min · 300 requests/day). Needs internet; audio is sent to Google and free-tier content may be used to improve Google products."
        case .openAITranscribe:
            return "Uses the OpenAI Audio Transcriptions API (gpt-transcribe). Needs internet, an OpenAI API key and API credits; audio is sent to OpenAI."
        case .openCodeTranscribe:
            return "Uses the OpenCode Console inference gateway (gpt-transcribe). Needs internet, an OpenCode API key and credits; audio is sent to OpenCode."
        case .appleSpeech:
            return ""
        }
    }
}

private extension View {
    func cardStyle() -> some View {
        self
            .padding(14)
            .background(Color.profileSurface.opacity(0.55))
            .cornerRadius(14)
            .overlay(
                RoundedRectangle(cornerRadius: 14)
                    .stroke(Color.profileSurface, lineWidth: 1)
            )
    }
}

private struct WaveformView: View {
    enum Mode {
        case idle
        case live([Float])
        case transcribing
    }

    let mode: Mode

    private var isAnimated: Bool {
        switch mode {
        case .idle:
            return false
        case .live, .transcribing:
            return true
        }
    }

    var body: some View {
        Group {
            if isAnimated {
                TimelineView(.animation) { timeline in
                    Canvas { context, size in
                        drawWave(in: &context, size: size, elapsed: timeline.date.timeIntervalSinceReferenceDate)
                    }
                }
            } else {
                Canvas { context, size in
                    drawWave(in: &context, size: size, elapsed: 0)
                }
            }
        }
        .accessibilityLabel(accessibilityText)
    }

    private func drawWave(in context: inout GraphicsContext, size: CGSize, elapsed: Double) {
        guard size.width > 1, size.height > 1 else { return }

        let midY = size.height / 2
        let maxAmplitude = max(1, size.height / 2 - 1)
        var path = Path()
        var x: CGFloat = 0
        var isFirst = true

        while x <= size.width {
            let position = Double(x / size.width)
            let amplitude = amplitude(at: position, elapsed: elapsed)
            let carrier = sin((position * 10.0 + elapsed * 2.4) * Double.pi * 2)
            let y = midY + CGFloat(carrier * amplitude) * maxAmplitude
            let point = CGPoint(x: x, y: y)
            if isFirst {
                path.move(to: point)
                isFirst = false
            } else {
                path.addLine(to: point)
            }
            x += 1.0
        }

        let shading = GraphicsContext.Shading.linearGradient(
            Gradient(colors: [
                Color.profileLuxuryBlue,
                Color.profileLuxuryBlueHighlight,
                Color.profileAccentOrange
            ]),
            startPoint: CGPoint(x: 0, y: midY),
            endPoint: CGPoint(x: size.width, y: midY)
        )
        context.stroke(
            path,
            with: shading,
            style: StrokeStyle(lineWidth: 1.1, lineCap: .round, lineJoin: .round)
        )
    }

    private func amplitude(at position: Double, elapsed: Double) -> Double {
        switch mode {
        case .idle:
            return 0.16 + 0.08 * abs(sin(position * Double.pi * 3))
        case .live(let samples):
            let index = min(samples.count - 1, max(0, Int(position * Double(max(samples.count - 1, 1)))))
            let sample = samples.isEmpty ? 0 : Double(samples[index])
            return max(0.14, min(1.0, sample))
        case .transcribing:
            let phase = (position - elapsed * 0.45) * Double.pi * 2
            let wave = max(0, sin(phase))
            let ripple = 0.55 + 0.45 * sin(elapsed * 7.0 + position * 10.0)
            return min(1.0, 0.16 + 0.55 * wave * wave * ripple)
        }
    }

    private var accessibilityText: String {
        switch mode {
        case .idle:
            return "Audio waveform idle"
        case .live:
            return "Live microphone waveform"
        case .transcribing:
            return "Transcription progress waveform"
        }
    }
}
