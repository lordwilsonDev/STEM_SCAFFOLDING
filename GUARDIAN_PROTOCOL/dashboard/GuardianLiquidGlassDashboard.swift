import SwiftUI
import Charts

// MARK: - Guardian Liquid Glass Dashboard
// A stunning 120Hz SwiftUI visualization for V-JEPA Guardian Protocol

@main
struct GuardianDashboardApp: App {
    var body: some Scene {
        WindowGroup {
            GuardianMainView()
                .preferredColorScheme(.dark)
        }
        .windowStyle(.hiddenTitleBar)
    }
}

// MARK: - Main View

struct GuardianMainView: View {
    @StateObject private var viewModel = GuardianViewModel()
    
    var body: some View {
        ZStack {
            // Gradient background
            LinearGradient(
                colors: [
                    Color(hex: "0a0a0f"),
                    Color(hex: "1a1a2e"),
                    Color(hex: "16213e")
                ],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            )
            .ignoresSafeArea()
            
            VStack(spacing: 20) {
                // Header
                HStack {
                    VStack(alignment: .leading) {
                        Text("🧠 V-JEPA Guardian")
                            .font(.system(size: 28, weight: .bold, design: .rounded))
                            .foregroundColor(.white)
                        
                        Text("Industrial Harmonic Preservation")
                            .font(.caption)
                            .foregroundColor(.gray)
                    }
                    
                    Spacer()
                    
                    StatusIndicator(status: viewModel.systemStatus)
                }
                .padding(.horizontal)
                
                ScrollView {
                    LazyVGrid(columns: [
                        GridItem(.flexible()),
                        GridItem(.flexible())
                    ], spacing: 16) {
                        // Vibration Chart
                        VibrationChartCard(readings: viewModel.sensorReadings)
                        
                        // Causal Chain
                        CausalChainCard(events: viewModel.causalEvents)
                        
                        // Confidence Gauge
                        ConfidenceGaugeCard(
                            confidence: viewModel.confidence,
                            isBlue: viewModel.confidence >= 0.85
                        )
                        
                        // Physical Abstraction
                        PhysicalAbstractionCard(
                            rotorStress: viewModel.rotorStress,
                            bearingCondition: viewModel.bearingCondition,
                            physicalAbstraction: viewModel.physicalAbstraction
                        )
                        
                        // Damping Control
                        DampingControlCard(
                            deltaHz: viewModel.currentDeltaHz,
                            maxDeltaHz: 10.0,
                            onApply: { delta in
                                viewModel.applyDamping(delta)
                            }
                        )
                        
                        // Oracle Verdicts
                        OracleVerdictCard(verdicts: viewModel.recentVerdicts)
                    }
                    .padding()
                }
                
                // Bottom stats bar
                HStack {
                    StatItem(label: "Latency", value: "\(viewModel.latencyUs)μs")
                    Divider().frame(height: 20)
                    StatItem(label: "Cycles", value: "\(viewModel.dampingCycles)")
                    Divider().frame(height: 20)
                    StatItem(label: "Approval", value: "\(Int(viewModel.approvalRate * 100))%")
                    Divider().frame(height: 20)
                    StatItem(label: "Temperature", value: "\(Int(viewModel.temperature))°C")
                }
                .padding()
                .background(.ultraThinMaterial)
                .clipShape(RoundedRectangle(cornerRadius: 16))
                .padding(.horizontal)
            }
        }
        .onAppear {
            viewModel.startPolling()
        }
    }
}

// MARK: - Liquid Glass Cards

struct VibrationChartCard: View {
    let readings: [SensorReading]
    
    var body: some View {
        GlassCard {
            VStack(alignment: .leading) {
                Text("Vibration Timeline")
                    .font(.headline)
                    .foregroundColor(.white)
                
                if #available(macOS 14.0, *) {
                    Chart(readings) { reading in
                        LineMark(
                            x: .value("Time", reading.timestamp),
                            y: .value("Amplitude", reading.amplitude)
                        )
                        .foregroundStyle(.cyan)
                        
                        AreaMark(
                            x: .value("Time", reading.timestamp),
                            y: .value("Amplitude", reading.amplitude)
                        )
                        .foregroundStyle(.cyan.opacity(0.2))
                    }
                    .frame(height: 120)
                } else {
                    // Fallback for older macOS
                    Text("Chart requires macOS 14+")
                        .foregroundColor(.gray)
                }
            }
            .padding()
        }
    }
}

