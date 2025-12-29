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
        DependencyContainer.shared.register(APIServiceProtocol.self, scope: .singleton) {
            SecureAPIService()
        }
        
        DependencyContainer.shared.register(CodeBrainServiceProtocol.self, scope: .singleton) {
            CodeBrainService()
        }
    }
}
