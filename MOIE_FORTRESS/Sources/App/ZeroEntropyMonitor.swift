import SwiftUI
import Combine

// =============================================================================
// ZERO ENTROPY MENU BAR APP
// =============================================================================
// Real-time Entropy/Health status display for the MoIE Fortress
//
// Features:
// - Live memory pressure gauge
// - Model latency indicator
// - Governance state display
// - Quick actions (Hibernate, Recovery, Failover)
// =============================================================================

// MARK: - Models

struct EntropySnapshot: Codable {
    let timestamp: String
    let memoryPressure: Double
    let thermalPressure: String
    let modelLatency: Double
    let tokensPerSecond: Double
    let kvCacheSizeMb: Double
    let activeModel: String
    let governanceState: String
    
    enum CodingKeys: String, CodingKey {
        case timestamp
        case memoryPressure = "memory_pressure"
        case thermalPressure = "thermal_pressure"
        case modelLatency = "model_latency"
        case tokensPerSecond = "tokens_per_second"
        case kvCacheSizeMb = "kv_cache_size_mb"
        case activeModel = "active_model"
        case governanceState = "governance_state"
    }
}

enum GovernanceState: String, CaseIterable {
    case nominal = "nominal"
    case degraded = "degraded"
    case failover = "failover"
    case recovery = "recovery"
    case unknown = "unknown"
    
    var color: Color {
        switch self {
        case .nominal: return .green
        case .degraded: return .yellow
        case .failover: return .orange
        case .recovery: return .blue
        case .unknown: return .gray
        }
    }
    
    var icon: String {
        switch self {
        case .nominal: return "checkmark.circle.fill"
        case .degraded: return "exclamationmark.triangle.fill"
        case .failover: return "arrow.triangle.2.circlepath"
        case .recovery: return "arrow.clockwise"
        case .unknown: return "questionmark.circle"
        }
    }
    
    var displayName: String {
        switch self {
        case .nominal: return "Nominal"
        case .degraded: return "Degraded"
        case .failover: return "Failover"
        case .recovery: return "Recovery"
        case .unknown: return "Unknown"
        }
    }
}

// MARK: - View Model

@MainActor
class EntropyMonitor: ObservableObject {
    @Published var currentSnapshot: EntropySnapshot?
    @Published var isConnected: Bool = false
    @Published var state: GovernanceState = .unknown
    @Published var memoryPressure: Double = 0.0
    @Published var modelLatency: Double = 0.0
    @Published var activeModel: String = "None"
    
    private var timer: Timer?
    private let healthEndpoint = "http://localhost:8080/health"
    private let governanceEndpoint = "http://localhost:8080/governance"
    
    func startMonitoring() {
        // Poll every 2 seconds
        timer = Timer.scheduledTimer(withTimeInterval: 2.0, repeats: true) { [weak self] _ in
            Task { @MainActor in
                await self?.fetchEntropyStatus()
            }
        }
        
        // Initial fetch
        Task {
            await fetchEntropyStatus()
        }
    }
    
    func stopMonitoring() {
        timer?.invalidate()
        timer = nil
    }
    
    func fetchEntropyStatus() async {
        // Try to get governance status from the governance endpoint
        do {
            guard let url = URL(string: governanceEndpoint) else { return }
            let (data, response) = try await URLSession.shared.data(from: url)
            
            guard let httpResponse = response as? HTTPURLResponse,
                  httpResponse.statusCode == 200 else {
                await fetchFromHealthEndpoint()
                return
            }
            
            let snapshot = try JSONDecoder().decode(EntropySnapshot.self, from: data)
            updateFromSnapshot(snapshot)
            isConnected = true
            
        } catch {
            await fetchFromHealthEndpoint()
        }
    }
    
    private func fetchFromHealthEndpoint() async {
        do {
            guard let url = URL(string: healthEndpoint) else { return }
            let start = Date()
            let (_, response) = try await URLSession.shared.data(from: url)
            let latency = Date().timeIntervalSince(start)
            
            if let httpResponse = response as? HTTPURLResponse,
               httpResponse.statusCode == 200 {
                modelLatency = latency
                isConnected = true
                state = latency < 0.15 ? .nominal : .degraded
            } else {
                isConnected = false
                state = .unknown
            }
            
        } catch {
            isConnected = false
            state = .unknown
        }
        
        // Always try to get memory pressure from system
        updateMemoryPressure()
    }
    