struct CausalChainCard: View {
    let events: [CausalEvent]
    
    var body: some View {
        GlassCard {
            VStack(alignment: .leading) {
                Text("Causal Chain")
                    .font(.headline)
                    .foregroundColor(.white)
                
                ForEach(events.prefix(5)) { event in
                    HStack {
                        Circle()
                            .fill(event.color)
                            .frame(width: 8, height: 8)
                        
                        Text(event.type)
                            .font(.caption)
                            .foregroundColor(.white.opacity(0.8))
                        
                        Spacer()
                        
                        Text("\(Int(event.confidence * 100))%")
                            .font(.caption2)
                            .foregroundColor(event.confidence >= 0.85 ? .cyan : .red)
                    }
                    .padding(.vertical, 2)
                }
            }
            .padding()
        }
    }
}

struct ConfidenceGaugeCard: View {
    let confidence: Double
    let isBlue: Bool
    
    var body: some View {
        GlassCard {
            VStack {
                Text("Confidence")
                    .font(.headline)
                    .foregroundColor(.white)
                
                ZStack {
                    Circle()
                        .stroke(Color.gray.opacity(0.3), lineWidth: 12)
                    
                    Circle()
                        .trim(from: 0, to: confidence)
                        .stroke(
                            isBlue ? Color.cyan : Color.red,
                            style: StrokeStyle(lineWidth: 12, lineCap: .round)
                        )
                        .rotationEffect(.degrees(-90))
                        .animation(.easeInOut(duration: 0.5), value: confidence)
                    
                    VStack {
                        Text("\(Int(confidence * 100))%")
                            .font(.system(size: 24, weight: .bold, design: .rounded))
                            .foregroundColor(.white)
                        
                        Text(isBlue ? "🔵 Blue" : "🔴 Red")
                            .font(.caption)
                    }
                }
                .frame(width: 100, height: 100)
            }
            .padding()
        }
    }
}

struct PhysicalAbstractionCard: View {
    let rotorStress: Double
    let bearingCondition: Double
    let physicalAbstraction: Double
    
    var body: some View {
        GlassCard {
            VStack(alignment: .leading) {
                Text("Physical Abstraction")
                    .font(.headline)
                    .foregroundColor(.white)
                
                VStack(spacing: 12) {
                    MetricBar(label: "Rotor Stress", value: rotorStress, color: .orange)
                    MetricBar(label: "Bearing", value: bearingCondition, color: .purple)
                    MetricBar(label: "Thermal", value: physicalAbstraction, color: .red)
                }
            }
            .padding()
        }
    }
}

struct DampingControlCard: View {
    let deltaHz: Double
    let maxDeltaHz: Double
    let onApply: (Double) -> Void
    
    @State private var sliderValue: Double = 0
    
    var body: some View {
        GlassCard {
            VStack(alignment: .leading) {
                HStack {
                    Text("Damping Control")
                        .font(.headline)
                        .foregroundColor(.white)
                    
                    Spacer()
                    
                    Text("MAX: ±\(Int(maxDeltaHz)) Hz")
                        .font(.caption)
                        .foregroundColor(.yellow)
                }
                
                Text("\(deltaHz >= 0 ? "+" : "")\(String(format: "%.1f", deltaHz)) Hz")
                    .font(.system(size: 32, weight: .bold, design: .monospaced))
                    .foregroundColor(abs(deltaHz) >= maxDeltaHz ? .yellow : .cyan)
                
                Slider(value: $sliderValue, in: -maxDeltaHz...maxDeltaHz)
                    .tint(.cyan)
                
                Button("Apply Damping") {
                    onApply(sliderValue)
                }
                .buttonStyle(.borderedProminent)
                .tint(.cyan)
            }
            .padding()
        }
    }
}

