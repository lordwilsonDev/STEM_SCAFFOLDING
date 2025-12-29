//
// YangDashboard.swift
// MoIE Fortress - The Yang
//
// UNIFIED DASHBOARD: The command center for all Yang systems
//
// ==============================================================================

import SwiftUI
import Combine

// MARK: - Yang Dashboard View

struct YangDashboard: View {
    @StateObject private var viewModel = YangDashboardViewModel()
    @State private var selectedTab: YangTab = .prophecy
    
    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                // Tab selector
                tabSelector
                
                // Content
                TabView(selection: $selectedTab) {
                    ProphecyView()
                        .tag(YangTab.prophecy)
                    
                    TimeWarpView()
                        .tag(YangTab.timeWarp)
                    
                    IntentJournalView()
                        .tag(YangTab.intent)
                    
                    AxiomLibraryView()
                        .tag(YangTab.axioms)
                    
                    DreamModeView()
                        .tag(YangTab.dream)
                    
                    RitualsView()
                        .tag(YangTab.rituals)
                    
                    SynapticView()
                        .tag(YangTab.synaptic)
                }
                .tabViewStyle(.page(indexDisplayMode: .never))
            }
            .navigationTitle("☯️ Yang Systems")
            .toolbar {
                ToolbarItem(placement: .automatic) {
                    systemStatusIndicator
                }
            }
        }
    }
    
    private var tabSelector: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 12) {
                ForEach(YangTab.allCases, id: \.self) { tab in
                    Button(action: { selectedTab = tab }) {
                        VStack(spacing: 4) {
                            Text(tab.icon)
                                .font(.title2)
                            Text(tab.title)
                                .font(.caption2)
                        }
                        .padding(.horizontal, 12)
                        .padding(.vertical, 8)
                        .background(selectedTab == tab ? Color.accentColor.opacity(0.2) : Color.clear)
                        .cornerRadius(8)
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(.horizontal)
        }
        .padding(.vertical, 8)
        .background(Color(.systemGray6))
    }
    
    private var systemStatusIndicator: some View {
        HStack(spacing: 4) {
            Circle()
                .fill(viewModel.isHealthy ? Color.green : Color.red)
                .frame(width: 8, height: 8)
            
            Text(viewModel.isHealthy ? "Systems Online" : "Degraded")
                .font(.caption)
        }
    }
}

enum YangTab: String, CaseIterable {
    case prophecy, timeWarp, intent, axioms, dream, rituals, synaptic
    
    var title: String {
        switch self {
        case .prophecy: return "Oracle"
        case .timeWarp: return "TimeWarp"
        case .intent: return "Intent"
        case .axioms: return "Axioms"
        case .dream: return "Dream"
        case .rituals: return "Rituals"
        case .synaptic: return "Bridge"
        }
    }
    
    var icon: String {
        switch self {
        case .prophecy: return "🔮"
        case .timeWarp: return "⏱️"
        case .intent: return "📔"
        case .axioms: return "📚"
        case .dream: return "💤"
        case .rituals: return "🔄"
        case .synaptic: return "🧬"
        }
    }
}

// MARK: - ViewModel

@MainActor
final class YangDashboardViewModel: ObservableObject {
    @Published var isHealthy = true
    
    init() {
        checkSystemHealth()
    }
    
    func checkSystemHealth() {
        Task {
            let status = await SynapticBridge.shared.getServiceStatus()
            isHealthy = status.values.contains(true)
        }
    }
}

// MARK: - Prophecy View

struct ProphecyView: View {
    @ObservedObject var oracle = SystemOracle.shared
    
    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                // Memory Prediction
                if let prediction = oracle.memoryPrediction {
                    PredictionCard(
                        title: "⚠️ Memory Warning",
                        detail: prediction.recommendation,
                        time: prediction.predictedCriticalTime,
                        severity: .warning
                    )
                }
                
                // Risk Meters
                HStack(spacing: 16) {
                    RiskMeter(
                        title: "State Corruption",
                        value: oracle.stateCorruptionRisk
                    )
                    
                    RiskMeter(
                        title: "Crash Probability",
                        value: oracle.nextCrashProbability
                    )
                }
                
                // No predictions status
                if oracle.memoryPrediction == nil {
                    ContentUnavailableView(
                        "All Systems Nominal",
                        systemImage: "checkmark.shield.fill",
                        description: Text("No issues predicted")
                    )
                }
            }
            .padding()
        }
    }
}

struct PredictionCard: View {
    enum Severity { case info, warning, critical }
    
    let title: String
    let detail: String
    let time: Date
    let severity: Severity
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(title)
                    .font(.headline)
                Spacer()
                Text(time, style: .relative)
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            
            Text(detail)
                .font(.subheadline)
                .foregroundColor(.secondary)
        }
        .padding()
        .background(backgroundColor)
        .cornerRadius(12)
    }
    
    private var backgroundColor: Color {
        switch severity {
        case .info: return Color.blue.opacity(0.1)
        case .warning: return Color.orange.opacity(0.1)
        case .critical: return Color.red.opacity(0.1)
        }
    }
}

