import Foundation

/// The four speech recognition options shown in the app.
enum ASRModel: String, CaseIterable, Identifiable {
    case appleSpeech
    case geminiTranscribe
    case openAITranscribe
    case openCodeTranscribe

    var id: String { rawValue }

    var title: String {
        switch self {
        case .appleSpeech:
            return "Apple Speech (EN) · on-device"
        case .geminiTranscribe:
            return "Gemini Transcribe 1 · cloud · free tier"
        case .openAITranscribe:
            return "OpenAI Transcribe · cloud · gpt-transcribe"
        case .openCodeTranscribe:
            return "OpenCode Transcribe · cloud · gpt-transcribe"
        }
    }

    var detail: String {
        switch self {
        case .appleSpeech:
            return "Apple on-device English recognizer (en-US). No model load; needs Speech Recognition permission and works offline once the asset is available."
        case .geminiTranscribe:
            return "Google Gemini Transcribe 1 (gemini-transcribe-1) via AI Studio free tier. Needs internet and your own API key; audio is sent to Google."
        case .openAITranscribe:
            return "OpenAI Audio Transcriptions API (gpt-transcribe). Needs internet and your own OpenAI API key; audio is sent to OpenAI."
        case .openCodeTranscribe:
            return "OpenCode Console inference gateway (gpt-transcribe). Needs internet and your own OpenCode API key; audio is sent to OpenCode."
        }
    }

    var isCloud: Bool {
        self != .appleSpeech
    }
}

enum ASREngineKind: String, CaseIterable, Identifiable {
    case appleSpeech = "Apple Speech"
    case gemini = "Gemini cloud"
    case openAI = "OpenAI cloud"
    case openCode = "OpenCode cloud"

    var id: String { rawValue }
}

enum ASRError: LocalizedError, Equatable {
    case microphonePermissionDenied
    case speechPermissionDenied
    case recognizerUnavailable
    case onDeviceRecognitionUnsupported
    case emptyRecording
    case noTranscript
    case geminiAPIKeyMissing
    case geminiRequestFailed(String)
    case openAIAPIKeyMissing
    case openAIRequestFailed(String)
    case openCodeAPIKeyMissing
    case openCodeRequestFailed(String)
    case cancelled
    case underlying(String)

    var errorDescription: String? {
        switch self {
        case .microphonePermissionDenied:
            return "Microphone permission denied. Enable it in Settings > Privacy & Security > Microphone."
        case .speechPermissionDenied:
            return "Speech recognition permission denied. Enable it in Settings > Privacy & Security > Speech Recognition."
        case .recognizerUnavailable:
            return "English on-device speech recognizer (en-US) is not available on this device."
        case .onDeviceRecognitionUnsupported:
            return "On-device English speech recognition is not supported on this device."
        case .emptyRecording:
            return "Recording is empty."
        case .noTranscript:
            return "No transcript was produced."
        case .geminiAPIKeyMissing:
            return "Gemini API key missing. Paste your free Google AI Studio API key in the Gemini card."
        case .geminiRequestFailed(let message):
            return "Gemini request failed: \(message)"
        case .openAIAPIKeyMissing:
            return "OpenAI API key missing. Paste your OpenAI API key in the OpenAI card."
        case .openAIRequestFailed(let message):
            return "OpenAI request failed: \(message)"
        case .openCodeAPIKeyMissing:
            return "OpenCode API key missing. Paste your OpenCode API key in the OpenCode card."
        case .openCodeRequestFailed(let message):
            return "OpenCode request failed: \(message)"
        case .cancelled:
            return "Transcription cancelled."
        case .underlying(let message):
            return message
        }
    }
}

protocol BurmeseASRService: AnyObject, Sendable {
    var kind: ASREngineKind { get }
    var lastComputeReport: ComputeReport? { get }
    func prepare() async throws
    func transcribe(audioURL: URL) async throws -> String
    func cancel()
}
