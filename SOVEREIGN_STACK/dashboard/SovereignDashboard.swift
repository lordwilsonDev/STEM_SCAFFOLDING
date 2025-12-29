//
// SovereignDashboard.swift
// LSSI - Live System Status Interface
//
// Liquid Glass + 120Hz + Thermal-Aware Rendering
//
// ==============================================================================

import SwiftUI
import Combine

#if os(macOS)
import AppKit
#endif

// MARK: - Worker Status

enum WorkerHealth: String, Codable {
    case healthy = "healthy"
    case warning = "warning"
    case critical = "critical"
    case offline = "offline"
    
    var color: Color {
        switch self {
        case .healthy: return .green
        case .warning: return .orange
        case .critical: return .red
        case .offline: return .gray
        }
    }
    
    var glowIntensity: Double {
        switch self {
        case .healthy: return 0.0
        case .warning: return 0.5
        case .critical: return 1.0
        case .offline: return 0.0
        }
    }
}

struct WorkerStatus: Identifiable, Codable {
    let id: String
    let type: WorkerType
    var health: WorkerHealth
    var memoryMB: Double
    var cpuPercent: Double
    var tasksCompleted: Int
    var lastHeartbeat: Date
    
    enum WorkerType: String, Codable {
        case bitnet = "bitnet"
        case reasoning = "reasoning"
        case synthesis = "synthesis"
        case validation = "validation"
    }
}

// MARK: - System Metrics

struct SystemMetrics: Codable {
    var thermalLevel: Int
    var memoryPressure: Double
    var cpuUsage: Double
    var activeWorkers: Int
    var totalWorkers: Int
    var inferenceRateTokens: Double
    var buildStatus: BuildStatus
    
    enum BuildStatus: String, Codable {
        case idle = "idle"
        case building = "building"
        case success = "success"
        case failed = "failed"
    }
}

// MARK: - Dashboard ViewModel

@MainActor
final class SovereignDashboardViewModel: ObservableObject {
    @Published var workers: [WorkerStatus] = []
    @Published var metrics = SystemMetrics(
        thermalLevel: 0,
        memoryPressure: 30,
        cpuUsage: 25,
        activeWorkers: 0,
        totalWorkers: 100,
        inferenceRateTokens: 0,
        buildStatus: .idle
    )
    @Published var refreshRate: Int = 120
    @Published var isConnected = false
    
    private var refreshTimer: Timer?
    private var thermalDegradation: [Int: Int] = [0: 120, 1: 90, 2: 60, 3: 30]
    
    init() {
        // Generate mock workers
        generateMockWorkers()
        startRefreshLoop()
    }
    
    private func generateMockWorkers() {
        let types: [WorkerStatus.WorkerType] = [.bitnet, .reasoning, .synthesis, .validation]
        
        workers = (0..<100).map { i in
            WorkerStatus(
                id: "worker_\(i)",
                type: types[i % types.count],
                health: .healthy,
                memoryMB: Double.random(in: 50...200),
                cpuPercent: Double.random(in: 5...50),
                tasksCompleted: Int.random(in: 0...1000),
                lastHeartbeat: Date()
            )
        }
    }
    
    private func startRefreshLoop() {
        updateRefreshRate()
    }
    
    private func updateRefreshRate() {
        refreshTimer?.invalidate()
        
        let rate = thermalDegradation[metrics.thermalLevel] ?? 60
        refreshRate = rate
        
        let interval = 1.0 / Double(rate)
        refreshTimer = Timer.scheduledTimer(withTimeInterval: interval, repeats: true) { [weak self] _ in
            Task { @MainActor in
                self?.updateMetrics()
            }
        }
    }
    
    private func updateMetrics() {
        // Simulate thermal changes
        if Int.random(in: 0..<100) < 5 {
            metrics.thermalLevel = min(3, max(0, metrics.thermalLevel + Int.random(in: -1...1)))
            updateRefreshRate()
        }
        
        // Simulate worker health changes
        for i in workers.indices {
            if Int.random(in: 0..<100) < 2 {
                let health: [WorkerHealth] = [.healthy, .healthy, .healthy, .warning, .critical]
                workers[i].health = health.randomElement()!
            }
            workers[i].cpuPercent = Double.random(in: 5...50)
            workers[i].memoryMB = Double.random(in: 50...200)
        }
        
        // Update aggregate metrics
        metrics.activeWorkers = workers.filter { $0.health != .offline }.count
        metrics.memoryPressure = Double.random(in: 25...75)
        metrics.cpuUsage = Double.random(in: 20...80)
        metrics.inferenceRateTokens = Double.random(in: 30...60)
    }
}

// MARK: - Liquid Glass Effect

struct LiquidGlassBackground: View {
    let health: WorkerHealth
    
    var body: some View {
        ZStack {
            // Base glass
            RoundedRectangle(cornerRadius: 12)
                .fill(.ultraThinMaterial)
            
            // Health glow
            if health.glowIntensity > 0 {
                RoundedRectangle(cornerRadius: 12)
                    .stroke(health.color, lineWidth: 2)
                    .blur(radius: 4 * health.glowIntensity)
                    .opacity(health.glowIntensity)
                
                RoundedRectangle(cornerRadius: 12)
                    .stroke(health.color, lineWidth: 1)
            }
        }
    }
}

// MARK: - Worker Card

struct WorkerCard: View {
    let worker: WorkerStatus
    
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Circle()
                    .fill(worker.health.color)
                    .frame(width: 8, height: 8)
                
