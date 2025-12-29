//
// AIServiceProtocol.swift
// Protocol for AI service implementations (Ollama, OpenAI, etc.)
//

import Foundation

protocol AIServiceProtocol {
    func sendMessage(_ message: String, conversationHistory: [ChatMessage]) async throws -> ChatMessage
    func streamMessage(_ message: String, conversationHistory: [ChatMessage]) async throws -> AsyncThrowingStream<String, Error>
    var modelName: String { get }
    var isAvailable: Bool { get async }
}

// Concrete implementation for Ollama (local model)
final class OllamaService: AIServiceProtocol {
    let modelName: String
    private let baseURL: String
    
    init(modelName: String = "codellama:7b", baseURL: String = "http://localhost:11434") {
        self.modelName = modelName
        self.baseURL = baseURL
    }
    
    var isAvailable: Bool {
        get async {
            // Check if Ollama is running
            guard let url = URL(string: "\(baseURL)/api/tags") else { return false }
            do {
                let (_, response) = try await URLSession.shared.data(from: url)
                return (response as? HTTPURLResponse)?.statusCode == 200
            } catch {
                return false
            }
        }
    }
    
    func sendMessage(_ message: String, conversationHistory: [ChatMessage]) async throws -> ChatMessage {
        let url = URL(string: "\(baseURL)/api/chat")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        // Build messages array from history
        var messages: [[String: String]] = conversationHistory.map { msg in
            ["role": msg.role.rawValue, "content": msg.content]
        }
        messages.append(["role": "user", "content": message])
        
        let payload: [String: Any] = [
            "model": modelName,
            "messages": messages,
            "stream": false
        ]
        
        request.httpBody = try JSONSerialization.data(withJSONObject: payload)
        
        let startTime = Date()
        let (data, response) = try await URLSession.shared.data(for: request)
        let processingTime = Date().timeIntervalSince(startTime)
        
        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw AIServiceError.requestFailed(statusCode: (response as? HTTPURLResponse)?.statusCode ?? -1)
        }
        
        let ollamaResponse = try JSONDecoder().decode(OllamaResponse.self, from: data)
        
        var metadata = MessageMetadata()
        metadata.modelUsed = modelName
        metadata.processingTime = processingTime
        
        return ChatMessage(
            role: .assistant,
            content: ollamaResponse.message.content,
            metadata: metadata
        )
    }
    
    func streamMessage(_ message: String, conversationHistory: [ChatMessage]) async throws -> AsyncThrowingStream<String, Error> {
        // Streaming implementation
        return AsyncThrowingStream { continuation in
            Task {
                let url = URL(string: "\(baseURL)/api/chat")!
                var request = URLRequest(url: url)
                request.httpMethod = "POST"
                request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                
                var messages: [[String: String]] = conversationHistory.map { msg in
                    ["role": msg.role.rawValue, "content": msg.content]
                }
                messages.append(["role": "user", "content": message])
                
                let payload: [String: Any] = [
                    "model": modelName,
                    "messages": messages,
                    "stream": true
                ]
                
                request.httpBody = try JSONSerialization.data(withJSONObject: payload)
                
                let (bytes, response) = try await URLSession.shared.bytes(for: request)
                
                guard let httpResponse = response as? HTTPURLResponse,
                      httpResponse.statusCode == 200 else {
                    continuation.finish(throwing: AIServiceError.requestFailed(statusCode: -1))
                    return
                }
                
                for try await line in bytes.lines {
                    if let data = line.data(using: .utf8),
                       let json = try? JSONDecoder().decode(OllamaStreamResponse.self, from: data) {
                        continuation.yield(json.message.content)
                        
                        if json.done {
                            continuation.finish()
                            return
                        }
                    }
                }
                
                continuation.finish()
            }
        }
    }
}

// OpenAI implementation (using the secure approach from CodeBrainService)
final class OpenAIService: AIServiceProtocol {
    let modelName: String
    private let secureStorage: SecureStorageProtocol
    
    init(modelName: String = "gpt-4", secureStorage: SecureStorageProtocol = KeychainStorage()) {
        self.modelName = modelName
        self.secureStorage = secureStorage
    }
    
    var isAvailable: Bool {
        get async {
            // Check if API key is configured
            return (try? await secureStorage.retrieve(key: "openai_api_key")) != nil
        }
    }
    
    func sendMessage(_ message: String, conversationHistory: [ChatMessage]) async throws -> ChatMessage {
        // FP-36: Get API key from Keychain
        guard let apiKey = try? await secureStorage.retrieve(key: "openai_api_key") else {
            throw AIServiceError.missingAPIKey
        }
        
        let url = URL(string: "https://api.openai.com/v1/chat/completions")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(apiKey)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        var messages: [[String: String]] = conversationHistory.map { msg in
            ["role": msg.role.rawValue, "content": msg.content]
        }
        messages.append(["role": "user", "content": message])
        
        let payload: [String: Any] = [
            "model": modelName,
            "messages": messages,
            "temperature": 0.7
        ]
        
        request.httpBody = try JSONSerialization.data(withJSONObject: payload)
        
        let startTime = Date()
        let (data, response) = try await URLSession.shared.data(for: request)
        let processingTime = Date().timeIntervalSince(startTime)
        
        guard let httpResponse = response as? HTTPURLResponse else {
            throw AIServiceError.invalidResponse
        }
        
        guard httpResponse.statusCode == 200 else {
            throw AIServiceError.requestFailed(statusCode: httpResponse.statusCode)
        }
        
        let openAIResponse = try JSONDecoder().decode(OpenAICompletionResponse.self, from: data)
        
        var metadata = MessageMetadata()
        metadata.modelUsed = modelName
        metadata.processingTime = processingTime
        metadata.tokensUsed = openAIResponse.usage?.total_tokens
        
        return ChatMessage(
            role: .assistant,
            content: openAIResponse.choices.first?.message.content ?? "",
            metadata: metadata
        )
    }
    
    func streamMessage(_ message: String, conversationHistory: [ChatMessage]) async throws -> AsyncThrowingStream<String, Error> {
        // Simplified non-streaming for now
        throw AIServiceError.streamingNotSupported
    }
}

// Response models
private struct OllamaResponse: Codable {
    let message: OllamaMessage
}

private struct OllamaMessage: Codable {
    let content: String
}

private struct OllamaStreamResponse: Codable {
    let message: OllamaMessage
    let done: Bool
}

private struct OpenAICompletionResponse: Codable {
    let choices: [OpenAIChoice]
    let usage: OpenAIUsage?
}

private struct OpenAIChoice: Codable {
    let message: OpenAIMessage
}

private struct OpenAIMessage: Codable {
    let content: String
}

private struct OpenAIUsage: Codable {
    let total_tokens: Int
}

enum AIServiceError: LocalizedError {
    case missingAPIKey
    case requestFailed(statusCode: Int)
    case invalidResponse
    case streamingNotSupported
    
    var errorDescription: String? {
        switch self {
        case .missingAPIKey:
            return "API key not configured. Please add to Keychain."
        case .requestFailed(let code):
            return "Request failed with status code: \(code)"
        case .invalidResponse:
            return "Invalid response from AI service"
        case .streamingNotSupported:
            return "Streaming not supported for this service"
        }
    }
}
