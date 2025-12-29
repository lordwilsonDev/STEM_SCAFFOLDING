//
// VJEPADashboard.swift
// Layer 5: Liquid Glass V-JEPA Semantic Visualization
//
// Displays causal chains, confidence dots, and physical abstractions
//

import SwiftUI

// MARK: - V-JEPA Status Model

@Observable
class VJEPAStatus {
    var meaningVector: MeaningVector = MeaningVector()
    var redDots: Int = 0
    var blueDots: Int = 0
    var stabilizationProgress: Float = 0.0
    
    struct MeaningVector {
        var causalChain: [CausalEvent] = []
        var physicalAbstraction: Float = 0.0
        var confidence: Float = 0.0
        var dampingPrediction: Float = 0.0
        var reasoningTrace: String = ""
    }
    
    struct CausalEvent: Identifiable {
        let id = UUID()
        let timestamp: Date
        let eventType: EventType
        let magnitude: Float
        let description: String
        
        enum EventType: String {
            case vibrationStart = "start"
            case vibrationPeak = "peak"
            case vibrationEnd = "end"
            case resonance = "resonance"
            case damping = "damping"
            case stabilized = "stable"
        }
    }
}

// MARK: - Constants

let MAX_DELTA_HZ: Float = 10.0
let MIN_CONFIDENCE: Float = 0.85

// MARK: - V-JEPA Dashboard View

struct VJEPADashboard: View {
    @State private var vjepa = VJEPAStatus()
    @State private var isSimulating = false
    
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    
                    // Confidence Dots Visualization
                    ConfidenceDotsView(
                        redDots: vjepa.redDots,
                        blueDots: vjepa.blueDots,
                        currentConfidence: vjepa.meaningVector.confidence
                    )
                    
                    // Causal Timeline
                    CausalTimelineView(events: vjepa.meaningVector.causalChain)
                    
                    // Physical Abstraction Gauge
                    PhysicalAbstractionView(
                        stress: vjepa.meaningVector.physicalAbstraction,
                        dampingPrediction: vjepa.meaningVector.dampingPrediction
                    )
                    
                    // Reasoning Trace
                    ReasoningTraceView(trace: vjepa.meaningVector.reasoningTrace)
                    
                    // V-JEPA Principles
                    VJEPAPrinciplesView()
                }
                .padding()
            }
            .navigationTitle("V-JEPA Guardian")
            .toolbar {
                Button(isSimulating ? "Stop" : "Simulate") {
                    isSimulating.toggle()
                }
            }
            .task {
                await pollSemanticRedis()
            }
        }
    }
    
    // MARK: - Redis Polling (Simulated)
    
    func pollSemanticRedis() async {
        while true {
            try? await Task.sleep(nanoseconds: 500_000_000)
            
            guard isSimulating else { continue }
            
            // Simulate V-JEPA semantic processing
            vjepa.meaningVector.physicalAbstraction = Float.random(in: 0.2...0.8)
            vjepa.meaningVector.confidence = min(1.0, vjepa.meaningVector.confidence + Float.random(in: -0.1...0.15))
            vjepa.meaningVector.dampingPrediction = Float.random(in: -8...8)
            
            // Update confidence dots
            if vjepa.meaningVector.confidence >= MIN_CONFIDENCE {
                vjepa.blueDots += 1
            } else {
                vjepa.redDots += 1
            }
            
            // Add causal events
            if Float.random(in: 0...1) > 0.7 {
                let eventTypes: [VJEPAStatus.CausalEvent.EventType] = [.vibrationStart, .vibrationPeak, .resonance, .damping]
                let event = VJEPAStatus.CausalEvent(
                    timestamp: Date(),
                    eventType: eventTypes.randomElement()!,
                    magnitude: Float.random(in: 0.1...0.5),
                    description: "Detected at \(Date().formatted(date: .omitted, time: .standard))"
                )
                vjepa.meaningVector.causalChain.append(event)
                
                // Keep only last 16 events
                if vjepa.meaningVector.causalChain.count > 16 {
                    vjepa.meaningVector.causalChain.removeFirst()
                }
            }
            
            // Update reasoning trace
            vjepa.meaningVector.reasoningTrace = """
            Rotor at 1005.2Hz, vibration=0.18, stress=\(String(format: "%.2f", vjepa.meaningVector.physicalAbstraction)).
            Causal chain: \(vjepa.meaningVector.causalChain.count) events.
            Physical intuition: \(vjepa.meaningVector.physicalAbstraction > 0.6 ? "bearing precession detected" : "nominal operation")
            """
        }
    }
}

// MARK: - Confidence Dots View

