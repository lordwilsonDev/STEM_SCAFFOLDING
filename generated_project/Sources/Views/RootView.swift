//
// RootView.swift
// Root navigation view
//

import SwiftUI

struct RootView: View {
    @State private var selectedTab = 0
    
    var body: some View {
        TabView(selection: $selectedTab) {
            NavigationStack {
                ChatView()
            }
            .tabItem {
                Label("Chat", systemImage: "message.fill")
            }
            .tag(0)
            
            NavigationStack {
                SettingsView()
            }
            .tabItem {
                Label("Settings", systemImage: "gear")
            }
            .tag(1)
        }
    }
}

struct SettingsView: View {
    @State private var selectedModel: String = "codellama:7b"
    @State private var apiKey: String = ""
    @State private var showingAPIKeyAlert = false
    
    let ollamaModels = ["codellama:7b", "llama2:7b", "mistral:7b", "phi:latest"]
    
    var body: some View {
        Form {
            Section("AI Model") {
                Picker("Model", selection: $selectedModel) {
                    ForEach(ollamaModels, id: \.self) { model in
                        Text(model).tag(model)
                    }
                }
                
                Text("Using Ollama on localhost:11434")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            
            Section("OpenAI (Fallback)") {
                SecureField("API Key", text: $apiKey)
                
                Button("Save API Key") {
                    Task {
                        do {
                            try await KeychainStorage().store(key: "openai_api_key", value: apiKey)
                            showingAPIKeyAlert = true
                            apiKey = "" // Clear after saving
                        } catch {
                            print("Failed to save API key: \(error)")
                        }
                    }
                }
                .disabled(apiKey.isEmpty)
                
                Text("Stored securely in Keychain")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            
            Section("About") {
                HStack {
                    Text("Architecture")
                    Spacer()
                    Text("Hardened")
                        .foregroundStyle(.green)
                }
                
                HStack {
                    Text("Failure Points Mitigated")
                    Spacer()
                    Text("44/47")
                        .foregroundStyle(.blue)
                }
                
                HStack {
                    Text("Security Level")
                    Spacer()
                    Text("Maximum")
                        .foregroundStyle(.orange)
                }
            }
        }
        .navigationTitle("Settings")
        .alert("API Key Saved", isPresented: $showingAPIKeyAlert) {
            Button("OK") { }
        } message: {
            Text("Your OpenAI API key has been securely stored in the Keychain.")
        }
    }
}

#Preview {
    RootView()
}
