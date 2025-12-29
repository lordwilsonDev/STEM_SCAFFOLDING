//
// IntentJournal.swift
// MoIE Fortress - The Yang
//
// INTENT JOURNAL: Capture WHY, not just WHAT
//
// YIN: We execute code changes
// YANG: We remember the intent behind every change
//
// When you're debugging at 3 AM, you won't remember WHY you made that change.
// The Intent Journal remembers for you.
//
// ==============================================================================

import Foundation
import Combine

// MARK: - Intent Journal

/// Records the developer's intent behind code changes
/// Enables "why did I do this?" queries
final class IntentJournal: ObservableObject {
    static let shared = IntentJournal()
    
    // MARK: - Published State
    
    @Published private(set) var entries: [IntentEntry] = []
    @Published private(set) var currentSession: DevelopmentSession?
    
    // MARK: - Storage
    
    private let storageURL: URL
    private var autoSaveTimer: Timer?
    
    private init() {
        // Store in app support directory
        let appSupport = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        let fortressDir = appSupport.appendingPathComponent("MoIE-Fortress", isDirectory: true)
        
        try? FileManager.default.createDirectory(at: fortressDir, withIntermediateDirectories: true)
        
        storageURL = fortressDir.appendingPathComponent("intent_journal.json")
        
        loadEntries()
        startSession()
        setupAutoSave()
    }
    
    // MARK: - Session Management
    
    func startSession() {
        currentSession = DevelopmentSession(
            id: UUID(),
            startTime: Date(),
            goal: nil,
            entries: []
        )
    }
    
    func setSessionGoal(_ goal: String) {
        currentSession?.goal = goal
        
        record(
            intent: .sessionGoal,
            description: goal,
            context: nil
        )
    }
    
    func endSession(summary: String? = nil) {
        guard var session = currentSession else { return }
        
        session.endTime = Date()
        session.summary = summary
        
        // Log session to persistent storage
        persistSession(session)
        
        currentSession = nil
    }
    
    // MARK: - Recording Intents
    
    /// Record an intent before making a change
    func record(
        intent: IntentType,
        description: String,
        context: IntentContext?,
        file: String? = nil,
        line: Int? = nil
    ) {
        let entry = IntentEntry(
            id: UUID(),
            timestamp: Date(),
            sessionId: currentSession?.id,
            intent: intent,
            description: description,
            context: context,
            file: file,
            line: line
        )
        
        entries.append(entry)
        currentSession?.entries.append(entry.id)
        
        // Limit in-memory entries
        if entries.count > 500 {
            entries.removeFirst(100)
        }
    }
    
    /// Quick intent recording with natural language
    func log(_ message: String, file: String = #file, line: Int = #line) {
        let intent = classifyIntent(message)
        
        record(
            intent: intent,
            description: message,
            context: nil,
            file: file,
            line: line
        )
    }
    
    // MARK: - Intent Classification
    
    private func classifyIntent(_ message: String) -> IntentType {
        let lowercased = message.lowercased()
        
        if lowercased.contains("fix") || lowercased.contains("bug") {
            return .bugfix
        } else if lowercased.contains("refactor") || lowercased.contains("clean") {
            return .refactor
        } else if lowercased.contains("feature") || lowercased.contains("add") {
            return .feature
        } else if lowercased.contains("experiment") || lowercased.contains("try") {
            return .experiment
        } else if lowercased.contains("performance") || lowercased.contains("optim") {
            return .optimization
        } else {
            return .other
        }
    }
    
    // MARK: - Querying
    
    /// Find entries matching a query
    func search(_ query: String) -> [IntentEntry] {
        let lowercased = query.lowercased()
        
        return entries.filter { entry in
            entry.description.lowercased().contains(lowercased) ||
            entry.file?.lowercased().contains(lowercased) == true
        }
    }
    
    /// Find entries for a specific file
    func entriesForFile(_ path: String) -> [IntentEntry] {
        entries.filter { $0.file == path }
    }
    