struct ConfidenceDotsView: View {
    let redDots: Int
    let blueDots: Int
    let currentConfidence: Float
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("V-JEPA CONFIDENCE")
                    .font(.headline)
                Spacer()
                Text(currentConfidence >= MIN_CONFIDENCE ? "STABILIZED" : "STABILIZING")
                    .font(.caption)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .background(currentConfidence >= MIN_CONFIDENCE ? Color.blue : Color.red)
                    .foregroundColor(.white)
                    .cornerRadius(4)
            }
            
            // Dots visualization
            HStack(spacing: 4) {
                ForEach(0..<10, id: \.self) { i in
                    Circle()
                        .fill(Float(i) / 10.0 < currentConfidence ? Color.blue : Color.red.opacity(0.3))
                        .frame(width: 20, height: 20)
                }
            }
            
            // Stats
            HStack {
                Label("\(redDots)", systemImage: "circle.fill")
                    .foregroundColor(.red)
                Label("\(blueDots)", systemImage: "circle.fill")
                    .foregroundColor(.blue)
                Spacer()
                Text("\(Int(currentConfidence * 100))%")
                    .font(.title2)
                    .fontWeight(.bold)
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - Causal Timeline View

struct CausalTimelineView: View {
    let events: [VJEPAStatus.CausalEvent]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("CAUSAL CHAIN")
                .font(.headline)
            
            if events.isEmpty {
                Text("No causal events detected yet")
                    .foregroundColor(.secondary)
            } else {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 8) {
                        ForEach(events) { event in
                            VStack(spacing: 4) {
                                Image(systemName: iconForEvent(event.eventType))
                                    .foregroundColor(colorForEvent(event.eventType))
                                Text(event.eventType.rawValue)
                                    .font(.caption2)
                                Text(String(format: "%.2f", event.magnitude))
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                            }
                            .frame(width: 60)
                            .padding(.vertical, 8)
                            .background(colorForEvent(event.eventType).opacity(0.1))
                            .cornerRadius(8)
                        }
                    }
                }
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
    
    func iconForEvent(_ type: VJEPAStatus.CausalEvent.EventType) -> String {
        switch type {
        case .vibrationStart: return "play.circle"
        case .vibrationPeak: return "chart.line.uptrend.xyaxis"
        case .vibrationEnd: return "stop.circle"
        case .resonance: return "waveform.path.ecg"
        case .damping: return "arrow.down.circle"
        case .stabilized: return "checkmark.circle"
        }
    }
    
    func colorForEvent(_ type: VJEPAStatus.CausalEvent.EventType) -> Color {
        switch type {
        case .vibrationStart: return .yellow
        case .vibrationPeak: return .red
        case .vibrationEnd: return .green
        case .resonance: return .orange
        case .damping: return .blue
        case .stabilized: return .green
        }
    }
}

// MARK: - Physical Abstraction View

struct PhysicalAbstractionView: View {
    let stress: Float
    let dampingPrediction: Float
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("PHYSICAL ABSTRACTION")
                .font(.headline)
            
            HStack(spacing: 20) {
                // Rotor Stress Gauge
                VStack {
                    Gauge(value: Double(stress), in: 0...1) {
                        Text("Stress")
                    } currentValueLabel: {
                        Text(String(format: "%.0f%%", stress * 100))
                    }
                    .gaugeStyle(.accessoryCircular)
                    .tint(stress > 0.7 ? .red : stress > 0.4 ? .yellow : .green)
                    
                    Text("Rotor Stress")
                        .font(.caption)
                }
                
                // Damping Prediction
                VStack {
                    Text(String(format: "%+.1f Hz", dampingPrediction))
                        .font(.title)
                        .fontWeight(.bold)
                        .foregroundColor(abs(dampingPrediction) <= MAX_DELTA_HZ ? .green : .red)
                    
                    Text("Damping Δ")
                        .font(.caption)
                    
                    Text("MAX: ±\(Int(MAX_DELTA_HZ)) Hz")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - Reasoning Trace View

struct ReasoningTraceView: View {
    let trace: String
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("REASONING TRACE")
                .font(.headline)
            
            Text(trace.isEmpty ? "Awaiting semantic analysis..." : trace)
                .font(.caption)
                .foregroundColor(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

// MARK: - V-JEPA Principles View

struct VJEPAPrinciplesView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("V-JEPA PRINCIPLES")
                .font(.headline)
            
            VStack(alignment: .leading, spacing: 4) {
                PrincipleRow(number: 1, text: "Meaning Over Tokens", active: true)
                PrincipleRow(number: 2, text: "Causal Dynamics", active: true)
                PrincipleRow(number: 3, text: "Confidence Filter ≥85%", active: true)
                PrincipleRow(number: 4, text: "Rotor Harmonics ±10Hz", active: true)
                PrincipleRow(number: 5, text: "Temporal Awareness", active: true)
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .cornerRadius(12)
    }
}

struct PrincipleRow: View {
    let number: Int
    let text: String
    let active: Bool
    
    var body: some View {
        HStack {
            Text("\(number).")
                .font(.caption)
                .foregroundColor(.secondary)
            Text(text)
                .font(.caption)
            Spacer()
            Image(systemName: active ? "checkmark.circle.fill" : "circle")
                .foregroundColor(active ? .green : .gray)
        }
    }
}

// MARK: - Preview

#Preview {
    VJEPADashboard()
}