struct RiskMeter: View {
    let title: String
    let value: Double
    
    var body: some View {
        VStack(spacing: 8) {
            Text(title)
                .font(.caption)
                .foregroundColor(.secondary)
            
            ZStack {
                Circle()
                    .stroke(Color.gray.opacity(0.3), lineWidth: 8)
                
                Circle()
                    .trim(from: 0, to: value)
                    .stroke(colorForValue, style: StrokeStyle(lineWidth: 8, lineCap: .round))
                    .rotationEffect(.degrees(-90))
                
                Text("\(Int(value * 100))%")
                    .font(.title3.bold())
            }
            .frame(width: 80, height: 80)
        }
        .padding()
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
    
    private var colorForValue: Color {
        if value < 0.3 { return .green }
        if value < 0.7 { return .orange }
        return .red
    }
}

// MARK: - Time Warp View

struct TimeWarpView: View {
    @ObservedObject var timeWarp = TimeWarp.shared
    
    var body: some View {
        VStack(spacing: 16) {
            TimeWarpTimeline()
            
            if let current = timeWarp.snapshots[safe: timeWarp.currentIndex] {
                SnapshotDetailView(snapshot: current)
            }
            
            Spacer()
        }
        .padding()
    }
}

struct SnapshotDetailView: View {
    let snapshot: TimeSnapshot
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(snapshot.formattedTime)
                    .font(.headline)
                
                if let label = snapshot.label {
                    Text(label)
                        .font(.caption)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 2)
                        .background(Color.orange.opacity(0.2))
                        .cornerRadius(4)
                }
                
                Spacer()
                
                Text(snapshot.trigger.rawValue)
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            
            HStack {
                Label("\(snapshot.stateData.count) stores", systemImage: "cylinder")
                Spacer()
                Label(ByteCountFormatter.string(fromByteCount: Int64(snapshot.memoryUsage), countStyle: .memory), systemImage: "memorychip")
            }
            .font(.caption)
            .foregroundColor(.secondary)
        }
        .padding()
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
}

// MARK: - Intent Journal View

struct IntentJournalView: View {
    @ObservedObject var journal = IntentJournal.shared
    @State private var searchQuery = ""
    
    var body: some View {
        VStack(spacing: 0) {
            // Search
            HStack {
                Image(systemName: "magnifyingglass")
                TextField("Why did I...", text: $searchQuery)
                    .textFieldStyle(.plain)
            }
            .padding()
            .background(Color(.systemGray6))
            
            // Entries
            List {
                ForEach(filteredEntries) { entry in
                    IntentEntryRow(entry: entry)
                }
            }
            .listStyle(.plain)
        }
    }
    
    private var filteredEntries: [IntentEntry] {
        if searchQuery.isEmpty {
            return Array(journal.entries.suffix(50).reversed())
        }
        return journal.search(searchQuery)
    }
}

struct IntentEntryRow: View {
    let entry: IntentEntry
    
    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Text(entry.intent.emoji)
                .font(.title2)
            
            VStack(alignment: .leading, spacing: 4) {
                Text(entry.description)
                    .font(.body)
                
                HStack {
                    Text(entry.timestamp, style: .relative)
                    if let file = entry.file?.components(separatedBy: "/").last {
                        Text("• \(file)")
                    }
                }
                .font(.caption)
                .foregroundColor(.secondary)
            }
        }
        .padding(.vertical, 4)
    }
}

// MARK: - Axiom Library View

struct AxiomLibraryView: View {
    @ObservedObject var library = AxiomLibrary.shared
    @State private var selectedLanguage: ProgrammingLanguage?
    @State private var selectedCategory: AxiomCategory?
    
    var body: some View {
        VStack(spacing: 0) {
            // Filters
            ScrollView(.horizontal, showsIndicators: false) {
                HStack {
                    ForEach(ProgrammingLanguage.allCases, id: \.self) { lang in
                        FilterChip(
                            title: "\(lang.emoji) \(lang.rawValue.capitalized)",
                            isSelected: selectedLanguage == lang
                        ) {
                            selectedLanguage = selectedLanguage == lang ? nil : lang
                        }
                    }
                }
                .padding(.horizontal)
            }
            .padding(.vertical, 8)
            
            // Axioms
            List {
                ForEach(filteredAxioms) { axiom in
                    AxiomRow(axiom: axiom)
                }
            }
            .listStyle(.plain)
        }
    }
    
    private var filteredAxioms: [Axiom] {
        var result = library.axioms
        
        if let lang = selectedLanguage {
            result = result.filter { $0.language == lang }
        }
        
        if let cat = selectedCategory {
            result = result.filter { $0.category == cat }
        }
        
        return result
    }
}

struct FilterChip: View {
    let title: String
    let isSelected: Bool
    let action: () -> Void
    
