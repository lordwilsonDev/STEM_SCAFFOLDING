//
// Prophecy.swift
// MoIE Fortress - The Yang
//
// PROPHECY: Predictive System Health & Intent Capture
//
// YIN: We react to failures
// YANG: We predict and prevent them before they manifest
//
// ==============================================================================

import Foundation
import Combine
import os.log

// MARK: - The Oracle (Prediction Engine)

/// The Oracle predicts system failures before they occur
/// by analyzing patterns in resource usage over time
final class SystemOracle: ObservableObject {
    static let shared = SystemOracle()
    
    // MARK: - Published Predictions
    
    @Published private(set) var memoryPrediction: ResourcePrediction?
    @Published private(set) var compilationPrediction: CompilationPrediction?
    @Published private(set) var stateCorruptionRisk: Double = 0
    @Published private(set) var nextCrashProbability: Double = 0
    
    // MARK: - Historical Data
    
    private var memoryHistory: [MemorySample] = []
    private var compilationHistory: [CompilationEvent] = []
    private var injectionHistory: [InjectionEvent] = []
    private var stateSnapshots: [StateSnapshot] = []
    
    private let historyLimit = 1000
    private var cancellables = Set<AnyCancellable>()
    private let logger = Logger(subsystem: "com.sovereign.moie", category: "Oracle")
    
    private init() {
        startProphecy()
    }
    
    // MARK: - Prophecy Engine
    
    private func startProphecy() {
        // Sample memory every 5 seconds
        Timer.publish(every: 5, on: .main, in: .common)
            .autoconnect()
            .sink { [weak self] _ in
                self?.sampleMemory()
                self?.predictFutures()
            }
            .store(in: &cancellables)
    }
    
    private func sampleMemory() {
        let sample = MemorySample(
            timestamp: Date(),
            physicalMemory: ProcessInfo.processInfo.physicalMemory,
            usedMemory: getUsedMemory(),
            pressure: getMemoryPressure()
        )
        
        memoryHistory.append(sample)
        if memoryHistory.count > historyLimit {
            memoryHistory.removeFirst()
        }
    }
    
    private func predictFutures() {
        predictMemoryExhaustion()
        predictStateCorruption()
        calculateCrashProbability()
    }
    
    // MARK: - Memory Exhaustion Prediction
    
    private func predictMemoryExhaustion() {
        guard memoryHistory.count >= 10 else { return }
        
        let recentSamples = Array(memoryHistory.suffix(10))
        
        // Calculate memory consumption rate (bytes per second)
        let timeDelta = recentSamples.last!.timestamp.timeIntervalSince(recentSamples.first!.timestamp)
        let memoryDelta = Double(recentSamples.last!.usedMemory) - Double(recentSamples.first!.usedMemory)
        
        guard timeDelta > 0 else { return }
        
        let consumptionRate = memoryDelta / timeDelta
        
        // If memory is increasing, predict when we'll hit critical
        if consumptionRate > 0 {
            let availableMemory = Double(ProcessInfo.processInfo.physicalMemory) * 0.85 - Double(recentSamples.last!.usedMemory)
            let secondsUntilCritical = availableMemory / consumptionRate
            
            if secondsUntilCritical < 300 { // Less than 5 minutes
                memoryPrediction = ResourcePrediction(
                    resource: .memory,
                    currentLevel: Double(recentSamples.last!.usedMemory) / Double(ProcessInfo.processInfo.physicalMemory),
                    predictedCriticalTime: Date().addingTimeInterval(secondsUntilCritical),
                    consumptionRate: consumptionRate,
                    recommendation: generateMemoryRecommendation(secondsUntilCritical: secondsUntilCritical)
                )
                
                if secondsUntilCritical < 60 {
                    logger.warning("🔮 PROPHECY: Memory exhaustion in \(Int(secondsUntilCritical))s")
                    triggerPreventativeAction(.memoryRelief)
                }
            } else {
                memoryPrediction = nil
            }
        }
    }
    
    // MARK: - State Corruption Risk
    
    private func predictStateCorruption() {
        // Risk factors:
        // 1. Rapid injection rate (many reloads in short time)
        // 2. Deep navigation stack
        // 3. Multiple StateObjects active
        // 4. Memory pressure > 70%
        
        var risk = 0.0
        
        // Factor 1: Injection rate
        let recentInjections = injectionHistory.filter {
            $0.timestamp.timeIntervalSinceNow > -60
        }
        let injectionRate = Double(recentInjections.count) / 60.0
        risk += min(injectionRate * 0.1, 0.3) // Max 0.3 from this factor
        
        // Factor 2: Memory pressure
        if let lastMemory = memoryHistory.last {
            let pressureContribution = lastMemory.pressure * 0.4 // Max 0.4
            risk += pressureContribution
        }
        
        // Factor 3: Time since last clean build
        // (In real impl, track this)
        
        stateCorruptionRisk = min(risk, 1.0)
        
        if stateCorruptionRisk > 0.7 {
            logger.warning("🔮 PROPHECY: High state corruption risk (\(Int(stateCorruptionRisk * 100))%)")
        }
    }
    
