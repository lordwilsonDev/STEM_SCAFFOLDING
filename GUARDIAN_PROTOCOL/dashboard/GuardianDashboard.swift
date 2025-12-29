//
// GuardianDashboard.swift
// Layer 5: Liquid Glass Telemetry Display
//
// 120Hz real-time visualization of industrial harmonic state
//

import SwiftUI

// MARK: - Guardian Status Model

@Observable
class GuardianStatus {
    var heartbeat: HeartbeatData = HeartbeatData()
    var safetyStatus: SafetyStatus = .nominal
    var consentStatus: ConsentStatus = .notRequired
    var layerStatus: [LayerStatus] = []
    
    struct HeartbeatData {
        var rotorFreqHz: Float = 1000.0
        var vibrationAmplitude: Float = 0.12
        var temperatureC: Float = 45.0
        var safeDeltaHz: Float = 0.0
        var timestamp: Date = Date()
    }
    
    enum SafetyStatus {
        case nominal
        case warning
        case critical
        case halted
    }
    
    enum ConsentStatus {
        case notRequired
        case pending
        case granted
        case denied
    }
    
    struct LayerStatus: Identifiable {
        let id = UUID()
        let layer: Int
        let name: String
        var status: Bool
    }
    
    init() {
        // Initialize layer status
        layerStatus = [
            LayerStatus(layer: 1, name: "M4 Substrate", status: true),
            LayerStatus(layer: 4, name: "Thermal Gov", status: true),
            LayerStatus(layer: 5, name: "Liquid Glass", status: true),
            LayerStatus(layer: 9, name: "Motia Brain", status: false),
            LayerStatus(layer: 10, name: "Love-Agent", status: true),
            LayerStatus(layer: 12, name: "Oracle127", status: true),
        ]
    }
}

// MARK: - Constants

let MAX_DELTA_HZ: Float = 10.0

// MARK: - Main Dashboard View

struct GuardianDashboard: View {
    @State private var guardian = GuardianStatus()
    @State private var heartbeatCount: Int = 0
    @State private var verifiedCount: Int = 0
    
    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 200))], spacing: 16) {
                    
                    // Primary Metrics
                    MetricCard(
                        title: "Rotor Frequency",
                        value: String(format: "%.1f Hz", guardian.heartbeat.rotorFreqHz),
                        icon: "rotate.3d",
                        color: .blue
                    )
                    
                    MetricCard(
                        title: "Vibration",
                        value: String(format: "%.3f", guardian.heartbeat.vibrationAmplitude),
                        icon: "waveform.path.ecg",
                        color: vibrationColor
                    )
                    
                    MetricCard(
                        title: "Delta Hz",
                        value: String(format: "%.1f / ±%.0f", guardian.heartbeat.safeDeltaHz, MAX_DELTA_HZ),
                        icon: "plusminus",
                        color: deltaColor
                    )
                    
                    MetricCard(
                        title: "Temperature",
                        value: String(format: "%.1f°C", guardian.heartbeat.temperatureC),
                        icon: "thermometer",
                        color: temperatureColor
                    )
                    
                    // Status Cards
                    MetricCard(
                        title: "Heartbeats",
                        value: "\(verifiedCount) / \(heartbeatCount)",
                        icon: "heart.fill",
                        color: .pink
                    )
                    
                    MetricCard(
                        title: "Consent",
                        value: consentText,
                        icon: "checkmark.shield",
                        color: consentColor
                    )
                    
                }
                .padding()
                
                // Layer Status
                LayerStatusView(layers: guardian.layerStatus)
                    .padding()
                
                // Safety Banner
                SafetyBanner(status: guardian.safetyStatus)
                    .padding()
            }
            .navigationTitle("Guardian Dashboard")
            .background(Color(.systemBackground))
            .task {
                await pollMotia()
            }
        }
    }
    
    // MARK: - Computed Colors
    
    var vibrationColor: Color {
        let v = guardian.heartbeat.vibrationAmplitude
        if v < 0.15 { return .green }
        if v < 0.25 { return .yellow }
        return .red
    }
    
    var deltaColor: Color {
        let d = abs(guardian.heartbeat.safeDeltaHz)
        if d < 5.0 { return .green }
        if d < MAX_DELTA_HZ { return .yellow }
        return .red  // Should never happen with Love-Agent clamping
    }
    
    var temperatureColor: Color {
        let t = guardian.heartbeat.temperatureC
        if t < 60 { return .green }
        if t < 80 { return .yellow }
        return .red
    }
    
    var consentText: String {
        switch guardian.consentStatus {
        case .notRequired: return "Not Required"
        case .pending: return "Pending..."
        case .granted: return "Granted ✓"
        case .denied: return "Denied ✗"
        }
    }
    
    var consentColor: Color {
        switch guardian.consentStatus {
        case .notRequired: return .gray
        case .pending: return .yellow
        case .granted: return .green
        case .denied: return .red
        }
    }
    
    // MARK: - Motia Polling
    
    func pollMotia() async {
        // In production: Connect to Redis via TCP
        // For demo: Simulate heartbeats
        
        while true {
            try? await Task.sleep(nanoseconds: 500_000_000)  // 0.5s
            
            heartbeatCount += 1
            
            // Simulate incoming heartbeat
            guardian.heartbeat.rotorFreqHz += Float.random(in: -2...2)
            guardian.heartbeat.vibrationAmplitude += Float.random(in: -0.02...0.02)
            guardian.heartbeat.vibrationAmplitude = max(0.05, min(0.5, guardian.heartbeat.vibrationAmplitude))
            guardian.heartbeat.temperatureC += Float.random(in: -0.5...0.5)
            guardian.heartbeat.safeDeltaHz = Float.random(in: -3...3)
            guardian.heartbeat.timestamp = Date()
            
            // Simulate verification
            if Float.random(in: 0...1) > 0.05 {
                verifiedCount += 1
            }
        }
    }
}

