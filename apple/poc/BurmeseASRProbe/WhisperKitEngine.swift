import Foundation

#if canImport(WhisperKit)
import WhisperKit
#endif

final class WhisperKitEngine: BurmeseASRService, @unchecked Sendable {
    let kind: ASREngineKind = .whisperKit

    private let modelName: String

    #if canImport(WhisperKit)
    private var pipe: WhisperKit?
    #endif

    init(modelName: String = "large-v3-v20240930_626MB") {
        self.modelName = modelName
    }

    func prepare() async throws {
        #if canImport(WhisperKit)
        if pipe == nil {
            let config = WhisperKitConfig(model: modelName)
            pipe = try await WhisperKit(config)
        }
        #else
        throw ASRError.whisperKitNotLinked
        #endif
    }

    func transcribe(audioURL: URL) async throws -> String {
        #if canImport(WhisperKit)
        try await prepare()
        guard let pipe else {
            throw ASRError.whisperKitNotLinked
        }

        let options = DecodingOptions(language: "my", task: .transcribe)
        let results = try await pipe.transcribe(
            audioPath: audioURL.path,
            decodeOptions: options
        )
        return results.map(\.text).joined(separator: " ")
        #else
        throw ASRError.whisperKitNotLinked
        #endif
    }

    func cancel() {
        #if canImport(WhisperKit)
        pipe?.clearState()
        #endif
    }
}
