//
// ChatViewModel.swift
// FP-28 Mitigation: @MainActor enforced ViewModel
//

import SwiftUI
import Combine

@MainActor
final class ChatViewModel: ObservableObject {
    // Published state
    @Published var currentSession: ChatSession
    @Published var inputText: String = ""
    @Published var isProcessing: Bool = false
    @Published var errorMessage: String?
    @Published var modelStatus: String = "Checking..."
    @Published var mcpManager = MCPManager()
    
    // Dependencies (FP-23: Injected at startup)
    private var aiService: AIServiceProtocol
    private var cancellables = Set<AnyCancellable>()
    
    init(aiService: AIServiceProtocol? = nil) {
        self.currentSession = ChatSession()
        
        // Try to use injected service, or create default
        if let service = aiService {
            self.aiService = service
        } else {
            // Default to Ollama, will auto-switch to OpenAI if unavailable
            self.aiService = OllamaService()
        }
        
        // Check model availability
        Task {
            await checkModelStatus()
        }
    }
    
    func checkModelStatus() async {
        let available = await aiService.isAvailable
        
        if available {
            modelStatus = "✅ \(aiService.modelName) ready"
        } else {
            modelStatus = "⚠️ \(aiService.modelName) unavailable"
            
            // Try to fallback to OpenAI if Ollama unavailable
            if aiService is OllamaService {
                let openAI = OpenAIService()
                if await openAI.isAvailable {
                    aiService = openAI
                    modelStatus = "✅ \(openAI.modelName) ready (fallback)"
                } else {
                    modelStatus = "❌ No AI service available"
                }
            }
        }
    }
    
    func sendMessage() async {
        guard !inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        guard !isProcessing else { return }
        
        let userMessage = inputText
        inputText = "" // Clear immediately for better UX
        
        // FP-19: Hot reload transaction boundary
        #if DEBUG
        HotReloadManager.shared.beginTransaction("sendMessage")
        defer { HotReloadManager.shared.endTransaction("sendMessage") }
        #endif
        
        // Add user message
        let userChatMessage = ChatMessage(role: .user, content: userMessage)
        currentSession.addMessage(userChatMessage)
        
        isProcessing = true
        errorMessage = nil
        
        do {
            // Build conversation history with MCP tool documentation
            var history = currentSession.messages
            
            // Add system message with tool documentation
            let toolDocs = mcpManager.generateToolDocumentation()
            let systemMessage = ChatMessage(
                role: .system,
                content: """
                You are a helpful AI assistant with access to system tools.
                
                \(toolDocs)
                
                When you want to use a tool, include it in your response like this:
                <tool>tool_name</tool><args>{"param": "value"}</args>
                
                You can use multiple tools in one response. Always explain what you're doing.
                """
            )
            history.insert(systemMessage, at: 0)
            
            // FP-39: Timeout is handled in AIService implementation
            let response = try await aiService.sendMessage(
                userMessage,
                conversationHistory: history
            )
            
            // FP-28: Ensure we're on main actor (we are, but explicit check)
            currentSession.addMessage(response)
            
            // Check if AI requested tool usage
            let toolCalls = mcpManager.parseToolCalls(from: response.content)
            
            if !toolCalls.isEmpty {
                // Execute tools and add results
                for toolCall in toolCalls {
                    do {
                        let result = try await mcpManager.executeTool(
                            name: toolCall.name,
                            arguments: toolCall.arguments
                        )
                        
                        // Add tool result as assistant message
                        let resultMessage = ChatMessage(
                            role: .assistant,
                            content: "✅ Tool '\(toolCall.name)' executed:\n\(result.output ?? result.error ?? "No output")"
                        )
                        currentSession.addMessage(resultMessage)
                        
                    } catch let mcpError as MCPError {
                        let errorMessage = ChatMessage(
                            role: .assistant,
                            content: "❌ Tool '\(toolCall.name)' failed: \(mcpError.localizedDescription)"
                        )
                        currentSession.addMessage(errorMessage)
                    }
                }
            }
            
        } catch {
            // FP-44: Error handling doesn't block UI
            errorMessage = error.localizedDescription
            
            // Add error message to chat
            let errorMsg = ChatMessage(
                role: .assistant,
                content: "❌ Error: \(error.localizedDescription)"
            )
            currentSession.addMessage(errorMsg)
        }
        
        isProcessing = false
    }
    
    func clearChat() {
        currentSession = ChatSession()
        errorMessage = nil
    }
    
    func retryLastMessage() async {
        guard let lastUserMessage = currentSession.messages.last(where: { $0.role == .user }) else {
            return
        }
        
        inputText = lastUserMessage.content
        await sendMessage()
    }
    
    // FP-45 Mitigation: Weak self in Combine
    func setupAutoSave() {
        $currentSession
            .debounce(for: .seconds(2), scheduler: DispatchQueue.main)
            .sink { [weak self] session in
                self?.saveSession(session)
            }
            .store(in: &cancellables)
    }
    
    private func saveSession(_ session: ChatSession) {
        // Save to UserDefaults or file system
        if let encoded = try? JSONEncoder().encode(session) {
            UserDefaults.standard.set(encoded, forKey: "currentSession")
        }
    }
}
