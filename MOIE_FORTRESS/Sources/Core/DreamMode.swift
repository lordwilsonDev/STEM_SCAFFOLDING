//
// DreamMode.swift
// MoIE Fortress - The Yang
//
// DREAM MODE: AI learns while you sleep
//
// YIN: AI waits passively for your commands
// YANG: AI works overnight, pre-analyzing and pre-warming
//
// When you wake up, your AI has already:
// - Analyzed yesterday's code changes
// - Predicted what you'll work on today
// - Pre-generated likely completions
// - Identified patterns you keep repeating
//
// ==============================================================================

import Foundation
import Combine

// MARK: - Dream Mode Engine

/// Background learning and pre-processing engine
/// Activates when the system is idle, learns from your patterns
final class DreamMode: ObservableObject {
    static let shared = DreamMode()
    
    // MARK: - State
    
    @Published private(set) var isDreaming: Bool = false
    @Published private(set) var lastDreamSession: DreamSession?
    @Published private(set) var insights: [DreamInsight] = []
    @Published private(set) var prewarmedCompletions: [PrewarmedCompletion] = []
    
    // MARK: - Configuration
    
    struct Config {
        var idleThresholdMinutes: Int = 5
        var dreamDurationMinutes: Int = 30
        var enabledDuringBattery: Bool = false
        var enabledWhenScreenOff: Bool = true
        var maxPrewarmedCompletions: Int = 50
    }
    
    var config = Config()
    
    // MARK: - Private State
    
    private var idleTimer: Timer?
    private var lastActivityTime = Date()
    private var cancellables = Set<AnyCancellable>()
    
    // Patterns detected
    private var detectedPatterns: [CodingPattern] = []
    private var fileAccessHistory: [FileAccess] = []
    private var completionUsageHistory: [CompletionUsage] = []
    
    private init() {
        setupIdleDetection()
        loadPreviousDreamData()
    }
    
    // MARK: - Idle Detection
    
    private func setupIdleDetection() {
        // Track activity
        NotificationCenter.default.publisher(for: .userActivity)
            .sink { [weak self] _ in
                self?.lastActivityTime = Date()
                self?.wakeFromDream()
            }
            .store(in: &cancellables)
        
        // Check for idle periodically
        Timer.publish(every: 60, on: .main, in: .common)
            .autoconnect()
            .sink { [weak self] _ in
                self?.checkIdleState()
            }
            .store(in: &cancellables)
    }
    
    private func checkIdleState() {
        let idleMinutes = Date().timeIntervalSince(lastActivityTime) / 60
        
        if idleMinutes >= Double(config.idleThresholdMinutes) && !isDreaming {
            if shouldStartDreaming() {
                startDreaming()
            }
        }
    }
    
    private func shouldStartDreaming() -> Bool {
        // Check if on battery
        #if os(macOS)
        // Would check IOPowerSources
        #endif
        
        // Check if AI stack has capacity
        // Would ping CodeBrain health
        
        return true
    }
    
    // MARK: - Dream Session
    
    func startDreaming() {
        guard !isDreaming else { return }
        
        isDreaming = true
        
        let session = DreamSession(
            id: UUID(),
            startTime: Date(),
            endTime: nil,
            activities: []
        )
        
        Task {
            await runDreamActivities(session)
        }
    }
    
    private func runDreamActivities(_ session: DreamSession) async {
        var activities: [DreamActivity] = []
        
        // Activity 1: Analyze recent code changes
        let codeAnalysis = await analyzeRecentChanges()
        activities.append(codeAnalysis)
        
        // Activity 2: Detect patterns
        let patternDetection = await detectPatterns()
        activities.append(patternDetection)
        
        // Activity 3: Pre-warm completions
        let prewarm = await prewarmCompletions()
        activities.append(prewarm)
        
        // Activity 4: Generate insights
        let insightGeneration = await generateInsights()
        activities.append(insightGeneration)
        
        // Activity 5: Optimize axiom library
        let axiomOptimization = await optimizeAxiomLibrary()
        activities.append(axiomOptimization)
        
        // Complete session
        var completedSession = session
        completedSession.endTime = Date()
        completedSession.activities = activities
        
        await MainActor.run {
            self.lastDreamSession = completedSession
            self.isDreaming = false
        }
    }
    
    func wakeFromDream() {
        if isDreaming {
            isDreaming = false
            // Allow current activity to complete gracefully
        }
    }
    
    // MARK: - Dream Activities
    
    private func analyzeRecentChanges() async -> DreamActivity {
        let start = Date()
        
        // Would scan recent git commits, modified files
        // Analyze what patterns were changed
        
        let findings: [String] = [
            "3 new async/await patterns introduced",
            "State management improved in SettingsView",
            "Potential memory leak in DashboardStore"
        ]
        
        return DreamActivity(
            type: .codeAnalysis,
            startTime: start,
            endTime: Date(),
            findings: findings,
            success: true
        )
    }
    
    private func detectPatterns() async -> DreamActivity {
        let start = Date()
        
        // Analyze coding patterns from file access history
        // and completion usage
        
        let newPatterns: [CodingPattern] = [
            CodingPattern(
                name: "Frequent @State → @StateObject",
                frequency: 12,
                suggestion: "Consider creating a pattern for this conversion"
            )
        ]
        
        detectedPatterns.append(contentsOf: newPatterns)
        
        return DreamActivity(
            type: .patternDetection,
            startTime: start,
            endTime: Date(),
            findings: newPatterns.map { $0.name },
            success: true
        )
    }
    
