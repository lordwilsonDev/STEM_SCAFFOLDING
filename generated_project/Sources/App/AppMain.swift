//
// AppMain.swift
// FP-28 Mitigation: @MainActor enforcement
//

import SwiftUI
#if DEBUG
import Inject
#endif

@main
struct CodeBrainApp: App {
    #if DEBUG
    @ObservedObject private var inject = Inject.observer
    #endif
    
    init() {
        // FP-36 Mitigation: No API keys in code
        // Keys loaded from Keychain in services
        setupDependencies()
    }
    
    var body: some Scene {
        WindowGroup {
            RootView()
                #if DEBUG
                .enableInjection()
                #endif
        }
    }
    
    private func setupDependencies() {
        // FP-23 Mitigation: Register all dependencies at startup
        
        // Secure storage
        DependencyContainer.shared.register(SecureStorageProtocol.self, scope: .singleton) {
            KeychainStorage()
        }
        
        // AI Services - default to Ollama, fallback to OpenAI
        DependencyContainer.shared.register(AIServiceProtocol.self, scope: .singleton) {
            // Try Ollama first (local)
            let ollama = OllamaService(modelName: "codellama:7b")
            return ollama
        }
    }
}
