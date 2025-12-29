//
// MoIE_FortressApp.swift
// MoIE Fortress
//
// App Entry Point with Inject Hot Reload Integration
//

import SwiftUI

#if DEBUG
import Inject
#endif

@main
struct MoIE_FortressApp: App {
    
    #if DEBUG
    // Inject observer at the app level for global hot reload
    @ObserveInjection var inject
    #endif
    
    // App-wide state that survives all reloads
    @StateObject private var appStore = AppStore.shared
    
    init() {
        // Configure for M1 16GB optimization
        configureForLowMemory()
    }
    
    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(appStore)
                #if DEBUG
                .enableInjection()
                #endif
        }
        
        #if os(macOS)
        // macOS Menu Bar
        MenuBarExtra("MoIE", systemImage: "brain.head.profile") {
            MenuBarView()
        }
        #endif
    }
    
    /// Configure app for low memory environment
    private func configureForLowMemory() {
        // Reduce URLCache memory
        URLCache.shared.memoryCapacity = 10 * 1024 * 1024 // 10 MB
        
        // Reduce image cache
        #if os(iOS)
        // Disable expensive animations in low memory
        if ProcessInfo.processInfo.environment["CODEBRAIN_LOW_MEMORY_MODE"] == "1" {
            UIView.setAnimationsEnabled(false)
        }
        #endif
    }
}

// MARK: - Content View (Hollow Shell Host)

struct ContentView: View {
    @EnvironmentObject var appStore: AppStore
    
    #if DEBUG
    @ObserveInjection var inject
    #endif
    
    var body: some View {
        ContentView_Impl()
            .enableInjection()
    }
}

/// The actual content - this gets hot reloaded
struct ContentView_Impl: View {
    @EnvironmentObject var appStore: AppStore
    @State private var selectedTab = 0
    
    var body: some View {
        TabView(selection: $selectedTab) {
            // Tab 1: Main Dashboard
            DashboardView_Host()
                .tabItem {
                    Label("Dashboard", systemImage: "gauge")
                }
                .tag(0)
            
            // Tab 2: Feature Demos
            CounterView_Host()
                .tabItem {
                    Label("Counter", systemImage: "number")
                }
                .tag(1)
            
            // Tab 3: Settings
            SettingsView_Host()
                .tabItem {
                    Label("Settings", systemImage: "gear")
                }
                .tag(2)
            
            // Tab 4: Debug
            #if DEBUG
            DebugView_Host()
                .tabItem {
                    Label("Debug", systemImage: "ant")
                }
                .tag(3)
            #endif
        }
    }
}

// MARK: - Dashboard (Hot Reload Demo)

struct DashboardView_Host: View {
    @StateObject private var store = DashboardStore()
    
    #if DEBUG
    @ObserveInjection var inject
    #endif
    
    var body: some View {
        DashboardView_Impl(store: store)
            .enableInjection()
    }
}

final class DashboardStore: ObservableObject {
    @Published var memoryUsage: Double = 0
    @Published var cpuUsage: Double = 0
    @Published var isCodeBrainActive: Bool = false
    
    private var timer: Timer?
    
    init() {
        startMonitoring()
    }
    
    func startMonitoring() {
        timer = Timer.scheduledTimer(withTimeInterval: 2.0, repeats: true) { [weak self] _ in
            self?.updateMetrics()
        }
        updateMetrics()
    }
    
    private func updateMetrics() {
        // Simulate metrics (in real app, use proper system APIs)
        memoryUsage = Double.random(in: 50...90)
        cpuUsage = Double.random(in: 10...60)
        
        // Check if CodeBrain is running
        Task {
            let isActive = await checkCodeBrain()
            await MainActor.run {
                self.isCodeBrainActive = isActive
            }
        }
    }
    
    private func checkCodeBrain() async -> Bool {
        guard let url = URL(string: "http://127.0.0.1:8080/health") else { return false }
        
        do {
            let (_, response) = try await URLSession.shared.data(from: url)
            return (response as? HTTPURLResponse)?.statusCode == 200
        } catch {
            return false
        }
    }
}

struct DashboardView_Impl: View {
    @ObservedObject var store: DashboardStore
    
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    // Header
                    headerSection
                    
                    // Metrics Grid
                    metricsGrid
                    
                    // Quick Actions
                    quickActions
                    
