//
// CodeBrainService.swift
// AI Integration with Security & Reliability
//

import Foundation

// FP-36 Mitigation: No hardcoded API keys
protocol CodeBrainServiceProtocol {
    func complete(prompt: String) async throws -> CodeResponse
}

struct CodeResponse {
    let code: String
    let explanation: String
    let metadata: ResponseMetadata
}

struct ResponseMetadata {
    let tokensUsed: Int
    let processingTime: TimeInterval
    let modelVersion: String
}

@MainActor
final class CodeBrainService: CodeBrainServiceProtocol {
    private let secureStorage: SecureStorageProtocol
    private let rateLimiter: RateLimiter
    private let contextManager: ContextManager
    
    // FP-39 Mitigation: Explicit timeout
    private let requestTimeout: TimeInterval = 30.0
    
    init(secureStorage: SecureStorageProtocol = KeychainStorage(),
         rateLimiter: RateLimiter = .shared,
         contextManager: ContextManager = .shared) {
        self.secureStorage = secureStorage
        self.rateLimiter = rateLimiter
        self.contextManager = contextManager
    }
    
    func complete(prompt: String) async throws -> CodeResponse {
        // FP-37 Mitigation: Rate limiting
        try await rateLimiter.checkLimit(for: "codebrain")
        
        // FP-38 Mitigation: Token counting
        let tokenCount = TokenCounter.estimate(text: prompt)
        guard tokenCount < 8000 else {  // Leave margin for response
            throw CodeBrainError.contextTooLarge(tokens: tokenCount)
        }
        
        // FP-36: Get API key from Keychain
        guard let apiKey = try? await secureStorage.retrieve(key: "openai_api_key") else {
            throw CodeBrainError.missingAPIKey
        }
        
        // FP-39 Mitigation: Timeout wrapper
        return try await withTimeout(requestTimeout) {
            try await performRequest(prompt: prompt, apiKey: apiKey)
        }
    }
    
