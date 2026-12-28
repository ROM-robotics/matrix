import Foundation
import Speech

final class AppleSpeechEngine: BurmeseASRService, @unchecked Sendable {
    let kind: ASREngineKind = .appleSpeech
    private(set) var lastComputeReport: ComputeReport?

    private let localeIdentifier: String
    private var recognizer: SFSpeechRecognizer?
    private var task: SFSpeechRecognitionTask?
    private var cancelled = false
    private let stateLock = NSLock()

    init(localeIdentifier: String = "en-US") {
        self.localeIdentifier = localeIdentifier
    }

    func prepare() async throws {
        let status = await withCheckedContinuation { continuation in
            SFSpeechRecognizer.requestAuthorization { status in
                continuation.resume(returning: status)
            }
        }
        guard status == .authorized else {
            throw ASRError.speechPermissionDenied
        }

        guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: localeIdentifier)) else {
            throw ASRError.recognizerUnavailable
        }
        guard recognizer.isAvailable else {
            throw ASRError.recognizerUnavailable
        }
        guard recognizer.supportsOnDeviceRecognition else {
            throw ASRError.onDeviceRecognitionUnsupported
        }

        stateLock.lock()
        cancelled = false
        stateLock.unlock()
        self.recognizer = recognizer
    }

    func transcribe(audioURL: URL) async throws -> String {
        guard let recognizer else {
            throw ASRError.recognizerUnavailable
        }

        let start = ComputeUsageMonitor.sample()
        let signpostID = ComputeUsageMonitor.signposter.makeSignpostID()
        let interval = ComputeUsageMonitor.signposter.beginInterval("AppleSpeechTranscribe", id: signpostID, "engine")
        defer { ComputeUsageMonitor.signposter.endInterval("AppleSpeechTranscribe", interval) }

        let text: String = try await withCheckedThrowingContinuation { continuation in
            let request = SFSpeechURLRecognitionRequest(url: audioURL)
            request.requiresOnDeviceRecognition = true
            request.shouldReportPartialResults = false
            request.taskHint = .dictation
            request.addsPunctuation = true

            let resumeOnce = ResumeOnce(continuation)

            let recognitionTask = recognizer.recognitionTask(with: request) { result, error in
                if let error {
                    resumeOnce.resume(throwing: error)
                    return
                }
                guard let result else { return }
                if result.isFinal {
                    resumeOnce.resume(returning: result.bestTranscription.formattedString)
                }
            }

            stateLock.lock()
            task = recognitionTask
            let wasCancelled = cancelled
            stateLock.unlock()

            if wasCancelled {
                recognitionTask.cancel()
                resumeOnce.resume(throwing: ASRError.cancelled)
            }
        }

        let end = ComputeUsageMonitor.sample()
        let report = ComputeReport(
            engine: "Apple Speech",
            model: "en-US on-device",
            modelSource: "iOS Speech framework",
            computeUnits: "Apple on-device speech recognizer",
            cpuPercent: ComputeUsageMonitor.cpuPercent(from: start, to: end),
            peakMemoryMB: max(start.memoryMB, end.memoryMB),
            wallSeconds: end.wall.timeIntervalSince(start.wall),
            encodingSeconds: nil,
            decodingSeconds: nil,
            fullPipelineSeconds: nil,
            realTimeFactor: nil,
            tokensPerSecond: nil
        )
        lastComputeReport = report
        ComputeUsageMonitor.log(report)

        return text
    }

    func cancel() {
        stateLock.lock()
        cancelled = true
        let currentTask = task
        task = nil
        stateLock.unlock()
        currentTask?.cancel()
    }
}

private final class ResumeOnce: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    private let continuation: CheckedContinuation<String, Error>

    init(_ continuation: CheckedContinuation<String, Error>) {
        self.continuation = continuation
    }

    func resume(returning value: String) {
        lock.lock()
        defer { lock.unlock() }
        guard !finished else { return }
        finished = true
        continuation.resume(returning: value)
    }

    func resume(throwing error: Error) {
        lock.lock()
        defer { lock.unlock() }
        guard !finished else { return }
        finished = true
        continuation.resume(throwing: error)
    }
}