    var body: some View {
        Button(action: action) {
            Text(title)
                .font(.caption)
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .background(isSelected ? Color.accentColor : Color(.systemGray5))
                .foregroundColor(isSelected ? .white : .primary)
                .cornerRadius(16)
        }
        .buttonStyle(.plain)
    }
}

struct AxiomRow: View {
    let axiom: Axiom
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(axiom.category.emoji)
                Text(axiom.name)
                    .font(.headline)
                Spacer()
                Text(axiom.difficulty.emoji)
            }
            
            Text(axiom.description)
                .font(.caption)
                .foregroundColor(.secondary)
            
            HStack {
                ForEach(axiom.tags.prefix(3), id: \.self) { tag in
                    Text(tag)
                        .font(.caption2)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(Color(.systemGray5))
                        .cornerRadius(4)
                }
            }
        }
        .padding(.vertical, 4)
    }
}

// MARK: - Dream Mode View

struct DreamModeView: View {
    @ObservedObject var dreamMode = DreamMode.shared
    
    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                // Status
                HStack {
                    VStack(alignment: .leading) {
                        Text(dreamMode.isDreaming ? "💤 Dreaming..." : "👁️ Awake")
                            .font(.title2.bold())
                        
                        if let session = dreamMode.lastDreamSession {
                            Text("Last dream: \(session.startTime, style: .relative)")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                    }
                    
                    Spacer()
                    
                    if dreamMode.isDreaming {
                        ProgressView()
                    }
                }
                .padding()
                .background(Color(.systemGray6))
                .cornerRadius(12)
                
                // Insights
                if !dreamMode.insights.isEmpty {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("💡 Insights")
                            .font(.headline)
                        
                        ForEach(dreamMode.insights) { insight in
                            InsightCard(insight: insight) {
                                dreamMode.dismissInsight(insight.id)
                            }
                        }
                    }
                }
                
                // Pre-warmed completions count
                HStack {
                    Image(systemName: "bolt.fill")
                    Text("\(dreamMode.prewarmedCompletions.count) completions pre-warmed")
                    Spacer()
                }
                .padding()
                .background(Color.green.opacity(0.1))
                .cornerRadius(8)
            }
            .padding()
        }
    }
}

struct InsightCard: View {
    let insight: DreamInsight
    let onDismiss: () -> Void
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(insight.title)
                    .font(.subheadline.bold())
                Spacer()
                Button(action: onDismiss) {
                    Image(systemName: "xmark")
                        .font(.caption)
                }
            }
            
            Text(insight.detail)
                .font(.caption)
                .foregroundColor(.secondary)
            
            if let action = insight.actionable {
                Text("💡 \(action)")
                    .font(.caption)
                    .foregroundColor(.accentColor)
            }
        }
        .padding()
        .background(Color(.systemGray6))
        .cornerRadius(8)
    }
}

// MARK: - Rituals View

struct RitualsView: View {
    @ObservedObject var engine = RitualEngine.shared
    
    var body: some View {
        List {
            if let running = engine.currentlyRunning {
                Section("Running") {
                    RitualRow(ritual: running, isRunning: true)
                }
            }
            
            Section("Rituals") {
                ForEach(engine.rituals) { ritual in
                    RitualRow(ritual: ritual, isRunning: false) {
                        Task {
                            try? await engine.execute(ritual)
                        }
                    }
                }
            }
            
            if !engine.suggestedRituals.isEmpty {
                Section("Suggested") {
                    ForEach(engine.suggestedRituals) { suggestion in
                        Button(action: { engine.createRitualFromSuggestion(suggestion) }) {
                            VStack(alignment: .leading) {
                                Text(suggestion.name)
                                Text("\(suggestion.frequency) occurrences detected")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }
                        }
                    }
                }
            }
        }
    }
}

struct RitualRow: View {
    let ritual: Ritual
    let isRunning: Bool
    var onRun: (() -> Void)?
    
    var body: some View {
        HStack {
            VStack(alignment: .leading) {
                Text(ritual.name)
                    .font(.headline)
                Text(ritual.description)
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            
            Spacer()
            
            if isRunning {
                ProgressView()
            } else if let onRun = onRun {
                Button("Run", action: onRun)
                    .buttonStyle(.bordered)
            }
        }
    }
}

// MARK: - Synaptic Bridge View

struct SynapticView: View {
    @State private var serviceStatus: [AIService: Bool] = [:]
    
    var body: some View {
        List {
            Section("Services") {
                ForEach(AIService.allCases, id: \.self) { service in
                    HStack {
                        Text(service.displayName)
                        Spacer()
                        Circle()
                            .fill(serviceStatus[service] == true ? Color.green : Color.red)
                            .frame(width: 12, height: 12)
                        Text(serviceStatus[service] == true ? "Online" : "Offline")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
            }
        }
        .task {
            serviceStatus = await SynapticBridge.shared.getServiceStatus()
        }
        .refreshable {
            serviceStatus = await SynapticBridge.shared.getServiceStatus()
        }
    }
}

// MARK: - Preview

#Preview {
    YangDashboard()
}
