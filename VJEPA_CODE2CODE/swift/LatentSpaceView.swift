//
// LatentSpaceView.swift
// V-JEPA Code-to-Code Dashboard
//
// Visualization of the latent space with UMAP projection
// Shows machine health state and anomaly detection
//

import SwiftUI
import Charts

// MARK: - Data Models

struct LatentPoint: Identifiable {
    let id: UUID
    let x: Double
    let y: Double
    let timestamp: Date
    let sensorId: String
    let riskScore: Double
    
    var color: Color {
        switch riskScore {
        case 0..<0.3: return .green
        case 0.3..<0.6: return .yellow
        case 0.6..<0.85: return .orange
        default: return .red
        }
    }
    
    var label: String {
        switch riskScore {
        case 0..<0.3: return "Normal"
        case 0.3..<0.6: return "Caution"
        case 0.6..<0.85: return "Warning"
        default: return "Critical"
        }
    }
}

struct SpectrogramFrame: Identifiable {
    let id = UUID()
    let frequencyBins: [Double]
    let timestamp: Date
}

// MARK: - Main View

struct LatentSpaceView: View {
    @State private var latentPoints: [LatentPoint] = []
    @State private var currentPoint: LatentPoint?
    @State private var spectrogramData: [[Double]] = []
    @State private var isConnected = false
    @State private var cycleCount = 0
    
    private let timer = Timer.publish(every: 0.5, on: .main, in: .common).autoconnect()
    
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    // Connection Status
                    connectionBar
                    
                    // Latent Space Visualization
                    latentSpaceCard
                    
                    // Real-time Spectrogram
                    spectrogramCard
                    
                    // Stats Grid
                    statsGrid
                    
                    // Recent Events
                    recentEventsCard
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
            .navigationTitle("🧠 Latent Space")
            .onReceive(timer) { _ in
                updateData()
            }
            .onAppear {
                generateInitialData()
            }
        }
        .preferredColorScheme(.dark)
    }
    
    // MARK: - Components
    
    private var connectionBar: some View {
        HStack {
            Circle()
                .fill(isConnected ? Color.green : Color.red)
                .frame(width: 10, height: 10)
                .shadow(color: isConnected ? .green : .red, radius: 5)
            
            Text(isConnected ? "Guardian Active" : "Guardian Offline")
                .font(.caption)
                .foregroundColor(.secondary)
            
            Spacer()
            
            Text("Cycle: \(cycleCount)")
                .font(.caption.monospacedDigit())
                .foregroundColor(.secondary)
        }
        .padding(.horizontal)
    }
    
    private var latentSpaceCard: some View {
        GlassCard {
            VStack(alignment: .leading, spacing: 12) {
                HStack {
                    Text("LATENT SPACE (UMAP)")
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .tracking(2)
                    
                    Spacer()
                    
                    if let current = currentPoint {
                        Text(current.label)
                            .font(.caption)
                            .padding(.horizontal, 8)
                            .padding(.vertical, 4)
                            .background(current.color.opacity(0.3))
                            .cornerRadius(8)
                    }
                }
                
                Chart {
                    // Background cluster zones
                    RectangleMark(
                        xStart: .value("X", -1.5),
                        xEnd: .value("X", 0.5),
                        yStart: .value("Y", -1.5),
                        yEnd: .value("Y", 0.5)
                    )
                    .foregroundStyle(.green.opacity(0.1))
                    
                    // Historical points
                    ForEach(latentPoints) { point in
                        PointMark(
                            x: .value("X", point.x),
                            y: .value("Y", point.y)
                        )
                        .foregroundStyle(point.color.opacity(0.6))
                        .symbolSize(20)
                    }
                    
                    // Current point (larger)
                    if let current = currentPoint {
                        PointMark(
                            x: .value("X", current.x),
                            y: .value("Y", current.y)
                        )
                        .foregroundStyle(current.color)
                        .symbolSize(100)
                        .annotation(position: .top) {
                            Text("NOW")
                                .font(.caption2)
                                .foregroundColor(.white)
                        }
                    }
                }
                .chartXScale(domain: -3...3)
                .chartYScale(domain: -3...3)
                .chartXAxis(.hidden)
                .chartYAxis(.hidden)
                .frame(height: 250)
                .overlay(
                    // Axis labels
                    VStack {
                        Text("High Frequency Energy →")
                            .font(.system(size: 8))
                            .foregroundColor(.secondary)
                            .rotationEffect(.degrees(-90))
                            .offset(x: -120)
                        
                        Spacer()
                    }
                )
            }
            .padding()
        }
    }
    
    private var spectrogramCard: some View {
        GlassCard {
            VStack(alignment: .leading, spacing: 12) {
                Text("SPECTROGRAM (LIVE)")
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .tracking(2)
                
                // Spectrogram visualization
                SpectrogramView(data: spectrogramData)
                    .frame(height: 150)
                    .cornerRadius(8)
                
                HStack {
                    Text("0 Hz")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                    
                    Spacer()
                    
                    Text("10 kHz")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }
            .padding()
        }
    }
    
    private var statsGrid: some View {
        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 16) {
            StatCard(
                title: "Latent Dim",
                value: "1024",
                icon: "cube.fill",
                color: .purple
            )
            
            StatCard(
                title: "Frequency",
                value: "20 Hz",
                icon: "waveform.path.ecg",
                color: .cyan
            )
            
            StatCard(
                title: "SEP Signed",
                value: "\(latentPoints.count)",
                icon: "lock.shield.fill",
                color: .green
            )
            
            StatCard(
                title: "Risk",
                value: currentPoint.map { String(format: "%.0f%%", $0.riskScore * 100) } ?? "—",
                icon: "exclamationmark.triangle.fill",
                color: currentPoint?.color ?? .gray
            )
        }
    }
    
    private var recentEventsCard: some View {
        GlassCard {
            VStack(alignment: .leading, spacing: 12) {
                Text("EVENT LOG")
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .tracking(2)
                
                ForEach(latentPoints.suffix(5).reversed()) { point in
                    HStack {
                        Circle()
                            .fill(point.color)
                            .frame(width: 8, height: 8)
                        
                        Text(point.sensorId)
                            .font(.caption)
                        
                        Spacer()
                        
                        Text(point.label)
                            .font(.caption2)
                            .foregroundColor(.secondary)
                        
                        Text(point.timestamp, style: .time)
                            .font(.caption2)
                            .foregroundColor(.secondary)
                    }
                    .padding(.vertical, 2)
                }
            }
            .padding()
        }
    }
    
    // MARK: - Data Generation
    
    private func generateInitialData() {
        isConnected = true
        
        // Generate initial cluster of "normal" points
        for _ in 0..<20 {
            let point = LatentPoint(
                id: UUID(),
                x: Double.random(in: -1...0),
                y: Double.random(in: -1...0),
                timestamp: Date().addingTimeInterval(-Double.random(in: 0...60)),
                sensorId: "vib_sensor_001",
                riskScore: Double.random(in: 0...0.2)
            )
            latentPoints.append(point)
        }
        
        // Generate spectrogram data
        for _ in 0..<32 {
            let frame = (0..<64).map { _ in Double.random(in: 0...1) }
            spectrogramData.append(frame)
        }
        
        currentPoint = latentPoints.last
    }
    
    private func updateData() {
        cycleCount += 1
        
        // Simulate new point
        let drift = Double.random(in: -0.1...0.1)
        let basex = currentPoint?.x ?? 0
        let basey = currentPoint?.y ?? 0
        
        // Occasionally generate an anomaly
        let isAnomaly = Double.random(in: 0...1) < 0.05
        
        let newPoint = LatentPoint(
            id: UUID(),
            x: isAnomaly ? Double.random(in: 1...2.5) : (basex + drift).clamped(to: -2...2),
            y: isAnomaly ? Double.random(in: 1...2.5) : (basey + drift).clamped(to: -2...2),
            timestamp: Date(),
            sensorId: "vib_sensor_001",
            riskScore: isAnomaly ? Double.random(in: 0.7...1.0) : Double.random(in: 0...0.3)
        )
        
        latentPoints.append(newPoint)
        currentPoint = newPoint
        
        // Keep last 50 points
        if latentPoints.count > 50 {
            latentPoints.removeFirst()
        }
        
        // Update spectrogram
        let newFrame = (0..<64).map { _ in Double.random(in: 0...1) }
        spectrogramData.append(newFrame)
        if spectrogramData.count > 32 {
            spectrogramData.removeFirst()
        }
    }
}