    private func performRequest(prompt: String, apiKey: String) async throws -> CodeResponse {
        var request = URLRequest(url: URL(string: "https://api.openai.com/v1/chat/completions")!)
        request.httpMethod = "POST"
        request.setValue("Bearer \(apiKey)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        // FP-40 Mitigation: Request strict JSON response
        let payload: [String: Any] = [
            "model": "gpt-4",
            "messages": [
                ["role": "system", "content": "CRITICAL: Return ONLY valid JSON. No markdown. No code fences."],
                ["role": "user", "content": prompt]
            ],
            "response_format": ["type": "json_object"],
            "temperature": 0.7
        ]
        
        request.httpBody = try JSONSerialization.data(withJSONObject: payload)
        
        let (data, response) = try await URLSession.shared.data(for: request)
        
        guard let httpResponse = response as? HTTPURLResponse else {
            throw CodeBrainError.invalidResponse
        }
        
        // FP-37 Mitigation: Handle rate limits
        if httpResponse.statusCode == 429 {
            throw CodeBrainError.rateLimitExceeded
        }
        
        guard httpResponse.statusCode == 200 else {
            throw CodeBrainError.httpError(statusCode: httpResponse.statusCode)
        }
        
        // FP-40 Mitigation: Defensive parsing
        return try parseResponse(data)
    }
    
    private func parseResponse(_ data: Data) throws -> CodeResponse {
        // Try standard JSON parsing first
        if let response = try? JSONDecoder().decode(OpenAIResponse.self, from: data) {
            return response.toCodeResponse()
        }
        
        // FP-40 Mitigation: Fallback to text extraction
        guard let text = String(data: data, encoding: .utf8) else {
            throw CodeBrainError.invalidEncoding
        }
        
        // Extract JSON from markdown code fences
        let jsonPattern = #"```json\n(.+?)\n```"#
        if let regex = try? NSRegularExpression(pattern: jsonPattern, options: [.dotMatchesLineSeparators]),
           let match = regex.firstMatch(in: text, range: NSRange(text.startIndex..., in: text)),
           let range = Range(match.range(at: 1), in: text) {
            let extractedJSON = String(text[range])
            if let extractedData = extractedJSON.data(using: .utf8),
               let response = try? JSONDecoder().decode(OpenAIResponse.self, from: extractedData) {
                return response.toCodeResponse()
            }
        }
        
        throw CodeBrainError.parsingFailed(raw: text)
    }
}

// FP-37 Mitigation: Rate limiter
actor RateLimiter {
    static let shared = RateLimiter()
    
    private var requestCounts: [String: (count: Int, resetTime: Date)] = [:]
    private let maxRequestsPerMinute = 10
    
    func checkLimit(for key: String) async throws {
        let now = Date()
        
        if let existing = requestCounts[key] {
            if now < existing.resetTime {
                if existing.count >= maxRequestsPerMinute {
                    let waitTime = existing.resetTime.timeIntervalSince(now)
                    throw CodeBrainError.rateLimitExceeded
                }
                requestCounts[key] = (existing.count + 1, existing.resetTime)
            } else {
                // Reset window
                requestCounts[key] = (1, now.addingTimeInterval(60))
            }
        } else {
            requestCounts[key] = (1, now.addingTimeInterval(60))
        }
    }
}

// FP-38 Mitigation: Context manager
actor ContextManager {
    static let shared = ContextManager()
    
    // FP-42 Mitigation: Per-user context isolation
    private var userContexts: [String: [String]] = [:]
    
    func addToContext(userId: String, message: String) {
        if userContexts[userId] == nil {
            userContexts[userId] = []
        }
        userContexts[userId]?.append(message)
        
        // Prevent context explosion
        if let count = userContexts[userId]?.count, count > 10 {
            userContexts[userId]?.removeFirst()
        }
    }
    
    func getContext(userId: String) -> [String] {
        userContexts[userId] ?? []
    }
    
    func clearContext(userId: String) {
        userContexts[userId] = nil
    }
}

// FP-38 Mitigation: Token counter
struct TokenCounter {
    static func estimate(text: String) -> Int {
        // Rough estimation: ~4 chars per token
        return text.count / 4
    }
}

// FP-39 Mitigation: Timeout helper
func withTimeout<T>(_ timeout: TimeInterval, operation: @escaping () async throws -> T) async throws -> T {
    try await withThrowingTaskGroup(of: T.self) { group in
        group.addTask {
            try await operation()
        }
        
        group.addTask {
            try await Task.sleep(nanoseconds: UInt64(timeout * 1_000_000_000))
            throw CodeBrainError.timeout
        }
        
        guard let result = try await group.next() else {
            throw CodeBrainError.timeout
        }
        
        group.cancelAll()
        return result
    }
}

enum CodeBrainError: LocalizedError {
    case missingAPIKey
    case contextTooLarge(tokens: Int)
    case rateLimitExceeded
    case timeout
    case invalidResponse
    case httpError(statusCode: Int)
    case invalidEncoding
    case parsingFailed(raw: String)
    
    var errorDescription: String? {
        switch self {
        case .missingAPIKey:
            return "API key not configured. Please add to Keychain."
        case .contextTooLarge(let tokens):
            return "Context too large: \(tokens) tokens. Maximum is 8000."
        case .rateLimitExceeded:
            return "Rate limit exceeded. Please try again later."
        case .timeout:
            return "Request timed out after 30 seconds."
        case .invalidResponse:
            return "Invalid response from AI service."
        case .httpError(let code):
            return "HTTP error: \(code)"
        case .invalidEncoding:
            return "Invalid response encoding."
        case .parsingFailed(let raw):
            return "Failed to parse response: \(raw)"
        }
    }
}

// Response models
private struct OpenAIResponse: Codable {
    let choices: [Choice]
    
    struct Choice: Codable {
        let message: Message
    }
    
    struct Message: Codable {
        let content: String
    }
    
    func toCodeResponse() -> CodeResponse {
        // Parse content as JSON
        guard let data = choices.first?.message.content.data(using: .utf8),
              let parsed = try? JSONDecoder().decode(CodeContent.self, from: data) else {
            return CodeResponse(
                code: choices.first?.message.content ?? "",
                explanation: "Could not parse structured response",
                metadata: ResponseMetadata(tokensUsed: 0, processingTime: 0, modelVersion: "unknown")
            )
        }
        
        return CodeResponse(
            code: parsed.code,
            explanation: parsed.explanation,
            metadata: ResponseMetadata(tokensUsed: 0, processingTime: 0, modelVersion: "gpt-4")
        )
    }
}

private struct CodeContent: Codable {
    let code: String
    let explanation: String
}
