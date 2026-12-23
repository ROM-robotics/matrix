import Foundation

enum ASREngineKind: String, CaseIterable, Identifiable {
    case appleSpeech = "Apple Speech"
    case whisperKit = "WhisperKit"

    var id: String { rawValue }
}

enum ASRError: LocalizedError, Equatable {
    case microphonePermissionDenied
    case speechPermissionDenied
    case recognizerUnavailable
    case onDeviceRecognitionUnsupported
    case emptyRecording
    case noTranscript
    case whisperKitNotLinked
    case cancelled
    case underlying(String)

    var errorDescription: String? {
        switch self {
        case .microphonePermissionDenied:
            return "Microphone permission denied. Enable it in Settings > Privacy & Security > Microphone."
        case .speechPermissionDenied:
            return "Speech recognition permission denied. Enable it in Settings > Privacy & Security > Speech Recognition."
        case .recognizerUnavailable:
            return "Burmese speech recognizer (my-MM) is not available on this device."
        case .onDeviceRecognitionUnsupported:
            return "On-device Burmese speech recognition is not supported on this device."
        case .emptyRecording:
            return "Recording is empty."
        case .noTranscript:
            return "No Burmese transcript was produced."
        case .whisperKitNotLinked:
            return "WhisperKit package is not linked. Add the WhisperKit Swift package to the app target."
        case .cancelled:
            return "Transcription cancelled."
        case .underlying(let message):
            return message
        }
    }
}

protocol BurmeseASRService: AnyObject, Sendable {
    var kind: ASREngineKind { get }
    func prepare() async throws
    func transcribe(audioURL: URL) async throws -> String
    func cancel()
}
