import Foundation
import Darwin
import os

struct ComputeReport {
    let engine: String
    let model: String
    let modelSource: String
    let computeUnits: String
    let cpuPercent: Double
    let peakMemoryMB: Double
    let wallSeconds: Double
    let encodingSeconds: Double?
    let decodingSeconds: Double?
    let fullPipelineSeconds: Double?
    let realTimeFactor: Double?
    let tokensPerSecond: Double?

    var logLines: [String] {
        var lines: [String] = [
            "[ASRCompute] engine=\(engine) model=\(model) source=\(modelSource)",
            "[ASRCompute] units=\(computeUnits)",
            String(format: "[ASRCompute] cpu=%.1f%% wall=%.2fs peakRAM=%.0f MB", cpuPercent, wallSeconds, peakMemoryMB)
        ]
        if let encodingSeconds, let decodingSeconds, let fullPipelineSeconds {
            lines.append(String(
                format: "[ASRCompute] stage: encode=%.3fs decode=%.3fs pipeline=%.3fs",
                encodingSeconds, decodingSeconds, fullPipelineSeconds
            ))
        }
        if let realTimeFactor, let tokensPerSecond {
            lines.append(String(
                format: "[ASRCompute] realTimeFactor=%.2f tokensPerSecond=%.1f",
                realTimeFactor, tokensPerSecond
            ))
        }
        lines.append("[ASRCompute] GPU/ANE percent is not exposed to iOS apps; use Xcode Instruments > Metal System Trace")
        return lines
    }
}

enum ComputeUsageMonitor {
    static let logger = Logger(
        subsystem: Bundle.main.bundleIdentifier ?? "BurmeseASRProbe",
        category: "ASRCompute"
    )
    static let signposter = OSSignposter(logger: logger)

    struct Sample {
        let cpuSeconds: Double
        let memoryMB: Double
        let wall: Date
    }

    static func sample() -> Sample {
        var usage = rusage()
        getrusage(RUSAGE_SELF, &usage)
        let user = Double(usage.ru_utime.tv_sec) + Double(usage.ru_utime.tv_usec) / 1_000_000
        let system = Double(usage.ru_stime.tv_sec) + Double(usage.ru_stime.tv_usec) / 1_000_000

        var info = mach_task_basic_info()
        var count = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size / MemoryLayout<integer_t>.size)
        let status = withUnsafeMutablePointer(to: &info) {
            $0.withMemoryRebound(to: integer_t.self, capacity: Int(count)) {
                task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), $0, &count)
            }
        }
        let memoryMB = status == KERN_SUCCESS ? Double(info.resident_size) / 1_048_576 : 0

        return Sample(cpuSeconds: user + system, memoryMB: memoryMB, wall: Date())
    }

    static func cpuPercent(from start: Sample, to end: Sample) -> Double {
        let wall = end.wall.timeIntervalSince(start.wall)
        guard wall > 0 else { return 0 }
        return max(0, (end.cpuSeconds - start.cpuSeconds) / wall * 100)
    }

    static func log(_ report: ComputeReport) {
        for line in report.logLines {
            logger.info("\(line, privacy: .public)")
        }
    }
}
