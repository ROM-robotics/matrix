import Foundation
import SwiftUI

@MainActor
final class VoiceInputController: ObservableObject {
    enum State: Equatable {
        case idle
        case requestingPermission
        case recording
        case transcribing
        case preview
        case error(String)
    }

    @Published var selectedModel: ASRModel = .appleSpeech {
        didSet {
            guard oldValue != selectedModel else { return }
            UserDefaults.standard.set(selectedModel.rawValue, forKey: Self.selectedModelKey)
            invalidateEngine()
        }
    }

    @Published var transcript = ""
    @Published private(set) var state: State = .idle
    @Published private(set) var lastLatency: TimeInterval?
    @Published private(set) var lastEngine: ASREngineKind?
    @Published private(set) var computeReport: ComputeReport?
    @Published private(set) var configuredCloudModels: Set<ASRModel> = []
    @Published private(set) var audioLevel: Float = 0
    @Published private(set) var waveformSamples: [Float] = []

    private let recorder = AudioRecorder()
    private var engine: BurmeseASRService?
    private var engineKind: ASREngineKind?
    private var transcribeTask: Task<Void, Never>?
    private var meteringTimer: Timer?

    static let waveformSampleCount = 36
    private static let selectedModelKey = "selectedASRModel"

    init() {
        refreshConfiguredModels()
        if let stored = UserDefaults.standard.string(forKey: Self.selectedModelKey),
           let model = ASRModel(rawValue: stored) {
            selectedModel = model
        }
    }

    var isRecording: Bool {
        state == .recording
    }

    var isTranscribing: Bool {
        state == .requestingPermission || state == .transcribing
    }

    var isBusy: Bool {
        isTranscribing
    }

    var canRecord: Bool {
        if isRecording {
            return true
        }
        if isTranscribing {
            return false
        }
        if selectedModel.isCloud {
            return hasAPIKey(for: selectedModel)
        }
        return true
    }

    var transcribingMessage: String {
        switch selectedModel {
        case .appleSpeech:
            return "Transcribing with Apple Speech..."
        case .geminiTranscribe:
            return "Transcribing with Gemini cloud..."
        case .openAITranscribe:
            return "Transcribing with OpenAI cloud..."
        case .openCodeTranscribe:
            return "Transcribing with OpenCode cloud..."
        }
    }

    var statusText: String {
        switch state {
        case .idle:
            if selectedModel.isCloud, !hasAPIKey(for: selectedModel) {
                return "API key missing — enter your key below"
            }
            return "Ready"
        case .requestingPermission:
            return "Requesting microphone permission..."
        case .recording:
            return "Recording... tap Stop to transcribe"
        case .transcribing:
            return transcribingMessage
        case .preview:
            return "Transcript ready — edit before sending"
        case .error(let message):
            return message
        }
    }

    func hasAPIKey(for model: ASRModel) -> Bool {
        configuredCloudModels.contains(model)
    }

    func toggleRecording() {
        if state == .recording {
            stopRecording()
        } else if canRecord {
            startRecording()
        }
    }

    func startRecording() {
        transcribeTask?.cancel()
        transcribeTask = nil
        engine?.cancel()
        transcript = ""
        lastLatency = nil
        lastEngine = nil
        state = .requestingPermission

        Task { [weak self] in
            guard let self else { return }
            let granted = await self.recorder.requestPermission()
            guard granted else {
                self.state = .error(ASRError.microphonePermissionDenied.localizedDescription)
                return
            }

            do {
                _ = try self.recorder.start()
                self.waveformSamples = Array(repeating: 0, count: Self.waveformSampleCount)
                self.startMetering()
                self.state = .recording
            } catch {
                self.state = .error(error.localizedDescription)
            }
        }
    }

    func stopRecording() {
        guard state == .recording,
              let audioURL = recorder.stop() else {
            return
        }
        stopMetering()

        let model = selectedModel
        state = .transcribing
        let startedAt = Date()

        transcribeTask = Task { [weak self] in
            guard let self else { return }
            defer {
                self.computeReport = self.engine?.lastComputeReport
                try? FileManager.default.removeItem(at: audioURL)
            }
            do {
                let service = self.service(for: model)
                try await service.prepare()
                let rawText = try await service.transcribe(audioURL: audioURL)
                try Task.checkCancellation()

                let cleaned = TranscriptPostProcessor.clean(rawText)
                self.transcript = cleaned
                self.lastLatency = Date().timeIntervalSince(startedAt)
                self.lastEngine = service.kind

                guard !cleaned.isEmpty else {
                    self.state = .error(ASRError.noTranscript.localizedDescription)
                    return
                }
                self.state = .preview
            } catch is CancellationError {
                self.state = .idle
            } catch {
                if Task.isCancelled || (error as? ASRError) == .cancelled {
                    self.state = .idle
                    return
                }
                self.state = .error(error.localizedDescription)
            }
        }
    }

    func cancel() {
        transcribeTask?.cancel()
        transcribeTask = nil
        engine?.cancel()
        stopMetering()
        waveformSamples = []
        audioLevel = 0
        if state == .recording {
            recorder.cancel()
        }
        state = .idle
    }

    func clear() {
        cancel()
        transcript = ""
        lastLatency = nil
        lastEngine = nil
    }

    @discardableResult
    func saveAPIKey(_ value: String, for model: ASRModel) -> Bool {
        guard model.isCloud, !isBusy, !isRecording else { return false }
        let saved = CloudKeyStore.save(value, for: model)
        refreshConfiguredModels()
        return saved
    }

    func removeAPIKey(for model: ASRModel) {
        guard model.isCloud, !isBusy, !isRecording else { return }
        CloudKeyStore.delete(for: model)
        refreshConfiguredModels()
    }

    private func refreshConfiguredModels() {
        configuredCloudModels = Set(
            ASRModel.allCases.filter { model in
                model.isCloud && !CloudKeyStore.load(for: model).isEmpty
            }
        )
    }

    private func service(for model: ASRModel) -> BurmeseASRService {
        let kind: ASREngineKind
        switch model {
        case .appleSpeech:
            kind = .appleSpeech
        case .geminiTranscribe:
            kind = .gemini
        case .openAITranscribe:
            kind = .openAI
        case .openCodeTranscribe:
            kind = .openCode
        }
        if let engine, engineKind == kind {
            return engine
        }
        let created: BurmeseASRService
        switch model {
        case .appleSpeech:
            created = AppleSpeechEngine(localeIdentifier: "en-US")
        case .geminiTranscribe:
            created = GeminiEngine()
        case .openAITranscribe:
            created = OpenAITranscriptionEngine(provider: .openAI)
        case .openCodeTranscribe:
            created = OpenAITranscriptionEngine(provider: .openCode)
        }
        engine = created
        engineKind = kind
        return created
    }

    private func invalidateEngine() {
        engine?.cancel()
        engine = nil
        engineKind = nil
    }

    private func startMetering() {
        stopMetering()
        let timer = Timer.scheduledTimer(withTimeInterval: 0.06, repeats: true) { [weak self] _ in
            guard let self else { return }
            let level = self.recorder.currentLevel()
            self.audioLevel = level
            self.waveformSamples.append(level)
            if self.waveformSamples.count > Self.waveformSampleCount {
                self.waveformSamples.removeFirst(self.waveformSamples.count - Self.waveformSampleCount)
            }
        }
        RunLoop.main.add(timer, forMode: .common)
        meteringTimer = timer
    }

    private func stopMetering() {
        meteringTimer?.invalidate()
        meteringTimer = nil
        audioLevel = 0
    }
}