struct OracleVerdictCard: View {
    let verdicts: [OracleVerdict]
    
    var body: some View {
        GlassCard {
            VStack(alignment: .leading) {
                Text("Oracle127 Verdicts")
                    .font(.headline)
                    .foregroundColor(.white)
                
                ForEach(verdicts.prefix(4)) { verdict in
                    HStack {
                        Image(systemName: verdict.approved ? "checkmark.circle.fill" : "xmark.circle.fill")
                            .foregroundColor(verdict.approved ? .green : .red)
                        
                        Text(verdict.reason)
                            .font(.caption)
                            .foregroundColor(.white.opacity(0.7))
                            .lineLimit(1)
                    }
                    .padding(.vertical, 2)
                }
            }
            .padding()
        }
    }
}

// MARK: - Supporting Views

struct GlassCard<Content: View>: View {
    let content: Content
    
    init(@ViewBuilder content: () -> Content) {
        self.content = content()
    }
    
    var body: some View {
        content
            .background(.ultraThinMaterial)
            .clipShape(RoundedRectangle(cornerRadius: 16))
            .overlay(
                RoundedRectangle(cornerRadius: 16)
                    .stroke(Color.white.opacity(0.1), lineWidth: 1)
            )
            .shadow(color: .black.opacity(0.3), radius: 10)
    }
}

struct StatusIndicator: View {
    let status: SystemStatus
    
    var body: some View {
        HStack(spacing: 8) {
            Circle()
                .fill(status.color)
                .frame(width: 12, height: 12)
                .shadow(color: status.color, radius: 4)
            
            Text(status.rawValue.uppercased())
                .font(.caption.bold())
                .foregroundColor(status.color)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 6)
        .background(.ultraThinMaterial)
        .clipShape(Capsule())
    }
}

struct MetricBar: View {
    let label: String
    let value: Double
    let color: Color
    
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(label)
                    .font(.caption)
                    .foregroundColor(.gray)
                Spacer()
                Text("\(Int(value * 100))%")
                    .font(.caption.bold())
                    .foregroundColor(.white)
            }
            
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    RoundedRectangle(cornerRadius: 4)
                        .fill(Color.gray.opacity(0.3))
                    
                    RoundedRectangle(cornerRadius: 4)
                        .fill(color)
                        .frame(width: geo.size.width * value)
                        .animation(.easeInOut(duration: 0.3), value: value)
                }
            }
            .frame(height: 8)
        }
    }
}

struct StatItem: View {
    let label: String
    let value: String
    
    var body: some View {
        VStack {
            Text(value)
                .font(.headline)
                .foregroundColor(.white)
            Text(label)
                .font(.caption2)
                .foregroundColor(.gray)
        }
    }
}

// MARK: - View Model

@MainActor
class GuardianViewModel: ObservableObject {
    @Published var systemStatus: SystemStatus = .healthy
    @Published var sensorReadings: [SensorReading] = []
    @Published var causalEvents: [CausalEvent] = []
    @Published var recentVerdicts: [OracleVerdict] = []
    @Published var confidence: Double = 0.0
    @Published var rotorStress: Double = 0.0
    @Published var bearingCondition: Double = 0.0
    @Published var physicalAbstraction: Double = 0.0
    @Published var currentDeltaHz: Double = 0.0
    @Published var latencyUs: Int = 0
    @Published var dampingCycles: Int = 0
    @Published var approvalRate: Double = 1.0
    @Published var temperature: Double = 45.0
    
    private var pollTimer: Timer?
    