    private func updateFromSnapshot(_ snapshot: EntropySnapshot) {
        currentSnapshot = snapshot
        memoryPressure = snapshot.memoryPressure
        modelLatency = snapshot.modelLatency
        activeModel = snapshot.activeModel
        state = GovernanceState(rawValue: snapshot.governanceState) ?? .unknown
    }
    
    private func updateMemoryPressure() {
        // Get memory pressure using vm_stat (simplified)
        let task = Process()
        task.launchPath = "/usr/bin/vm_stat"
        let pipe = Pipe()
        task.standardOutput = pipe
        
        do {
            try task.run()
            task.waitUntilExit()
            
            let data = pipe.fileHandleForReading.readDataToEndOfFile()
            if let output = String(data: data, encoding: .utf8) {
                parseVmStat(output)
            }
        } catch {
            // Fallback to ProcessInfo
            let info = ProcessInfo.processInfo
            let totalMemory = Double(info.physicalMemory)
            // Estimate used memory (not accurate but better than nothing)
            memoryPressure = 0.5 // Placeholder
        }
    }
    
    private func parseVmStat(_ output: String) {
        var stats: [String: Int] = [:]
        
        for line in output.split(separator: "\n") {
            let parts = line.split(separator: ":")
            if parts.count == 2 {
                let key = String(parts[0]).trimmingCharacters(in: .whitespaces)
                let valueStr = String(parts[1]).trimmingCharacters(in: .whitespaces).replacingOccurrences(of: ".", with: "")
                if let value = Int(valueStr) {
                    stats[key] = value
                }
            }
        }
        
        let pageSize = 16384 // M1 uses 16KB pages
        let active = Double(stats["Pages active"] ?? 0) * Double(pageSize)
        let wired = Double(stats["Pages wired down"] ?? 0) * Double(pageSize)
        let compressed = Double(stats["Pages occupied by compressor"] ?? 0) * Double(pageSize)
        
        let totalMemory = Double(ProcessInfo.processInfo.physicalMemory)
        let used = active + wired + compressed
        
        memoryPressure = used / totalMemory
    }
    
    // MARK: - Actions
    
    func triggerHibernation() {
        sendCommand("hibernate")
    }
    
    func triggerRecovery() {
        sendCommand("recover")
    }
    
    func triggerFailover() {
        sendCommand("failover")
    }
    
    private func sendCommand(_ action: String) {
        guard let url = URL(string: "http://localhost:8080/\(action)") else { return }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        
        URLSession.shared.dataTask(with: request) { _, _, error in
            if let error = error {
                print("Command failed: \(error)")
            }
        }.resume()
    }
}

// MARK: - Views

struct EntropyGaugeView: View {
    let value: Double
    let label: String
    let color: Color
    
    var body: some View {
        VStack(spacing: 4) {
            ZStack {
                Circle()
                    .stroke(Color.gray.opacity(0.3), lineWidth: 6)
                
                Circle()
                    .trim(from: 0, to: CGFloat(min(value, 1.0)))
                    .stroke(color, style: StrokeStyle(lineWidth: 6, lineCap: .round))
                    .rotationEffect(.degrees(-90))
                    .animation(.easeInOut(duration: 0.5), value: value)
                
                Text("\(Int(value * 100))%")
                    .font(.system(size: 14, weight: .bold, design: .monospaced))
            }
            .frame(width: 50, height: 50)
            
            Text(label)
                .font(.caption2)
                .foregroundColor(.secondary)
        }
    }
}

struct StateIndicatorView: View {
    let state: GovernanceState
    
    var body: some View {
        HStack(spacing: 6) {
            Image(systemName: state.icon)
                .foregroundColor(state.color)
            
            Text(state.displayName)
                .font(.system(size: 12, weight: .medium))
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 4)
        .background(state.color.opacity(0.2))
        .cornerRadius(8)
    }
}

struct EntropyMenuBarView: View {
    @StateObject private var monitor = EntropyMonitor()
    
