// ==============================================================================
// SOVEREIGN SENTINEL - App Entry Point
// ==============================================================================

import SwiftUI

@main
struct SovereignSentinelApp: App {
    var body: some Scene {
        WindowGroup {
            VisualDampingDashboard()
        }
        
        #if os(macOS)
        Settings {
            SettingsView()
        }
        
        MenuBarExtra("Sentinel", systemImage: "shield.lefthalf.filled") {
            MenuBarView()
        }
        .menuBarExtraStyle(.window)
        #endif
    }
}

// MARK: - macOS Menu Bar View

#if os(macOS)
struct MenuBarView: View {
    @StateObject private var client = GuardianClient()
    
    var body: some View {
        VStack(spacing: 12) {
            HStack {
                Circle()
                    .fill(client.isConnected ? Color.green : Color.red)
                    .frame(width: 8, height: 8)
                
                Text("Guardian \(client.isConnected ? "Active" : "Offline")")
                    .font(.headline)
                
                Spacer()
            }
            
            Divider()
            
            HStack {
                VStack(alignment: .leading) {
                    Text("Risk Level")
                        .font(.caption)
                        .foregroundColor(.secondary)
                    Text("\(Int(client.currentRisk * 100))%")
                        .font(.title2)
                        .fontWeight(.bold)
                }
                
                Spacer()
                
                VStack(alignment: .trailing) {
                    Text("Violations")
                        .font(.caption)
                        .foregroundColor(.secondary)
                    Text("\(client.violationCount)")
                        .font(.title2)
                        .fontWeight(.bold)
                        .foregroundColor(client.violationCount > 0 ? .orange : .green)
                }
            }
            
            Divider()
            
            Button("Open Dashboard") {
                // Open main window
            }
            
            Button("Quit") {
                NSApplication.shared.terminate(nil)
            }
        }
        .padding()
        .frame(width: 250)
    }
}

struct SettingsView: View {
    @AppStorage("guardianURL") var guardianURL = "http://localhost:8081"
    @AppStorage("codeBrainURL") var codeBrainURL = "http://localhost:8080"
    @AppStorage("scanMinutes") var scanMinutes = 5
    @AppStorage("autoScan") var autoScan = true
    
    var body: some View {
        Form {
            Section("Server Configuration") {
                TextField("Guardian URL", text: $guardianURL)
                TextField("CodeBrain URL", text: $codeBrainURL)
            }
            
            Section("Scanning") {
                Stepper("Scan files modified in last \(scanMinutes) min", value: $scanMinutes, in: 1...60)
                Toggle("Auto-scan on build", isOn: $autoScan)
            }
        }
        .padding()
        .frame(width: 400)
    }
}
#endif