                Text(worker.type.rawValue.prefix(3).uppercased())
                    .font(.caption2.bold())
                    .foregroundStyle(.secondary)
            }
            
            Text("\(Int(worker.cpuPercent))%")
                .font(.system(.caption, design: .monospaced))
            
            Text("\(Int(worker.memoryMB))MB")
                .font(.system(.caption2, design: .monospaced))
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .padding(6)
        .background(LiquidGlassBackground(health: worker.health))
    }
}

// MARK: - Worker Grid

struct WorkerGrid: View {
    let workers: [WorkerStatus]
    let columns = Array(repeating: GridItem(.flexible(), spacing: 4), count: 10)
    
    var body: some View {
        ScrollView {
            LazyVGrid(columns: columns, spacing: 4) {
                ForEach(workers) { worker in
                    WorkerCard(worker: worker)
                        .aspectRatio(1, contentMode: .fit)
                }
            }
            .padding(8)
        }
    }
}

// MARK: - Metric Card

struct MetricCard: View {
    let title: String
    let value: String
    let subtitle: String
    let color: Color
    
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title)
                .font(.caption)
                .foregroundStyle(.secondary)
            
            Text(value)
                .font(.title2.bold())
                .foregroundStyle(color)
            
            Text(subtitle)
                .font(.caption2)
                .foregroundStyle(.tertiary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - Thermal Indicator

struct ThermalIndicator: View {
    let level: Int
    
    var color: Color {
        switch level {
        case 0: return .green
        case 1: return .yellow
        case 2: return .orange
        default: return .red
        }
    }
    
    var label: String {
        switch level {
        case 0: return "Nominal"
        case 1: return "Fair"
        case 2: return "Serious"
        default: return "Critical"
        }
    }
    
    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: "thermometer")
                .foregroundStyle(color)
            
            VStack(alignment: .leading, spacing: 2) {
                Text("Thermal")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                
                Text(label)
                    .font(.headline)
                    .foregroundStyle(color)
            }
            
            Spacer()
            
            // Level bars
            HStack(spacing: 2) {
                ForEach(0..<4) { i in
                    RoundedRectangle(cornerRadius: 2)
                        .fill(i <= level ? color : Color.gray.opacity(0.3))
                        .frame(width: 8, height: 20 - CGFloat(i) * 3)
                }
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - Refresh Rate Badge

struct RefreshRateBadge: View {
    let rate: Int
    
    var body: some View {
        HStack(spacing: 4) {
            Image(systemName: "display")
            Text("\(rate)Hz")
                .font(.system(.caption, design: .monospaced))
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(rate >= 90 ? Color.green.opacity(0.2) : Color.orange.opacity(0.2))
        .cornerRadius(8)
    }
}

// MARK: - Main Dashboard

struct SovereignDashboard: View {
    @StateObject private var viewModel = SovereignDashboardViewModel()
    
    var body: some View {
        VStack(spacing: 0) {
            // Header
            header
            
            Divider()
            
            // Content
            HStack(spacing: 0) {
                // Left: Worker Grid
                VStack(alignment: .leading) {
                    Text("SWARM WORKERS")
                        .font(.caption.bold())
                        .foregroundStyle(.secondary)
                        .padding(.horizontal)
                        .padding(.top, 8)
                    
                    WorkerGrid(workers: viewModel.workers)
                }
                .frame(maxWidth: .infinity)
                
                Divider()
                
                // Right: Metrics
                ScrollView {
                    VStack(spacing: 12) {
                        ThermalIndicator(level: viewModel.metrics.thermalLevel)
                        
                        MetricCard(
                            title: "Memory Pressure",
                            value: "\(Int(viewModel.metrics.memoryPressure))%",
                            subtitle: "System RAM usage",
                            color: viewModel.metrics.memoryPressure > 70 ? .orange : .green
                        )
                        
                        MetricCard(
                            title: "Inference Rate",
                            value: "\(Int(viewModel.metrics.inferenceRateTokens)) tok/s",
                            subtitle: "CodeBrain output",
                            color: .blue
                        )
                        
                        MetricCard(
                            title: "Active Workers",
                            value: "\(viewModel.metrics.activeWorkers)/\(viewModel.metrics.totalWorkers)",
                            subtitle: "Swarm utilization",
                            color: .purple
                        )
                        
                        MetricCard(
                            title: "Build Status",
                            value: viewModel.metrics.buildStatus.rawValue.capitalized,
                            subtitle: "Xcode compilation",
                            color: buildStatusColor
                        )
                    }
                    .padding()
                }
                .frame(width: 250)
            }
        }
        .background(Color(.windowBackgroundColor))
    }
    
    private var header: some View {
        HStack {
            VStack(alignment: .leading) {
                Text("🌌 SOVEREIGN STACK")
                    .font(.headline)
                
                Text("Live System Status Interface")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            
            Spacer()
            
            RefreshRateBadge(rate: viewModel.refreshRate)
            
            Circle()
                .fill(viewModel.isConnected ? Color.green : Color.orange)
                .frame(width: 10, height: 10)
        }
        .padding()
    }
    
    private var buildStatusColor: Color {
        switch viewModel.metrics.buildStatus {
        case .idle: return .gray
        case .building: return .orange
        case .success: return .green
        case .failed: return .red
        }
    }
}

// MARK: - Preview

#Preview {
    SovereignDashboard()
        .frame(width: 900, height: 600)
}
