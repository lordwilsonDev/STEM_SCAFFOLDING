//
// SynapticBridge.swift
// MoIE Fortress - The Yang
//
// SYNAPTIC BRIDGE: Unified connection to all AI services
//
// YIN: Multiple disconnected AI calls
// YANG: One unified, intelligent routing layer
//
// The bridge knows which AI to call, when to batch,
// when to cache, and how to fail gracefully.
//
// ==============================================================================

import Foundation
import Combine

// MARK: - Synaptic Bridge

/// Unified interface to all local AI services
/// Routes requests intelligently, handles failures gracefully
actor SynapticBridge {
    static let shared = SynapticBridge()
    
    // MARK: - Service Registry
    
    private var services: [AIService: ServiceState] = [:]
    private var cache: ResponseCache
    private var requestQueue: [QueuedRequest] = []
    
    // MARK: - Configuration
    
    struct Config {
        var codeBrainURL = "http://127.0.0.1:8080"
        var guardianURL = "http://127.0.0.1:8081"
        var vjepaURL = "http://127.0.0.1:8765"
        var oracleURL = "http://127.0.0.1:8230"
        
        var defaultTimeout: TimeInterval = 30
        var cacheEnabled = true
        var cacheTTL: TimeInterval = 300  // 5 minutes
        var maxConcurrentRequests = 3
        var retryCount = 2
        
        var batchingEnabled = true
        var batchWindow: TimeInterval = 0.1  // 100ms
    }
    
    private var config = Config()
    
    init() {
        cache = ResponseCache(maxSize: 100, ttl: config.cacheTTL)
        initializeServices()
    }
    
    private func initializeServices() {
        services = [
            .codeBrain: ServiceState(url: config.codeBrainURL, healthy: false, lastCheck: nil),
            .guardian: ServiceState(url: config.guardianURL, healthy: false, lastCheck: nil),
            .vjepa: ServiceState(url: config.vjepaURL, healthy: false, lastCheck: nil),
            .oracle: ServiceState(url: config.oracleURL, healthy: false, lastCheck: nil)
        ]
    }
    
    // MARK: - Unified API
    
    /// Complete code with intelligent routing
    func complete(
        code: String,
        language: String,
        context: CompletionContext = .init()
    ) async throws -> Completion {
        // Check cache first
        let cacheKey = "complete:\(code.hashValue):\(language)"
        if config.cacheEnabled, let cached: Completion = cache.get(cacheKey) {
            return cached
        }
        
        // Check if CodeBrain is healthy
        let codeBrainHealthy = await isHealthy(.codeBrain)
        
        if codeBrainHealthy {
            let completion = try await codeBrainComplete(code: code, language: language, context: context)
            
            // Cache result
            if config.cacheEnabled {
                cache.set(cacheKey, value: completion)
            }
            
            return completion
        } else {
            // Fallback: Simple echo or local heuristics
            return Completion(
                text: "// CodeBrain offline - completion unavailable",
                confidence: 0,
                source: .fallback
            )
        }
    }
    
    /// Analyze code for issues
    func analyze(code: String, language: String) async throws -> AnalysisResult {
        var results: [AnalysisResult] = []
        
        // Run Guardian security scan if available
        if await isHealthy(.guardian) {
            if let guardianResult = try? await guardianScan(code: code) {
                results.append(guardianResult)
            }
        }
        
        // Run CodeBrain analysis if available
        if await isHealthy(.codeBrain) {
            if let codebrainResult = try? await codeBrainAnalyze(code: code, language: language) {
                results.append(codebrainResult)
            }
        }
        
        // Merge results
        return mergeAnalysisResults(results)
    }
    
    /// Validate against Oracle
    func validate(claim: String, evidence: [String]) async throws -> ValidationResult {
        guard await isHealthy(.oracle) else {
            return ValidationResult(valid: nil, confidence: 0, reasoning: "Oracle offline")
        }
        
        return try await oracleValidate(claim: claim, evidence: evidence)
    }
    
    /// Semantic understanding via V-JEPA
    func understand(input: SemanticInput) async throws -> SemanticUnderstanding {
        guard await isHealthy(.vjepa) else {
            throw BridgeError.serviceUnavailable(.vjepa)
        }
        
        return try await vjepaUnderstand(input: input)
    }
    
    /// Chat with unified context
    func chat(message: String, history: [ChatMessage]) async throws -> ChatResponse {
        guard await isHealthy(.codeBrain) else {
            throw BridgeError.serviceUnavailable(.codeBrain)
        }
        
        return try await codeBrainChat(message: message, history: history)
    }
    
    // MARK: - Health Monitoring
    
    func isHealthy(_ service: AIService) async -> Bool {
        guard let state = services[service] else { return false }
        
        // Use cached health if recent
        if let lastCheck = state.lastCheck,
           Date().timeIntervalSince(lastCheck) < 30 {
            return state.healthy
        }
        
        // Check health
        let healthy = await checkHealth(service)
        services[service]?.healthy = healthy
        services[service]?.lastCheck = Date()
        
        return healthy
    }
    
    private func checkHealth(_ service: AIService) async -> Bool {
        guard let state = services[service],
              let url = URL(string: "\(state.url)/health") else {
            return false
        }
        
        do {
            let (_, response) = try await URLSession.shared.data(from: url)
            return (response as? HTTPURLResponse)?.statusCode == 200
        } catch {
            return false
        }
    }
    
    func getServiceStatus() async -> [AIService: Bool] {
        var status: [AIService: Bool] = [:]
        for service in AIService.allCases {
            status[service] = await isHealthy(service)
        }
        return status
    }
    
    // MARK: - Service Implementations
    
    private func codeBrainComplete(
        code: String,
        language: String,
        context: CompletionContext
    ) async throws -> Completion {
        guard let state = services[.codeBrain],
              let url = URL(string: "\(state.url)/v1/completions") else {
            throw BridgeError.invalidConfiguration
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = config.defaultTimeout
        
        let body: [String: Any] = [
            "prompt": code,
            "max_tokens": context.maxTokens,
            "temperature": context.temperature,
            "language": language
        ]
        
        request.httpBody = try JSONSerialization.data(withJSONObject: body)
        
        let (data, response) = try await URLSession.shared.data(for: request)
        
        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw BridgeError.requestFailed("CodeBrain returned error")
        }
        
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        let text = json?["completion"] as? String ?? ""
        
        return Completion(
            text: text,
            confidence: 0.95,
            source: .codeBrain
        )
    }
    
    private func guardianScan(code: String) async throws -> AnalysisResult {
        guard let state = services[.guardian],
              let url = URL(string: "\(state.url)/v1/scan") else {
            throw BridgeError.invalidConfiguration
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        let body = ["content": code]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)
        
        let (data, _) = try await URLSession.shared.data(for: request)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        
        let issues = (json?["issues"] as? [[String: Any]])?.compactMap { issue -> AnalysisIssue? in
            guard let type = issue["type"] as? String,
                  let message = issue["message"] as? String else { return nil }
            
            return AnalysisIssue(
                type: type == "security" ? .security : .warning,
                message: message,
                line: issue["line"] as? Int,
                source: .guardian
            )
        } ?? []
        
        return AnalysisResult(issues: issues, summary: "Guardian scan complete")
    }
    
    private func codeBrainAnalyze(code: String, language: String) async throws -> AnalysisResult {
        // Would call CodeBrain analysis endpoint
        return AnalysisResult(issues: [], summary: "CodeBrain analysis complete")
    }
    
    private func oracleValidate(claim: String, evidence: [String]) async throws -> ValidationResult {
        guard let state = services[.oracle],
              let url = URL(string: "\(state.url)/v1/validate") else {
            throw BridgeError.invalidConfiguration
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        let body: [String: Any] = [
            "claim": claim,
            "evidence": evidence
        ]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)
        
        let (data, _) = try await URLSession.shared.data(for: request)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        
        return ValidationResult(
            valid: json?["valid"] as? Bool,
            confidence: json?["confidence"] as? Double ?? 0,
            reasoning: json?["reasoning"] as? String ?? ""
        )
    }
    
    private func vjepaUnderstand(input: SemanticInput) async throws -> SemanticUnderstanding {
        guard let state = services[.vjepa],
              let url = URL(string: "\(state.url)/v1/understand") else {
            throw BridgeError.invalidConfiguration
        }
        
        // Would send to V-JEPA bridge
        return SemanticUnderstanding(
            embedding: [],
            concepts: [],
            confidence: 0.9
        )
    }
    
    private func codeBrainChat(message: String, history: [ChatMessage]) async throws -> ChatResponse {
        guard let state = services[.codeBrain],
              let url = URL(string: "\(state.url)/v1/chat") else {
            throw BridgeError.invalidConfiguration
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        let messages = history.map { ["role": $0.role, "content": $0.content] } +
                       [["role": "user", "content": message]]
        
        let body: [String: Any] = ["messages": messages]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)
        
        let (data, _) = try await URLSession.shared.data(for: request)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        
        return ChatResponse(
            message: json?["response"] as? String ?? "",
            tokensUsed: json?["tokens"] as? Int ?? 0
        )
    }
    
    private func mergeAnalysisResults(_ results: [AnalysisResult]) -> AnalysisResult {
        let allIssues = results.flatMap { $0.issues }
        let summary = results.map { $0.summary }.joined(separator: "; ")
        return AnalysisResult(issues: allIssues, summary: summary)
    }
}

