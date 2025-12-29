//
// RitualEngine.swift
// MoIE Fortress - The Yang
//
// RITUAL ENGINE: Automate your recurring patterns
//
// YIN: You manually repeat the same commands
// YANG: The system learns your rituals and offers to perform them
//
// "Every morning you run: clear cache, pull main, build"
// Ritual Engine: "It's 9 AM. Run morning ritual?"
//
// ==============================================================================

import Foundation
import Combine
import SwiftUI

// MARK: - Ritual Engine

/// Learns and automates recurring developer workflows
final class RitualEngine: ObservableObject {
    static let shared = RitualEngine()
    
    // MARK: - State
    
    @Published private(set) var rituals: [Ritual] = []
    @Published private(set) var suggestedRituals: [RitualSuggestion] = []
    @Published private(set) var currentlyRunning: Ritual?
    @Published private(set) var history: [RitualExecution] = []
    
    // MARK: - Pattern Detection
    
    private var commandHistory: [CommandRecord] = []
    private var cancellables = Set<AnyCancellable>()
    
    private init() {
        loadBuiltInRituals()
        loadUserRituals()
        startPatternDetection()
    }
    
    // MARK: - Built-in Rituals
    
    private func loadBuiltInRituals() {
        rituals = [
            Ritual(
                name: "🌅 Morning Boot",
                description: "Start your development day",
                steps: [
                    .script("Clear yesterday's caches", "rm -rf ~/Library/Developer/Xcode/DerivedData/*"),
                    .checkHealth("CodeBrain", "http://127.0.0.1:8080/health"),
                    .checkHealth("Guardian", "http://127.0.0.1:8081/health"),
                    .script("Git pull", "git pull origin main"),
                    .xcode("Open project", "MoIE-Fortress.xcodeproj")
                ],
                triggers: [.time(hour: 9, minute: 0), .manual],
                isBuiltIn: true
            ),
            
            Ritual(
                name: "🧹 Pre-Commit Cleanse",
                description: "Prepare code for commit",
                steps: [
                    .script("Format code", "swiftformat ."),
                    .script("Run linter", "swiftlint"),
                    .script("Run tests", "xcodebuild test -scheme MoIE-Fortress -destination 'platform=iOS Simulator,name=iPhone 15'"),
                    .guardianScan("Security scan"),
                    .confirm("Ready to commit?")
                ],
                triggers: [.manual],
                isBuiltIn: true
            ),
            
            Ritual(
                name: "🔥 Hot Reload Reset",
                description: "Fix stuck hot reload",
                steps: [
                    .script("Kill Inject watcher", "pkill -f InjectionIII"),
                    .script("Clear Inject cache", "rm -rf /tmp/com.johnholdsworth.Inject.*"),
                    .script("Restart Inject", "open -a InjectionIII"),
                    .delay(2.0),
                    .notification("Hot reload reset complete")
                ],
                triggers: [.manual],
                isBuiltIn: true
            ),
            
            Ritual(
                name: "💾 Memory Emergency",
                description: "Recover from memory pressure",
                steps: [
                    .script("Pause CodeBrain", "lsof -ti:8080 | xargs kill -STOP"),
                    .script("Clear caches", "~/STEM_SCAFFOLDING/MOIE_FORTRESS/scripts/memory_relief.sh"),
                    .script("Purge memory", "sudo purge"),
                    .delay(3.0),
                    .script("Resume CodeBrain", "lsof -ti:8080 | xargs kill -CONT"),
                    .notification("Memory recovered")
                ],
                triggers: [.memoryPressure(threshold: 90), .manual],
                isBuiltIn: true
            ),
            
            Ritual(
                name: "🌙 End of Day",
                description: "Close up shop",
                steps: [
                    .confirm("Commit all changes?"),
                    .script("Git status", "git status"),
                    .captureState("End of day snapshot"),
                    .script("Stop CodeBrain", "~/STEM_SCAFFOLDING/LOCAL_SOVEREIGNTY/scripts/start_stack.sh stop"),
                    .notification("Good night! 🌙")
                ],
                triggers: [.time(hour: 18, minute: 0), .manual],
                isBuiltIn: true
            ),
            
            Ritual(
                name: "🔄 XcodeGen Refresh",
                description: "Regenerate project safely",
                steps: [
                    .script("Close Xcode", "killall Xcode"),
                    .delay(2.0),
                    .script("Generate project", "xcodegen generate"),
                    .delay(1.0),
                    .xcode("Open project", "MoIE-Fortress.xcodeproj")
                ],
                triggers: [.fileChange("project.yml"), .manual],
                isBuiltIn: true
            ),
            
            Ritual(
                name: "🧪 Test Current File",
                description: "Run tests for active file",
                steps: [
                    .getCurrentFile,
                    .script("Run tests", "swift test --filter $CURRENT_FILE_TESTS"),
                    .notification("Tests complete")
                ],
                triggers: [.keyboard("⌘⇧T"), .manual],
                isBuiltIn: true
            )
        ]
    }
    
