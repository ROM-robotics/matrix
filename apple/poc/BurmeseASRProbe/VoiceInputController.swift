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

    @Published var selectedEngine: ASREngineKind = .appleSpeech
    @Published var transcript: String = ""
    @Published private(set) var state: State = .idle
    @Published private(set) var lastLatency: TimeInterval?
    @Published private(set) var lastEngine: ASREngineKind?

    private let recorder = AudioRecorder()
    private var engine: BurmeseASRService?
    private var engineKind: ASREngineKind?
    private var transcribeTask: Task<Void, Never>?

    var isRecording: Bool {
        state == .recording
    }

    var isBusy: Bool {
        state == .requestingPermission || state == .transcribing
    }

    var statusText: String {
        switch state {
        case .idle:
            return "Ready"
        case .requestingPermission:
            return "Requesting microphone permission..."
        case .recording:
            return "Recording... tap Stop to transcribe"
        case .transcribing:
            return "Transcribing on device..."
        case .preview:
            return "Transcript ready — edit before sending"
        case .error(let message):
            return message
        }
    }

    func toggleRecording() {
        if state == .recording {
            stopRecording()
        } else if !isBusy {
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

        let kind = selectedEngine
        state = .transcribing
        let startedAt = Date()

        transcribeTask = Task { [weak self] in
            guard let self else { return }
            do {
                let service = self.service(for: kind)
                try await service.prepare()
                let rawText = try await service.transcribe(audioURL: audioURL)
                try Task.checkCancellation()

                let cleaned = TranscriptPostProcessor.clean(rawText)
                self.transcript = cleaned
                self.lastLatency = Date().timeIntervalSince(startedAt)
                self.lastEngine = kind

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

    private func service(for kind: ASREngineKind) -> BurmeseASRService {
        if let engine, engineKind == kind {
            return engine
        }
        let created: BurmeseASRService
        switch kind {
        case .appleSpeech:
            created = AppleSpeechEngine(localeIdentifier: "my-MM")
        case .whisperKit:
            created = WhisperKitEngine(modelName: "large-v3-v20240930_626MB")
        }
        engine = created
        engineKind = kind
        return created
    }
}