// MARK: - Metric Card Component

struct MetricCard: View {
    let title: String
    let value: String
    let icon: String
    let color: Color
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: icon)
                    .foregroundColor(color)
                Text(title)
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            
            Text(value)
                .font(.title2)
                .fontWeight(.semibold)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - Layer Status View

struct LayerStatusView: View {
    let layers: [GuardianStatus.LayerStatus]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("LSSI Layer Status")
                .font(.headline)
            
            ForEach(layers) { layer in
                HStack {
                    Text("L\(layer.layer)")
                        .font(.caption)
                        .frame(width: 30)
                    
                    Text(layer.name)
                        .font(.caption)
                    
                    Spacer()
                    
                    Image(systemName: layer.status ? "checkmark.circle.fill" : "xmark.circle.fill")
                        .foregroundColor(layer.status ? .green : .red)
                }
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - Safety Banner

struct SafetyBanner: View {
    let status: GuardianStatus.SafetyStatus
    
    var body: some View {
        HStack {
            Image(systemName: statusIcon)
            Text(statusText)
                .fontWeight(.semibold)
            Spacer()
            Text("MAX_DELTA_HZ: ±\(Int(MAX_DELTA_HZ))")
                .font(.caption)
        }
        .padding()
        .background(statusColor.opacity(0.2))
        .cornerRadius(12)
    }
    
    var statusIcon: String {
        switch status {
        case .nominal: return "checkmark.shield.fill"
        case .warning: return "exclamationmark.triangle.fill"
        case .critical: return "xmark.shield.fill"
        case .halted: return "stop.fill"
        }
    }
    
    var statusText: String {
        switch status {
        case .nominal: return "Harmonic Preservation: ACTIVE"
        case .warning: return "Warning: Elevated Vibration"
        case .critical: return "Critical: Intervention Required"
        case .halted: return "SYSTEM HALTED"
        }
    }
    
    var statusColor: Color {
        switch status {
        case .nominal: return .green
        case .warning: return .yellow
        case .critical: return .orange
        case .halted: return .red
        }
    }
}

// MARK: - Preview

#Preview {
    GuardianDashboard()
}