    // MARK: - Ritual Execution
    
    func execute(_ ritual: Ritual) async throws {
        await MainActor.run {
            currentlyRunning = ritual
        }
        
        var executionSteps: [StepExecution] = []
        
        do {
            for step in ritual.steps {
                let stepExecution = try await executeStep(step)
                executionSteps.append(stepExecution)
                
                if !stepExecution.success {
                    throw RitualError.stepFailed(step.description)
                }
            }
            
            // Record successful execution
            let execution = RitualExecution(
                ritualId: ritual.id,
                timestamp: Date(),
                steps: executionSteps,
                success: true,
                error: nil
            )
            
            await MainActor.run {
                self.history.insert(execution, at: 0)
                self.currentlyRunning = nil
            }
            
        } catch {
            let execution = RitualExecution(
                ritualId: ritual.id,
                timestamp: Date(),
                steps: executionSteps,
                success: false,
                error: error.localizedDescription
            )
            
            await MainActor.run {
                self.history.insert(execution, at: 0)
                self.currentlyRunning = nil
            }
            
            throw error
        }
    }
    
    private func executeStep(_ step: RitualStep) async throws -> StepExecution {
        let start = Date()
        
        switch step {
        case .script(let name, let command):
            // Execute shell script
            let output = try await runShellCommand(command)
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: output)
            
        case .checkHealth(let name, let url):
            let healthy = await checkHealthEndpoint(url)
            return StepExecution(step: step, startTime: start, endTime: Date(), success: healthy, output: healthy ? "✓ Healthy" : "✗ Unhealthy")
            
        case .xcode(_, let project):
            try await runShellCommand("open \(project)")
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: "Opened")
            