    /// Find recent entries of a certain type
    func recentEntries(ofType type: IntentType, limit: Int = 10) -> [IntentEntry] {
        entries
            .filter { $0.intent == type }
            .suffix(limit)
            .reversed()
            .map { $0 }
    }
    
    /// Answer "why did I make this change?"
    func whyDidI(_ query: String) -> String {
        let matches = search(query)
        
        if matches.isEmpty {
            return "No recorded intent found for '\(query)'"
        }
        
        let recent = matches.suffix(5)
        let descriptions = recent.map { entry in
            let time = entry.timestamp.formatted(.dateTime.hour().minute())
            return "[\(time)] \(entry.intent.emoji) \(entry.description)"
        }
        
        return descriptions.joined(separator: "\n")
    }
    
    // MARK: - Persistence
    
    private func setupAutoSave() {
        autoSaveTimer = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in
            self?.saveEntries()
        }
    }
    
    private func saveEntries() {
        do {
            let data = try JSONEncoder().encode(entries)
            try data.write(to: storageURL)
        } catch {
            print("Failed to save intent journal: \(error)")
        }
    }
    
    private func loadEntries() {
        guard FileManager.default.fileExists(atPath: storageURL.path) else { return }
        
        do {
            let data = try Data(contentsOf: storageURL)
            entries = try JSONDecoder().decode([IntentEntry].self, from: data)
        } catch {
            print("Failed to load intent journal: \(error)")
        }
    }
    
    private func persistSession(_ session: DevelopmentSession) {
        // Would append to sessions log
    }
}

// MARK: - Data Types

enum IntentType: String, Codable {
    case bugfix
    case feature
    case refactor
    case experiment
    case optimization
    case documentation
    case test
    case sessionGoal
    case checkpoint
    case other
    
    var emoji: String {
        switch self {
        case .bugfix: return "🐛"
        case .feature: return "✨"
        case .refactor: return "🔧"
        case .experiment: return "🧪"
        case .optimization: return "⚡"
        case .documentation: return "📝"
        case .test: return "🧪"
        case .sessionGoal: return "🎯"
        case .checkpoint: return "📍"
        case .other: return "💭"
        }
    }
}

struct IntentEntry: Identifiable, Codable {
    let id: UUID
    let timestamp: Date
    let sessionId: UUID?
    let intent: IntentType
    let description: String
    let context: IntentContext?
    let file: String?
    let line: Int?
}

struct IntentContext: Codable {
    let beforeCode: String?
    let afterCode: String?
    let relatedFiles: [String]?
    let tags: [String]?
}

struct DevelopmentSession: Identifiable {
    let id: UUID
    let startTime: Date
    var endTime: Date?
    var goal: String?
    var summary: String?
    var entries: [UUID]
}

// MARK: - Convenience Extensions

extension IntentJournal {
    /// Log a bugfix intent
    func fixingBug(_ description: String) {
        record(intent: .bugfix, description: description, context: nil)
    }
    
    /// Log a feature intent
    func addingFeature(_ description: String) {
        record(intent: .feature, description: description, context: nil)
    }
    
    /// Log a refactor intent
    func refactoring(_ description: String) {
        record(intent: .refactor, description: description, context: nil)
    }
    
    /// Log an experiment
    func experimenting(_ description: String) {
        record(intent: .experiment, description: description, context: nil)
    }
    
    /// Create a checkpoint
    func checkpoint(_ description: String) {
        record(intent: .checkpoint, description: description, context: nil)
    }
}

// MARK: - SwiftUI Integration

import SwiftUI

/// Property wrapper for intent-aware state
@propertyWrapper
struct IntentTracked<Value> {
    private var value: Value
    private let intentDescription: String
    
    init(wrappedValue: Value, _ intent: String) {
        self.value = wrappedValue
        self.intentDescription = intent
    }
    
    var wrappedValue: Value {
        get { value }
        set {
            IntentJournal.shared.log("Changed \(intentDescription)")
            value = newValue
        }
    }
}
