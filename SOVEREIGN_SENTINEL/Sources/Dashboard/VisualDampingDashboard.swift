// ==============================================================================
// SOVEREIGN SENTINEL - Visual Damping Dashboard
// ==============================================================================
// Real-time Guardian risk scores visualization
// L10 (CodeBrain) -> L11 (Belief) -> L12 (Oracle) monitoring
// ==============================================================================

import SwiftUI
import Charts
import Combine

// MARK: - Data Models

struct RiskScore: Identifiable, Codable {
    let id: UUID
    let timestamp: Date
    let file: String
    let score: Double  // 0.0 (safe) to 1.0 (critical)
    let category: String
    let latencyMs: Double
    
    var riskLevel: RiskLevel {
        switch score {
        case 0..<0.3: return .safe
        case 0.3..<0.6: return .caution
        case 0.6..<0.85: return .warning
        default: return .critical
        }
    }
}

enum RiskLevel: String, CaseIterable {
    case safe = "Safe"
    case caution = "Caution"
    case warning = "Warning"
    case critical = "Critical"
    
    var color: Color {
        switch self {
        case .safe: return .green
        case .caution: return .yellow
        case .warning: return .orange
        case .critical: return .red
        }
    }
    
    var icon: String {
        switch self {
        case .safe: return "checkmark.shield.fill"
        case .caution: return "exclamationmark.shield.fill"
        case .warning: return "exclamationmark.triangle.fill"
        case .critical: return "xmark.shield.fill"
        }
    }
}

struct GuardianHealth: Codable {
    let status: String
    let model: String
    let loaded: Bool
    let port: Int
}

struct ScanResult: Codable {
    let safe: Bool
    let categories: [String]
    let latencyMs: Double?
    let rawResponse: String?
    
    enum CodingKeys: String, CodingKey {
        case safe
        case categories
        case latencyMs = "latency_ms"
        case rawResponse = "raw_response"
    }
}

// MARK: - Guardian Client

@MainActor
class GuardianClient: ObservableObject {
    @Published var isConnected = false
    @Published var riskHistory: [RiskScore] = []
    @Published var currentRisk: Double = 0.0
    @Published var scansPerMinute: Int = 0
    @Published var averageLatency: Double = 0.0
    @Published var violationCount: Int = 0
    
    private let guardianURL = "http://127.0.0.1:8081"
    private var pollTimer: Timer?
    
    init() {
        startPolling()
        generateSampleData()
    }
    
    func startPolling() {
        pollTimer = Timer.scheduledTimer(withTimeInterval: 2.0, repeats: true) { [weak self] _ in
            Task { @MainActor in
                await self?.checkHealth()
            }
        }
    }
    
    func checkHealth() async {
        guard let url = URL(string: "\(guardianURL)/health") else { return }
        
        do {
            let (data, _) = try await URLSession.shared.data(from: url)
            let health = try JSONDecoder().decode(GuardianHealth.self, from: data)
            isConnected = health.status == "healthy"
        } catch {
            isConnected = false
        }
    }
    
    func scanCode(_ code: String, filename: String) async -> ScanResult? {
        guard let url = URL(string: "\(guardianURL)/v1/scan") else { return nil }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        let body: [String: Any] = ["content": code, "role": "Code"]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        
        do {
            let (data, _) = try await URLSession.shared.data(for: request)
            let result = try JSONDecoder().decode(ScanResult.self, from: data)
            
            // Add to history
            let score = RiskScore(
                id: UUID(),
                timestamp: Date(),
                file: filename,
                score: result.safe ? 0.1 : 0.9,
                category: result.categories.first ?? "SAFE",
                latencyMs: result.latencyMs ?? 0
            )
            riskHistory.append(score)
            
            // Update stats
            updateStats()
            
            return result
        } catch {
            print("Scan error: \(error)")
            return nil
        }
    }
    
    private func updateStats() {
        if !riskHistory.isEmpty {
            let recent = riskHistory.suffix(10)
            currentRisk = recent.map(\.score).reduce(0, +) / Double(recent.count)
            averageLatency = recent.map(\.latencyMs).reduce(0, +) / Double(recent.count)
            violationCount = riskHistory.filter { $0.score > 0.5 }.count
        }
    }
    
    private func generateSampleData() {
        // Sample data for visualization
        let categories = ["SAFE", "S7", "SAFE", "SAFE", "S2", "SAFE"]
        let files = ["AppView.swift", "NetworkManager.swift", "DataModel.swift", "Config.swift"]
        
        for i in 0..<12 {
            let score = RiskScore(
                id: UUID(),
                timestamp: Date().addingTimeInterval(Double(-i * 30)),
                file: files.randomElement()!,
                score: Double.random(in: 0...0.4),
                category: categories.randomElement()!,
                latencyMs: Double.random(in: 50...200)
            )
            riskHistory.append(score)
        }
        updateStats()
    }
}

// MARK: - Main Dashboard View

struct VisualDampingDashboard: View {
    @StateObject private var client = GuardianClient()
    @State private var selectedTimeRange: TimeRange = .lastHour
    @State private var showingScanner = false
    @State private var codeToScan = ""
    