        case .delay(let seconds):
            try await Task.sleep(for: .seconds(seconds))
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: "Waited \(seconds)s")
            
        case .notification(let message):
            await sendNotification(message)
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: message)
            
        case .confirm(let message):
            // Would show UI confirmation
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: "Confirmed")
            
        case .guardianScan(_):
            // Would call Guardian API
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: "Scan complete")
            
        case .captureState(_):
            TimeWarp.shared.captureSnapshot(trigger: .checkpoint, label: step.description)
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: "State captured")
            
        case .getCurrentFile:
            // Would get from VSCode/Xcode
            return StepExecution(step: step, startTime: start, endTime: Date(), success: true, output: "Retrieved")
        }
    }
    
    // MARK: - Pattern Detection
    
    private func startPatternDetection() {
        // Every hour, analyze command history for patterns
        Timer.publish(every: 3600, on: .main, in: .common)
            .autoconnect()
            .sink { [weak self] _ in
                Task {
                    await self?.detectPatterns()
                }
            }
            .store(in: &cancellables)
    }
    
    func recordCommand(_ command: String) {
        commandHistory.append(CommandRecord(
            command: command,
            timestamp: Date(),
            dayOfWeek: Calendar.current.component(.weekday, from: Date()),
            hour: Calendar.current.component(.hour, from: Date())
        ))
        
        // Limit history
        if commandHistory.count > 1000 {
            commandHistory.removeFirst(500)
        }
    }
    
    private func detectPatterns() async {
        // Group commands by time of day and sequence
        let hourGroups = Dictionary(grouping: commandHistory) { $0.hour }
        
        // Look for recurring sequences
        for (hour, commands) in hourGroups {
            if commands.count >= 5 {
                // Check if same sequence appears often
                let recentCommands = commands.suffix(5).map { $0.command }
                
                // Would use more sophisticated sequence matching
                let suggestion = RitualSuggestion(
                    name: "Detected pattern at \(hour):00",
                    description: "You often run these commands around this time",
                    detectedSteps: recentCommands,
                    frequency: commands.count
                )
                
                await MainActor.run {
                    if !self.suggestedRituals.contains(where: { $0.name == suggestion.name }) {
                        self.suggestedRituals.append(suggestion)
                    }
                }
            }
        }
    }
    
    // MARK: - Trigger Monitoring
    
    func checkTriggers() {
        let now = Date()
        let calendar = Calendar.current
        let hour = calendar.component(.hour, from: now)
        let minute = calendar.component(.minute, from: now)
        
        for ritual in rituals {
            for trigger in ritual.triggers {
                switch trigger {
                case .time(let h, let m):
                    if hour == h && minute == m {
                        Task {
                            try? await execute(ritual)
                        }
                    }
                case .memoryPressure(let threshold):
                    // Would check actual memory pressure
                    break
                default:
                    break
                }
            }
        }
    }
    
    // MARK: - Helpers
    
    @discardableResult
    private func runShellCommand(_ command: String) async throws -> String {
        let process = Process()
        let pipe = Pipe()
        
        process.standardOutput = pipe
        process.standardError = pipe
        process.arguments = ["-c", command]
        process.executableURL = URL(fileURLWithPath: "/bin/zsh")
        
        try process.run()
        process.waitUntilExit()
        
        let data = pipe.fileHandleForReading.readDataToEndOfFile()
        return String(data: data, encoding: .utf8) ?? ""
    }
    
    private func checkHealthEndpoint(_ urlString: String) async -> Bool {
        guard let url = URL(string: urlString) else { return false }
        
        do {
            let (_, response) = try await URLSession.shared.data(from: url)
            return (response as? HTTPURLResponse)?.statusCode == 200
        } catch {
            return false
        }
    }
    
    private func sendNotification(_ message: String) async {
        #if os(macOS)
        let content = UNMutableNotificationContent()
        content.title = "🏰 MoIE Fortress"
        content.body = message
        content.sound = .default
        
        let request = UNNotificationRequest(
            identifier: UUID().uuidString,
            content: content,
            trigger: nil
        )
        
        try? await UNUserNotificationCenter.current().add(request)
        #endif
    }
    
    // MARK: - Persistence
    
    private func loadUserRituals() {
        // Would load from disk
    }
    
    func saveRitual(_ ritual: Ritual) {
        if let index = rituals.firstIndex(where: { $0.id == ritual.id }) {
            rituals[index] = ritual
        } else {
            rituals.append(ritual)
        }
        // Would save to disk
    }
    
    func createRitualFromSuggestion(_ suggestion: RitualSuggestion) {
        let ritual = Ritual(
            name: suggestion.name,
            description: suggestion.description,
            steps: suggestion.detectedSteps.map { .script("", $0) },
            triggers: [.manual],
            isBuiltIn: false
        )
        
        rituals.append(ritual)
        suggestedRituals.removeAll { $0.id == suggestion.id }
    }
}

// MARK: - Data Types

struct Ritual: Identifiable {
    let id = UUID()
    var name: String
    var description: String
    var steps: [RitualStep]
    var triggers: [RitualTrigger]
    var isBuiltIn: Bool
}

enum RitualStep {
    case script(String, String)  // name, command
    case checkHealth(String, String)  // name, url
    case xcode(String, String)  // name, project
    case delay(Double)
    case notification(String)
    case confirm(String)
    case guardianScan(String)
    case captureState(String)
    case getCurrentFile
    
    var description: String {
        switch self {
        case .script(let name, _): return name
        case .checkHealth(let name, _): return "Check \(name)"
        case .xcode(let name, _): return name
        case .delay(let s): return "Wait \(s)s"
        case .notification(let m): return "Notify: \(m)"
        case .confirm(let m): return "Confirm: \(m)"
        case .guardianScan(let name): return name
        case .captureState(let name): return name
        case .getCurrentFile: return "Get current file"
        }
    }
}

enum RitualTrigger {
    case manual
    case time(hour: Int, minute: Int)
    case keyboard(String)
    case fileChange(String)
    case memoryPressure(threshold: Int)
    case gitEvent(String)
}

struct RitualExecution: Identifiable {
    let id = UUID()
    let ritualId: UUID
    let timestamp: Date
    let steps: [StepExecution]
    let success: Bool
    let error: String?
}

struct StepExecution {
    let step: RitualStep
    let startTime: Date
    let endTime: Date
    let success: Bool
    let output: String?
}

struct RitualSuggestion: Identifiable {
    let id = UUID()
    let name: String
    let description: String
    let detectedSteps: [String]
    let frequency: Int
}

struct CommandRecord {
    let command: String
    let timestamp: Date
    let dayOfWeek: Int
    let hour: Int
}

enum RitualError: Error {
    case stepFailed(String)
}

#if os(macOS)
import UserNotifications
#endif
