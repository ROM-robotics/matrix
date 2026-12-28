import Foundation

final class OpenAITranscriptionEngine: BurmeseASRService, @unchecked Sendable {
    enum Provider {
        case openAI
        case openCode

        var model: ASRModel {
            switch self {
            case .openAI:
                return .openAITranscribe
            case .openCode:
                return .openCodeTranscribe
            }
        }

        var kind: ASREngineKind {
            switch self {
            case .openAI:
                return .openAI
            case .openCode:
                return .openCode
            }
        }

        var engineName: String {
            switch self {
            case .openAI:
                return "OpenAI"
            case .openCode:
                return "OpenCode"
            }
        }

        var endpoint: URL {
            switch self {
            case .openAI:
                return URL(string: "https://api.openai.com/v1/audio/transcriptions")!
            case .openCode:
                return URL(string: "https://opencode.ai/inference/openai/v1/audio/transcriptions")!
            }
        }

        var missingKeyError: ASRError {
            switch self {
            case .openAI:
                return .openAIAPIKeyMissing
            case .openCode:
                return .openCodeAPIKeyMissing
            }
        }

        func requestFailed(_ message: String) -> ASRError {
            switch self {
            case .openAI:
                return .openAIRequestFailed(message)
            case .openCode:
                return .openCodeRequestFailed(message)
            }
        }
    }

    private static let modelID = "gpt-transcribe"
    private static let languageCode = "my"
    private static let maxAudioBytes = 25 * 1024 * 1024

    let kind: ASREngineKind
    private(set) var lastComputeReport: ComputeReport?

    private let provider: Provider
    private let apiKeyOverride: String?

    init(provider: Provider, apiKey: String? = nil) {
        self.provider = provider
        self.apiKeyOverride = apiKey
        kind = provider.kind
    }

    private var apiKey: String {
        if let apiKeyOverride { return apiKeyOverride }
        return CloudKeyStore.load(for: provider.model)
    }

    func prepare() async throws {
        guard !apiKey.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw provider.missingKeyError
        }
    }

    func transcribe(audioURL: URL) async throws -> String {
        try await prepare()
        let key = apiKey.trimmingCharacters(in: .whitespacesAndNewlines)

        let audioData = try Data(contentsOf: audioURL)
        guard !audioData.isEmpty else { throw ASRError.emptyRecording }
        guard audioData.count <= Self.maxAudioBytes else {
            throw provider.requestFailed("Recording is larger than 25 MB; keep clips shorter.")
        }

        let boundary = "Boundary-\(UUID().uuidString)"
        let body = Self.multipartBody(boundary: boundary,
                                      audioData: audioData,
                                      filename: audioURL.lastPathComponent,
                                      model: Self.modelID,
                                      language: Self.languageCode)

        var request = URLRequest(url: provider.endpoint)
        request.httpMethod = "POST"
        request.timeoutInterval = 120
        request.setValue("Bearer \(key)", forHTTPHeaderField: "Authorization")
        request.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        request.httpBody = body

        let start = ComputeUsageMonitor.sample()
        let signpostID = ComputeUsageMonitor.signposter.makeSignpostID()
        let interval = ComputeUsageMonitor.signposter.beginInterval("OpenAITranscribe", id: signpostID, "model")
        defer { ComputeUsageMonitor.signposter.endInterval("OpenAITranscribe", interval) }

        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await URLSession.shared.data(for: request)
        } catch let error as URLError where error.code == .cancelled {
            throw CancellationError()
        }

        let end = ComputeUsageMonitor.sample()
        let report = ComputeReport(
            engine: provider.engineName,
            model: Self.modelID,
            modelSource: provider == .openAI ? "openai-api" : "opencode-console-api",
            computeUnits: provider == .openAI ? "OpenAI cloud audio transcription" : "OpenCode Console cloud inference",
            cpuPercent: ComputeUsageMonitor.cpuPercent(from: start, to: end),
            peakMemoryMB: end.memoryMB,
            wallSeconds: end.wall.timeIntervalSince(start.wall),
            encodingSeconds: nil,
            decodingSeconds: nil,
            fullPipelineSeconds: nil,
            realTimeFactor: nil,
            tokensPerSecond: nil
        )
        lastComputeReport = report
        ComputeUsageMonitor.log(report)

        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any]
        guard (200...299).contains(status) else {
            let message = json.flatMap(Self.errorMessage(from:)) ?? "HTTP \(status)"
            throw provider.requestFailed(message)
        }
        guard let json else {
            throw provider.requestFailed("invalid response from the transcription service")
        }
        guard let text = json["text"] as? String, !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw provider.requestFailed("no transcript text in response")
        }
        return text
    }

    func cancel() {
        // URLSession.data(for:) is cancelled when the enclosing Swift Task is cancelled.
    }

    private static func errorMessage(from json: [String: Any]) -> String? {
        if let error = json["error"] as? [String: Any],
           let message = error["message"] as? String {
            return message
        }
        if let message = json["message"] as? String {
            return message
        }
        return nil
    }

    private static func multipartBody(boundary: String,
                                      audioData: Data,
                                      filename: String,
                                      model: String,
                                      language: String) -> Data {
        var body = Data()
        func append(_ string: String) {
            body.append(Data(string.utf8))
        }

        append("--\(boundary)\r\n")
        append("Content-Disposition: form-data; name=\"model\"\r\n\r\n")
        append("\(model)\r\n")
        append("--\(boundary)\r\n")
        append("Content-Disposition: form-data; name=\"languages[]\"\r\n\r\n")
        append("\(language)\r\n")
        append("--\(boundary)\r\n")
        append("Content-Disposition: form-data; name=\"file\"; filename=\"\(filename)\"\r\n")
        append("Content-Type: audio/wav\r\n\r\n")
        body.append(audioData)
        append("\r\n--\(boundary)--\r\n")
        return body
    }
}