    var body: some View {
        VStack(spacing: 12) {
            // Header
            HStack {
                Image(systemName: "brain.head.profile")
                    .font(.title2)
                    .foregroundColor(.purple)
                
                Text("Zero Entropy")
                    .font(.headline)
                
                Spacer()
                
                Circle()
                    .fill(monitor.isConnected ? Color.green : Color.red)
                    .frame(width: 8, height: 8)
            }
            .padding(.bottom, 4)
            
            Divider()
            
            // State
            StateIndicatorView(state: monitor.state)
            
            // Gauges
            HStack(spacing: 20) {
                EntropyGaugeView(
                    value: monitor.memoryPressure,
                    label: "Memory",
                    color: entropyColor(monitor.memoryPressure)
                )
                
                EntropyGaugeView(
                    value: min(monitor.modelLatency * 5, 1.0), // Normalize to 0-1 (200ms = 100%)
                    label: "Latency",
                    color: latencyColor(monitor.modelLatency)
                )
            }
            
            // Model Info
            VStack(spacing: 4) {
                Text("Active Model")
                    .font(.caption2)
                    .foregroundColor(.secondary)
                
                Text(formatModelName(monitor.activeModel))
                    .font(.system(size: 11, design: .monospaced))
                    .lineLimit(1)
            }
            .padding(.top, 4)
            
            Divider()
            
            // Actions
            HStack(spacing: 12) {
                Button(action: { monitor.triggerHibernation() }) {
                    Label("Hibernate", systemImage: "moon.fill")
                }
                .buttonStyle(.borderless)
                
                Button(action: { monitor.triggerRecovery() }) {
                    Label("Recover", systemImage: "arrow.up.circle")
                }
                .buttonStyle(.borderless)
                
                Button(action: { monitor.triggerFailover() }) {
                    Label("Failover", systemImage: "arrow.triangle.2.circlepath")
                }
                .buttonStyle(.borderless)
            }
            .font(.caption)
            
            Divider()
            
            // Quit
            Button("Quit Zero Entropy Monitor") {
                NSApplication.shared.terminate(nil)
            }
            .buttonStyle(.borderless)
            .font(.caption)
            .foregroundColor(.secondary)
        }
        .padding()
        .frame(width: 260)
        .onAppear {
            monitor.startMonitoring()
        }
        .onDisappear {
            monitor.stopMonitoring()
        }
    }
    
    private func entropyColor(_ value: Double) -> Color {
        if value < 0.7 { return .green }
        if value < 0.85 { return .yellow }
        return .red
    }
    
    private func latencyColor(_ latency: Double) -> Color {
        if latency < 0.05 { return .green }
        if latency < 0.15 { return .yellow }
        return .red
    }
    
    private func formatModelName(_ name: String) -> String {
        // Shorten model names for display
        if name.contains("7B") { return "Qwen2.5-7B" }
        if name.contains("1.5B") { return "Qwen2.5-1.5B" }
        if name.contains("0.5B") { return "Qwen2.5-0.5B" }
        return name.components(separatedBy: "/").last ?? name
    }
}

// MARK: - Menu Bar Icon View

struct MenuBarIconView: View {
    @ObservedObject var monitor: EntropyMonitor
    
    var body: some View {
        HStack(spacing: 4) {
            Image(systemName: monitor.state.icon)
                .foregroundColor(monitor.state.color)
            
            Text("\(Int(monitor.memoryPressure * 100))%")
                .font(.system(size: 10, weight: .medium, design: .monospaced))
        }
    }
}

// MARK: - App Entry Point

@main
struct ZeroEntropyMonitorApp: App {
    @StateObject private var monitor = EntropyMonitor()
    
    var body: some Scene {
        MenuBarExtra {
            EntropyMenuBarView()
        } label: {
            HStack(spacing: 4) {
                Image(systemName: monitor.state.icon)
                Text("\(Int(monitor.memoryPressure * 100))%")
                    .font(.system(size: 10, weight: .medium, design: .monospaced))
            }
        }
        .menuBarExtraStyle(.window)
    }
    
    init() {
        // Start monitoring on launch
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
            monitor.startMonitoring()
        }
    }
}