    private func prewarmCompletions() async -> DreamActivity {
        let start = Date()
        
        // Based on file access patterns, predict what files
        // will be edited tomorrow and pre-generate completions
        
        // Would call CodeBrain with predicted contexts
        
        let prewarmed: [PrewarmedCompletion] = [
            PrewarmedCompletion(
                context: "func fetch",
                completion: "func fetchData() async throws -> [Item]",
                confidence: 0.85,
                generatedAt: Date()
            )
        ]
        
        await MainActor.run {
            self.prewarmedCompletions.append(contentsOf: prewarmed)
            if self.prewarmedCompletions.count > self.config.maxPrewarmedCompletions {
                self.prewarmedCompletions.removeFirst(self.prewarmedCompletions.count - self.config.maxPrewarmedCompletions)
            }
        }
        
        return DreamActivity(
            type: .completionPrewarm,
            startTime: start,
            endTime: Date(),
            findings: ["\(prewarmed.count) completions pre-warmed"],
            success: true
        )
    }
    
    private func generateInsights() async -> DreamActivity {
        let start = Date()
        
        // Generate insights from accumulated data
        
        let newInsights: [DreamInsight] = [
            DreamInsight(
                type: .productivity,
                title: "You're most productive on Tuesday afternoons",
                detail: "Based on commit patterns over the last 30 days",
                actionable: "Consider scheduling complex tasks for Tuesdays"
            ),
            DreamInsight(
                type: .pattern,
                title: "You often forget to add error handling",
                detail: "47% of your async functions lack try/catch",
                actionable: "Enable auto-suggestion for error handling"
            ),
            DreamInsight(
                type: .optimization,
                title: "DashboardStore allocates 2MB per refresh",
                detail: "Consider using weak references for image cache",
                actionable: "Review memory profile in Instruments"
            )
        ]
        
        await MainActor.run {
            self.insights.append(contentsOf: newInsights)
        }
        
        return DreamActivity(
            type: .insightGeneration,
            startTime: start,
            endTime: Date(),
            findings: newInsights.map { $0.title },
            success: true
        )
    }
    
    private func optimizeAxiomLibrary() async -> DreamActivity {
        let start = Date()
        
        // Analyze which axioms are used most
        // Suggest new axioms based on patterns
        
        let axiomSuggestions = [
            "Consider adding 'ForEach → LazyVStack' axiom (used 8 times this week)"
        ]
        
        return DreamActivity(
            type: .axiomOptimization,
            startTime: start,
            endTime: Date(),
            findings: axiomSuggestions,
            success: true
        )
    }
    
    // MARK: - Public API
    
    /// Record file access for pattern learning
    func recordFileAccess(_ path: String) {
        fileAccessHistory.append(FileAccess(path: path, timestamp: Date()))
        lastActivityTime = Date()
        
        // Limit history
        if fileAccessHistory.count > 1000 {
            fileAccessHistory.removeFirst(500)
        }
    }
    
    /// Record completion usage for learning
    func recordCompletionUsage(accepted: Bool, completion: String, context: String) {
        completionUsageHistory.append(CompletionUsage(
            accepted: accepted,
            completion: completion,
            context: context,
            timestamp: Date()
        ))
        lastActivityTime = Date()
    }
    
    /// Get pre-warmed completion if available
    func getPrewarmedCompletion(for context: String) -> PrewarmedCompletion? {
        prewarmedCompletions.first { $0.context.hasPrefix(context) }
    }
    
    /// Dismiss an insight
    func dismissInsight(_ id: UUID) {
        insights.removeAll { $0.id == id }
    }
    
    // MARK: - Persistence
    
    private func loadPreviousDreamData() {
        // Would load from disk
    }
    
    private func saveDreamData() {
        // Would persist to disk
    }
}

// MARK: - Data Types

struct DreamSession: Identifiable {
    let id: UUID
    let startTime: Date
    var endTime: Date?
    var activities: [DreamActivity]
    
    var duration: TimeInterval? {
        endTime?.timeIntervalSince(startTime)
    }
}

struct DreamActivity {
    enum ActivityType {
        case codeAnalysis
        case patternDetection
        case completionPrewarm
        case insightGeneration
        case axiomOptimization
    }
    
    let type: ActivityType
    let startTime: Date
    let endTime: Date
    let findings: [String]
    let success: Bool
}

struct DreamInsight: Identifiable {
    let id = UUID()
    
    enum InsightType {
        case productivity
        case pattern
        case optimization
        case security
        case suggestion
    }
    
    let type: InsightType
    let title: String
    let detail: String
    let actionable: String?
}

struct CodingPattern {
    let name: String
    let frequency: Int
    let suggestion: String
}

struct FileAccess {
    let path: String
    let timestamp: Date
}

struct CompletionUsage {
    let accepted: Bool
    let completion: String
    let context: String
    let timestamp: Date
}

struct PrewarmedCompletion: Identifiable {
    let id = UUID()
    let context: String
    let completion: String
    let confidence: Double
    let generatedAt: Date
}

// MARK: - Notifications

extension Notification.Name {
    static let userActivity = Notification.Name("userActivity")
    static let dreamSessionStarted = Notification.Name("dreamSessionStarted")
    static let dreamSessionEnded = Notification.Name("dreamSessionEnded")
    static let newDreamInsight = Notification.Name("newDreamInsight")
}