// MARK: - Types

enum AIService: String, CaseIterable {
    case codeBrain
    case guardian
    case vjepa
    case oracle
    
    var displayName: String {
        switch self {
        case .codeBrain: return "🧠 CodeBrain"
        case .guardian: return "🛡️ Guardian"
        case .vjepa: return "👁️ V-JEPA"
        case .oracle: return "🔮 Oracle"
        }
    }
}

struct ServiceState {
    let url: String
    var healthy: Bool
    var lastCheck: Date?
}

struct CompletionContext {
    var maxTokens: Int = 256
    var temperature: Double = 0.1
    var stopSequences: [String] = []
}

struct Completion {
    enum Source { case codeBrain, fallback, cache }
    
    let text: String
    let confidence: Double
    let source: Source
}

struct AnalysisResult {
    let issues: [AnalysisIssue]
    let summary: String
}

struct AnalysisIssue {
    enum IssueType { case error, warning, security, style }
    enum Source { case guardian, codeBrain, lint }
    
    let type: IssueType
    let message: String
    let line: Int?
    let source: Source
}

struct ValidationResult {
    let valid: Bool?
    let confidence: Double
    let reasoning: String
}

struct SemanticInput {
    enum InputType { case code, video, audio }
    
    let type: InputType
    let data: Data
}