// MARK: - Spectrogram View

struct SpectrogramView: View {
    let data: [[Double]]
    
    var body: some View {
        Canvas { context, size in
            guard !data.isEmpty else { return }
            
            let rows = data.first?.count ?? 64
            let cols = data.count
            
            let cellWidth = size.width / CGFloat(cols)
            let cellHeight = size.height / CGFloat(rows)
            
            for (col, frame) in data.enumerated() {
                for (row, value) in frame.enumerated() {
                    let rect = CGRect(
                        x: CGFloat(col) * cellWidth,
                        y: CGFloat(rows - 1 - row) * cellHeight,
                        width: cellWidth + 1,
                        height: cellHeight + 1
                    )
                    
                    let color = spectrogramColor(value)
                    context.fill(Path(rect), with: .color(color))
                }
            }
        }
    }
    
    private func spectrogramColor(_ value: Double) -> Color {
        // Viridis-like colormap
        let v = value.clamped(to: 0...1)
        
        if v < 0.25 {
            return Color(hue: 0.75, saturation: 0.8, brightness: v * 2 + 0.2)
        } else if v < 0.5 {
            return Color(hue: 0.5 + (0.5 - v) * 0.5, saturation: 0.8, brightness: 0.7)
        } else if v < 0.75 {
            return Color(hue: 0.15, saturation: 0.8, brightness: 0.8)
        } else {
            return Color(hue: 0.08, saturation: 0.9, brightness: 0.9)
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

// MARK: - Extensions

extension Comparable {
    func clamped(to range: ClosedRange<Self>) -> Self {
        return min(max(self, range.lowerBound), range.upperBound)
    }
}

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var int: UInt64 = 0
        Scanner(string: hex).scanHexInt64(&int)
        let a, r, g, b: UInt64
        switch hex.count {
        case 3: (a, r, g, b) = (255, (int >> 8) * 17, (int >> 4 & 0xF) * 17, (int & 0xF) * 17)
        case 6: (a, r, g, b) = (255, int >> 16, int >> 8 & 0xFF, int & 0xFF)
        case 8: (a, r, g, b) = (int >> 24, int >> 16 & 0xFF, int >> 8 & 0xFF, int & 0xFF)
        default: (a, r, g, b) = (255, 0, 0, 0)
        }
        self.init(.sRGB, red: Double(r)/255, green: Double(g)/255, blue: Double(b)/255, opacity: Double(a)/255)
    }
}

// MARK: - Preview

#Preview {
    LatentSpaceView()
}