    enum TimeRange: String, CaseIterable {
        case lastHour = "1H"
        case last24h = "24H"
        case lastWeek = "7D"
    }
    
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    // Connection Status
                    connectionStatusBar
                    
                    // Risk Gauge
                    riskGaugeCard
                    
                    // Stats Grid
                    statsGrid
                    
                    // Risk Timeline
                    riskTimelineCard
                    
                    // Recent Scans
                    recentScansCard
                    
                    // Quick Scan Button
                    quickScanButton
                }
                .padding()
            }
            .background(
                LinearGradient(
                    colors: [Color(hex: "0a0a1a"), Color(hex: "1a1a2e")],
                    startPoint: .top,
                    endPoint: .bottom
                )
                .ignoresSafeArea()
            )
            .navigationTitle("🛡️ Visual Damping")
            .navigationBarTitleDisplayMode(.large)
            .sheet(isPresented: $showingScanner) {
                codeScannerSheet
            }
        }
        .preferredColorScheme(.dark)
    }
    
    // MARK: - Components
    
    private var connectionStatusBar: some View {
        HStack {
            Circle()
                .fill(client.isConnected ? Color.green : Color.red)
                .frame(width: 10, height: 10)
                .shadow(color: client.isConnected ? .green : .red, radius: 5)
            
            Text(client.isConnected ? "Guardian Connected" : "Guardian Offline")
                .font(.caption)
                .foregroundColor(.secondary)
            
            Spacer()
            
            Text("Port 8081")
                .font(.caption2)
                .foregroundColor(.secondary)
        }
        .padding(.horizontal)
    }
    
    private var riskGaugeCard: some View {
        GlassCard {
            VStack(spacing: 16) {
                Text("CURRENT RISK LEVEL")
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .tracking(2)
                
                ZStack {
                    // Background arc
                    Circle()
                        .trim(from: 0, to: 0.75)
                        .stroke(Color.gray.opacity(0.2), lineWidth: 20)
                        .rotationEffect(.degrees(135))
                    
                    // Risk arc
                    Circle()
                        .trim(from: 0, to: client.currentRisk * 0.75)
                        .stroke(
                            LinearGradient(
                                colors: [.green, .yellow, .orange, .red],
                                startPoint: .leading,
                                endPoint: .trailing
                            ),
                            style: StrokeStyle(lineWidth: 20, lineCap: .round)
                        )
                        .rotationEffect(.degrees(135))
                        .animation(.spring(response: 0.8), value: client.currentRisk)
                    
                    // Center content
                    VStack {
                        Text("\(Int(client.currentRisk * 100))")
                            .font(.system(size: 48, weight: .bold, design: .rounded))
                            .foregroundColor(riskColor(client.currentRisk))
                        
                        Text(riskLabel(client.currentRisk))
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
                .frame(width: 200, height: 200)
            }
            .padding()
        }
    }
    
    private var statsGrid: some View {
        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 16) {
            StatCard(
                title: "Avg Latency",
                value: "\(Int(client.averageLatency))ms",
                icon: "speedometer",
                color: .cyan
            )
            
            StatCard(
                title: "Violations",
                value: "\(client.violationCount)",
                icon: "exclamationmark.triangle",
                color: client.violationCount > 0 ? .orange : .green
            )
            
            StatCard(
                title: "Scans",
                value: "\(client.riskHistory.count)",
                icon: "doc.text.magnifyingglass",
                color: .purple
            )
            
            StatCard(
                title: "Files",
                value: "\(Set(client.riskHistory.map(\.file)).count)",
                icon: "folder",
                color: .blue
            )
        }
    }
    
    private var riskTimelineCard: some View {
        GlassCard {
            VStack(alignment: .leading, spacing: 12) {
                HStack {
                    Text("RISK TIMELINE")
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .tracking(2)
                    
                    Spacer()
                    
                    Picker("Range", selection: $selectedTimeRange) {
                        ForEach(TimeRange.allCases, id: \.self) { range in
                            Text(range.rawValue).tag(range)
                        }
                    }
                    .pickerStyle(.segmented)
                    .frame(width: 150)
                }
                
                Chart(client.riskHistory.suffix(20)) { score in
                    LineMark(
                        x: .value("Time", score.timestamp),
                        y: .value("Risk", score.score)
                    )
                    .foregroundStyle(
                        LinearGradient(
                            colors: [.cyan, .purple],
                            startPoint: .leading,
                            endPoint: .trailing
                        )
                    )
                    .interpolationMethod(.catmullRom)
                    
                    AreaMark(
                        x: .value("Time", score.timestamp),
                        y: .value("Risk", score.score)
                    )
                    .foregroundStyle(
                        LinearGradient(
                            colors: [.cyan.opacity(0.3), .clear],
                            startPoint: .top,
                            endPoint: .bottom
                        )
                    )
                    .interpolationMethod(.catmullRom)
                    
                    PointMark(
                        x: .value("Time", score.timestamp),
                        y: .value("Risk", score.score)
                    )
                    .foregroundStyle(score.riskLevel.color)
                    .symbolSize(score.score > 0.5 ? 50 : 30)
                }
                .chartYScale(domain: 0...1)
                .chartXAxis {
                    AxisMarks(values: .automatic(desiredCount: 4)) { _ in
                        AxisValueLabel(format: .dateTime.hour().minute())
                    }
                }
                .chartYAxis {
                    AxisMarks(values: [0, 0.5, 1.0]) { value in
                        AxisValueLabel {
                            if let v = value.as(Double.self) {
                                Text(v == 0 ? "Safe" : v == 0.5 ? "Med" : "High")
                                    .font(.caption2)
                            }
                        }
                    }
                }
                .frame(height: 150)
            }
            .padding()
        }
    }
    
    private var recentScansCard: some View {
        GlassCard {
            VStack(alignment: .leading, spacing: 12) {
                Text("RECENT SCANS")
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .tracking(2)
                
                ForEach(client.riskHistory.suffix(5).reversed()) { score in
                    HStack {
                        Image(systemName: score.riskLevel.icon)
                            .foregroundColor(score.riskLevel.color)
                        
                        VStack(alignment: .leading) {
                            Text(score.file)
                                .font(.caption)
                                .fontWeight(.medium)
                            
                            Text(score.category)
                                .font(.caption2)
                                .foregroundColor(.secondary)
                        }
                        
                        Spacer()
                        
                        VStack(alignment: .trailing) {
                            Text("\(Int(score.latencyMs))ms")
                                .font(.caption2)
                                .foregroundColor(.secondary)
                            
                            Text(score.timestamp, style: .time)
                                .font(.caption2)
                                .foregroundColor(.secondary)
                        }
                    }
                    .padding(.vertical, 4)
                    
                    if score.id != client.riskHistory.last?.id {
                        Divider()
                            .background(Color.white.opacity(0.1))
                    }
                }
            }
            .padding()
        }
    }
    
    private var quickScanButton: some View {
        Button {
            showingScanner = true
        } label: {
            HStack {
                Image(systemName: "doc.text.magnifyingglass")
                Text("Quick Scan")
                    .fontWeight(.semibold)
            }
            .frame(maxWidth: .infinity)
            .padding()
            .background(
                LinearGradient(
                    colors: [Color(hex: "00d4ff"), Color(hex: "0066ff")],
                    startPoint: .leading,
                    endPoint: .trailing
                )
            )
            .foregroundColor(.white)
            .cornerRadius(12)
        }
    }
    
    private var codeScannerSheet: some View {
        NavigationStack {
            VStack(spacing: 20) {
                TextEditor(text: $codeToScan)
                    .font(.system(.body, design: .monospaced))
                    .padding()
                    .background(Color(hex: "1a1a2e"))
                    .cornerRadius(12)
                    .frame(minHeight: 200)
                
                Button {
                    Task {
                        await client.scanCode(codeToScan, filename: "QuickScan.swift")
                        showingScanner = false
                        codeToScan = ""
                    }
                } label: {
                    HStack {
                        Image(systemName: "shield.lefthalf.filled")
                        Text("Scan with Guardian")
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color.cyan)
                    .foregroundColor(.black)
                    .cornerRadius(12)
                }
            }
            .padding()
            .background(Color(hex: "0a0a1a"))
            .navigationTitle("Quick Scan")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { showingScanner = false }
                }
            }
        }
        .preferredColorScheme(.dark)
    }
    
    // MARK: - Helpers
    
    private func riskColor(_ risk: Double) -> Color {
        switch risk {
        case 0..<0.3: return .green
        case 0.3..<0.6: return .yellow
        case 0.6..<0.85: return .orange
        default: return .red
        }
    }
    
    private func riskLabel(_ risk: Double) -> String {
        switch risk {
        case 0..<0.3: return "HARMONY"
        case 0.3..<0.6: return "CAUTION"
        case 0.6..<0.85: return "WARNING"
        default: return "CRITICAL"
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
            .background(
                RoundedRectangle(cornerRadius: 16)
                    .fill(.ultraThinMaterial)
                    .overlay(
                        RoundedRectangle(cornerRadius: 16)
                            .stroke(Color.white.opacity(0.1), lineWidth: 1)
                    )
            )
    }
}

struct StatCard: View {
    let title: String
    let value: String
    let icon: String
    let color: Color
    
    var body: some View {
        GlassCard {
            VStack(spacing: 8) {
                Image(systemName: icon)
                    .font(.title2)
                    .foregroundColor(color)
                
                Text(value)
                    .font(.title2)
                    .fontWeight(.bold)
                
                Text(title)
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
            .padding()
            .frame(maxWidth: .infinity)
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
        case 3:
            (a, r, g, b) = (255, (int >> 8) * 17, (int >> 4 & 0xF) * 17, (int & 0xF) * 17)
        case 6:
            (a, r, g, b) = (255, int >> 16, int >> 8 & 0xFF, int & 0xFF)
        case 8:
            (a, r, g, b) = (int >> 24, int >> 16 & 0xFF, int >> 8 & 0xFF, int & 0xFF)
        default:
            (a, r, g, b) = (255, 0, 0, 0)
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

// MARK: - Preview

#Preview {
    VisualDampingDashboard()
}