    func startPolling() {
        pollTimer = Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [weak self] _ in
            Task { @MainActor in
                await self?.fetchData()
            }
        }
    }
    
    func fetchData() async {
        guard let url = URL(string: "http://127.0.0.1:8080/api/v1/stats") else { return }
        
        do {
            let (data, _) = try await URLSession.shared.data(from: url)
            if let json = try JSONSerialization.jsonObject(with: data) as? [String: Any] {
                if let damping = json["damping"] as? [String: Any] {
                    self.dampingCycles = damping["total_commands"] as? Int ?? 0
                }
                if let oracle = json["oracle"] as? [String: Any] {
                    self.approvalRate = oracle["approval_rate"] as? Double ?? 1.0
                }
            }
        } catch {
            // Ignore polling errors
        }
        
        // Simulate live data for demo
        updateSimulatedData()
    }
    
    private func updateSimulatedData() {
        let now = Date()
        
        // Add new reading
        let newReading = SensorReading(
            id: UUID(),
            timestamp: now,
            frequencyHz: 1000 + Double.random(in: -10...10),
            amplitude: 0.1 + Double.random(in: 0...0.1),
            temperatureC: 45 + Double.random(in: 0...10)
        )
        sensorReadings.append(newReading)
        if sensorReadings.count > 50 {
            sensorReadings.removeFirst()
        }
        
        // Update metrics with smoothing
        confidence = min(1.0, confidence + Double.random(in: -0.05...0.08))
        rotorStress = min(1.0, max(0, rotorStress + Double.random(in: -0.03...0.03)))
        bearingCondition = min(1.0, max(0, bearingCondition + Double.random(in: -0.02...0.02)))
        physicalAbstraction = min(1.0, max(0, physicalAbstraction + Double.random(in: -0.02...0.02)))
        
        latencyUs = Int.random(in: 200...500)
        temperature = 45 + Double.random(in: 0...15)
    }
    
    func applyDamping(_ delta: Double) {
        currentDeltaHz = delta
        dampingCycles += 1
        
        let event = CausalEvent(
            id: UUID(),
            type: "DampingApplied",
            timestamp: Date(),
            confidence: confidence,
            color: confidence >= 0.85 ? .cyan : .red
        )
        causalEvents.insert(event, at: 0)
        if causalEvents.count > 10 {
            causalEvents.removeLast()
        }
        
        let verdict = OracleVerdict(
            id: UUID(),
            approved: abs(delta) <= 10,
            reason: abs(delta) <= 10 ? "All checks passed" : "Exceeds MAX_DELTA_HZ"
        )
        recentVerdicts.insert(verdict, at: 0)
        if recentVerdicts.count > 10 {
            recentVerdicts.removeLast()
        }
    }
}

// MARK: - Models

struct SensorReading: Identifiable {
    let id: UUID
    let timestamp: Date
    let frequencyHz: Double
    let amplitude: Double
    let temperatureC: Double
}

struct CausalEvent: Identifiable {
    let id: UUID
    let type: String
    let timestamp: Date
    let confidence: Double
    let color: Color
}

struct OracleVerdict: Identifiable {
    let id: UUID
    let approved: Bool
    let reason: String
}

enum SystemStatus: String {
    case healthy = "Healthy"
    case degraded = "Degraded"
    case critical = "Critical"
    
    var color: Color {
        switch self {
        case .healthy: return .green
        case .degraded: return .yellow
        case .critical: return .red
        }
    }
}

// MARK: - Color Extension

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var int: UInt64 = 0
        Scanner(string: hex).scanHexInt64(&int)
        let a, r, g, b: UInt64
        switch hex.count {
        case 3: // RGB (12-bit)
            (a, r, g, b) = (255, (int >> 8) * 17, (int >> 4 & 0xF) * 17, (int & 0xF) * 17)
        case 6: // RGB (24-bit)
            (a, r, g, b) = (255, int >> 16, int >> 8 & 0xFF, int & 0xFF)
        case 8: // ARGB (32-bit)
            (a, r, g, b) = (int >> 24, int >> 16 & 0xFF, int >> 8 & 0xFF, int & 0xFF)
        default:
            (a, r, g, b) = (1, 1, 1, 0)
        }
        self.init(
            .sRGB,
            red: Double(r) / 255,
            green: Double(g) / 255,
            blue: Double(b) / 255,
            opacity: Double(a) / 255
        )
    }
}

#Preview {
    GuardianMainView()
        .frame(width: 800, height: 600)
}