                    // Hot Reload Demo
                    hotReloadDemo
                }
                .padding()
            }
            .navigationTitle("🏰 MoIE Fortress")
        }
    }
    
    private var headerSection: some View {
        VStack(spacing: 8) {
            HStack {
                Circle()
                    .fill(store.isCodeBrainActive ? Color.green : Color.red)
                    .frame(width: 12, height: 12)
                
                Text(store.isCodeBrainActive ? "CodeBrain Active" : "CodeBrain Offline")
                    .font(.subheadline)
                    .foregroundColor(.secondary)
            }
            
            Text("Edit this view and save to see hot reload!")
                .font(.caption)
                .foregroundColor(.orange)
        }
        .padding()
        .frame(maxWidth: .infinity)
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
    
    private var metricsGrid: some View {
        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 16) {
            MetricCard(
                title: "Memory",
                value: String(format: "%.0f%%", store.memoryUsage),
                icon: "memorychip",
                color: store.memoryUsage > 80 ? .red : .blue
            )
            
            MetricCard(
                title: "CPU",
                value: String(format: "%.0f%%", store.cpuUsage),
                icon: "cpu",
                color: store.cpuUsage > 70 ? .orange : .green
            )
        }
    }
    
    private var quickActions: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Quick Actions")
                .font(.headline)
            
            HStack(spacing: 12) {
                ActionButton(title: "Clear Cache", icon: "trash", color: .red) {
                    // Action
                }
                
                ActionButton(title: "Refresh", icon: "arrow.clockwise", color: .blue) {
                    store.startMonitoring()
                }
            }
        }
    }
    
    private var hotReloadDemo: some View {
        VStack(spacing: 12) {
            Text("🔥 Hot Reload Test Zone 🔥")
                .font(.headline)
            
            // EDIT THIS PART AND SAVE!
            // Try changing:
            // - Colors
            // - Text
            // - Layout
            
            Text("Change me and hit Cmd+S!")
                .font(.title2)
                .foregroundColor(.purple)
                .padding()
                .background(Color.purple.opacity(0.1))
                .cornerRadius(8)
            
            // Your state will survive the reload!
        }
        .padding()
        .frame(maxWidth: .infinity)
        .background(
            RoundedRectangle(cornerRadius: 12)
                .stroke(Color.orange, style: StrokeStyle(lineWidth: 2, dash: [5]))
        )
    }
}

// MARK: - Supporting Views

struct MetricCard: View {
    let title: String
    let value: String
    let icon: String
    let color: Color
    
    var body: some View {
        VStack(spacing: 8) {
            Image(systemName: icon)
                .font(.title)
                .foregroundColor(color)
            
            Text(value)
                .font(.title2)
                .fontWeight(.bold)
            
            Text(title)
                .font(.caption)
                .foregroundColor(.secondary)
        }
        .padding()
        .frame(maxWidth: .infinity)
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
}

struct ActionButton: View {
    let title: String
    let icon: String
    let color: Color
    let action: () -> Void
    
    var body: some View {
        Button(action: action) {
            Label(title, systemImage: icon)
                .frame(maxWidth: .infinity)
        }
        .buttonStyle(.bordered)
        .tint(color)
    }
}

// MARK: - Debug View

#if DEBUG
struct DebugView_Host: View {
    @StateObject private var store = DebugStore()
    
    @ObserveInjection var inject
    
    var body: some View {
        DebugView_Impl(store: store)
            .enableInjection()
    }
}

final class DebugStore: ObservableObject {
    @Published var logs: [String] = []
    @Published var injectStatus: String = "Unknown"
    
    func addLog(_ message: String) {
        logs.insert("[\(Date().formatted(.dateTime.hour().minute().second()))] \(message)", at: 0)
        if logs.count > 50 {
            logs.removeLast()
        }
    }
    
    func checkInjectStatus() {
        // Inject is working if we can observe changes
        injectStatus = "Active - Watching for changes"
        addLog("Inject status checked")
    }
}

struct DebugView_Impl: View {
    @ObservedObject var store: DebugStore
    
    var body: some View {
        NavigationStack {
            List {
                Section("Inject Status") {
                    LabeledContent("Status", value: store.injectStatus)
                    
                    Button("Check Status") {
                        store.checkInjectStatus()
                    }
                }
                
                Section("Logs") {
                    ForEach(store.logs, id: \.self) { log in
                        Text(log)
                            .font(.caption.monospaced())
                    }
                }
                
                Section("Memory") {
                    Button("Trigger Memory Warning") {
                        store.addLog("Memory warning sent")
                    }
                    
                    Button("Clear URLCache") {
                        URLCache.shared.removeAllCachedResponses()
                        store.addLog("URLCache cleared")
                    }
                }
            }
            .navigationTitle("Debug")
        }
        .onAppear {
            store.checkInjectStatus()
        }
    }
}
#endif

// MARK: - macOS Menu Bar

#if os(macOS)
struct MenuBarView: View {
    var body: some View {
        VStack {
            Text("MoIE Fortress")
                .font(.headline)
            
            Divider()
            
            Button("Open Dashboard") {
                // Focus main window
            }
            
            Button("Clear Memory") {
                // Run memory relief
            }
            
            Divider()
            
            Button("Quit") {
                NSApplication.shared.terminate(nil)
            }
        }
        .padding()
    }
}
#endif

// MARK: - Previews

#Preview("Dashboard") {
    DashboardView_Host()
        .environmentObject(AppStore.shared)
}

#Preview("Full App") {
    ContentView()
        .environmentObject(AppStore.shared)
}