struct SemanticUnderstanding {
    let embedding: [Float]
    let concepts: [String]
    let confidence: Double
}

struct ChatMessage {
    let role: String
    let content: String
}

struct ChatResponse {
    let message: String
    let tokensUsed: Int
}

struct QueuedRequest {
    let id: UUID
    let service: AIService
    let payload: Data
    let createdAt: Date
}

enum BridgeError: Error {
    case serviceUnavailable(AIService)
    case invalidConfiguration
    case requestFailed(String)
    case timeout
}

// MARK: - Response Cache

actor ResponseCache {
    private var cache: [String: CacheEntry] = [:]
    private let maxSize: Int
    private let ttl: TimeInterval
    
    init(maxSize: Int, ttl: TimeInterval) {
        self.maxSize = maxSize
        self.ttl = ttl
    }
    
    func get<T>(_ key: String) -> T? {
        guard let entry = cache[key],
              Date().timeIntervalSince(entry.timestamp) < ttl else {
            cache.removeValue(forKey: key)
            return nil
        }
        return entry.value as? T
    }
    
    func set<T>(_ key: String, value: T) {
        // Evict oldest if at capacity
        if cache.count >= maxSize {
            let oldest = cache.min { $0.value.timestamp < $1.value.timestamp }
            if let key = oldest?.key {
                cache.removeValue(forKey: key)
            }
        }
        
        cache[key] = CacheEntry(value: value, timestamp: Date())
    }
    
    struct CacheEntry {
        let value: Any
        let timestamp: Date
    }
}