    // MARK: - Crash Probability
    
    private func calculateCrashProbability() {
        var probability = 0.0
        
        // Memory factor
        if let prediction = memoryPrediction {
            let timeUntilCritical = prediction.predictedCriticalTime.timeIntervalSinceNow
            if timeUntilCritical < 60 {
                probability += 0.5
            } else if timeUntilCritical < 300 {
                probability += 0.2
            }
        }
        
        // State corruption factor
        probability += stateCorruptionRisk * 0.3
        
        // Historical crash pattern (would need persistence)
        
        nextCrashProbability = min(probability, 1.0)
    }
    
    // MARK: - Preventative Actions
    
    enum PreventativeAction {
        case memoryRelief
        case pauseCodeBrain
        case forceGC
        case snapshotState
    }
    
    private func triggerPreventativeAction(_ action: PreventativeAction) {
        switch action {
        case .memoryRelief:
            // Clear caches
            URLCache.shared.removeAllCachedResponses()
            logger.info("🛡️ Preventative: Cleared URL cache")
            
        case .pauseCodeBrain:
            // Signal to throttle AI
            NotificationCenter.default.post(
                name: .oracleSuggestsPauseAI,
                object: nil
            )
            
        case .forceGC:
            // Trigger garbage collection hints
            autoreleasepool { }
            
        case .snapshotState:
            // Capture state before potential corruption
            captureStateSnapshot()
        }
    }
    
    // MARK: - State Snapshots (Time Travel Prep)
    
    func captureStateSnapshot() {
        // This would serialize current app state
        let snapshot = StateSnapshot(
            timestamp: Date(),
            memoryUsage: memoryHistory.last?.usedMemory ?? 0,
            activeViewCount: 0, // Would track actual views
            navigationDepth: 0  // Would track nav stack
        )
        
        stateSnapshots.append(snapshot)
        if stateSnapshots.count > 100 {
            stateSnapshots.removeFirst()
        }
        
        logger.info("📸 State snapshot captured")
    }
    
    // MARK: - Public API
    
    func recordInjection() {
        injectionHistory.append(InjectionEvent(timestamp: Date()))
        if injectionHistory.count > historyLimit {
            injectionHistory.removeFirst()
        }
    }
    
    func recordCompilation(duration: TimeInterval, success: Bool) {
        compilationHistory.append(CompilationEvent(
            timestamp: Date(),
            duration: duration,
            success: success
        ))
    }
    
    // MARK: - Helpers
    
    private func getUsedMemory() -> UInt64 {
        var info = mach_task_basic_info()
        var count = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size)/4
        
        let result = withUnsafeMutablePointer(to: &info) {
            $0.withMemoryRebound(to: integer_t.self, capacity: 1) {
                task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), $0, &count)
            }
        }
        
        return result == KERN_SUCCESS ? info.resident_size : 0
    }
    
    private func getMemoryPressure() -> Double {
        // Simplified - would use actual pressure APIs
        let used = getUsedMemory()
        let total = ProcessInfo.processInfo.physicalMemory
        return Double(used) / Double(total)
    }
    
    private func generateMemoryRecommendation(secondsUntilCritical: Double) -> String {
        if secondsUntilCritical < 30 {
            return "CRITICAL: Run memory_relief.sh NOW"
        } else if secondsUntilCritical < 120 {
            return "Close browser tabs and Electron apps"
        } else {
            return "Consider closing unused applications"
        }
    }
}

// MARK: - Data Types

struct MemorySample {
    let timestamp: Date
    let physicalMemory: UInt64
    let usedMemory: UInt64
    let pressure: Double
}

struct CompilationEvent {
    let timestamp: Date
    let duration: TimeInterval
    let success: Bool
}

struct InjectionEvent {
    let timestamp: Date
}

struct StateSnapshot {
    let timestamp: Date
    let memoryUsage: UInt64
    let activeViewCount: Int
    let navigationDepth: Int
}

struct ResourcePrediction {
    enum ResourceType {
        case memory, cpu, disk, bandwidth
    }
    
    let resource: ResourceType
    let currentLevel: Double
    let predictedCriticalTime: Date
    let consumptionRate: Double
    let recommendation: String
}

struct CompilationPrediction {
    let estimatedDuration: TimeInterval
    let willSucceed: Bool
    let potentialIssues: [String]
}

// MARK: - Notifications

extension Notification.Name {
    static let oracleSuggestsPauseAI = Notification.Name("oracleSuggestsPauseAI")
    static let oraclePredictsCrash = Notification.Name("oraclePredictsCrash")
    static let oracleSuggestsSnapshot = Notification.Name("oracleSuggestsSnapshot")
}
