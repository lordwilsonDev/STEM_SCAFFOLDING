//
// TimeWarp.swift
// MoIE Fortress - The Yang
//
// TIME WARP: Navigate through your app's state history
//
// YIN: State resets on hot reload
// YANG: Every state change is captured, rewindable, replayable
//
// "What was my app doing 5 minutes ago when it worked?"
// Now you can see.
//
// ==============================================================================

import Foundation
import Combine
import SwiftUI

// MARK: - Time Warp Engine

/// Records and replays application state over time
/// Enables "time travel debugging" - rewind to when things worked
final class TimeWarp: ObservableObject {
    static let shared = TimeWarp()
    
    // MARK: - Configuration
    
    struct Config {
        var maxSnapshots: Int = 100
        var autoSnapshotInterval: TimeInterval = 30
        var captureOnNavigation: Bool = true
        var captureOnStateChange: Bool = true
        var compressionEnabled: Bool = true
    }
    
    var config = Config()
    
    // MARK: - State
    
    @Published private(set) var snapshots: [TimeSnapshot] = []
    @Published private(set) var currentIndex: Int = -1
    @Published private(set) var isReplaying: Bool = false
    
    // Timeline cursor
    @Published var timelineCursor: Date = Date()
    
    private var autoSnapshotTimer: Timer?
    private var cancellables = Set<AnyCancellable>()
    
    private init() {
        startAutoCapture()
    }
    
    // MARK: - Capture
    
    private func startAutoCapture() {
        autoSnapshotTimer = Timer.scheduledTimer(
            withTimeInterval: config.autoSnapshotInterval,
            repeats: true
        ) { [weak self] _ in
            self?.captureSnapshot(trigger: .automatic)
        }
    }
    
    /// Capture current app state
    func captureSnapshot(
        trigger: SnapshotTrigger = .manual,
        label: String? = nil
    ) {
        // Gather state from registered stores
        var stateData: [String: Data] = [:]
        
        for (key, capture) in registeredCaptures {
            if let data = capture() {
                stateData[key] = data
            }
        }
        
        let snapshot = TimeSnapshot(
            id: UUID(),
            timestamp: Date(),
            trigger: trigger,
            label: label,
            stateData: stateData,
            memoryUsage: getMemoryUsage(),
            navigationPath: currentNavigationPath
        )
        
        snapshots.append(snapshot)
        currentIndex = snapshots.count - 1
        
        // Limit snapshots
        if snapshots.count > config.maxSnapshots {
            snapshots.removeFirst()
            currentIndex = snapshots.count - 1
        }
        
        timelineCursor = snapshot.timestamp
    }
    
    // MARK: - State Registration
    
    private var registeredCaptures: [String: () -> Data?] = [:]
    private var registeredRestores: [String: (Data) -> Void] = [:]
    private var currentNavigationPath: [String] = []
    
    /// Register a store for time warp capture/restore
    func register<T: Codable>(
        _ store: T,
        key: String,
        capture: @escaping () -> T,
        restore: @escaping (T) -> Void
    ) {
        registeredCaptures[key] = {
            try? JSONEncoder().encode(capture())
        }
        
        registeredRestores[key] = { data in
            if let value = try? JSONDecoder().decode(T.self, from: data) {
                restore(value)
            }
        }
    }
    
    func updateNavigationPath(_ path: [String]) {
        let pathChanged = currentNavigationPath != path
        currentNavigationPath = path
        
        if pathChanged && config.captureOnNavigation {
            captureSnapshot(trigger: .navigation)
        }
    }
    
    // MARK: - Navigation
    
    /// Go back in time
    func rewind(to index: Int) {
        guard index >= 0 && index < snapshots.count else { return }
        
        isReplaying = true
        currentIndex = index
        
        let snapshot = snapshots[index]
        timelineCursor = snapshot.timestamp
        
        // Restore all registered states
        for (key, data) in snapshot.stateData {
            registeredRestores[key]?(data)
        }
        
        isReplaying = false
    }
    
    /// Rewind by duration
    func rewind(by duration: TimeInterval) {
        let targetTime = Date().addingTimeInterval(-duration)
        
        if let index = snapshots.lastIndex(where: { $0.timestamp <= targetTime }) {
            rewind(to: index)
        }
    }
    
    /// Go to previous snapshot
    func stepBack() {
        if currentIndex > 0 {
            rewind(to: currentIndex - 1)
        }
    }
    
    /// Go to next snapshot
    func stepForward() {
        if currentIndex < snapshots.count - 1 {
            rewind(to: currentIndex + 1)
        }
    }
    
    /// Return to present
    func returnToPresent() {
        if !snapshots.isEmpty {
            rewind(to: snapshots.count - 1)
        }
    }
    
    // MARK: - Queries
    
    /// Find when a particular state existed
    func findSnapshot(where predicate: (TimeSnapshot) -> Bool) -> TimeSnapshot? {
        snapshots.first(where: predicate)
    }
    
    /// Get snapshots in time range
    func snapshots(from start: Date, to end: Date) -> [TimeSnapshot] {
        snapshots.filter { $0.timestamp >= start && $0.timestamp <= end }
    }
    
    /// Get labeled snapshots (checkpoints)
    func checkpoints() -> [TimeSnapshot] {
        snapshots.filter { $0.label != nil }
    }
    
    // MARK: - Comparison
    
    /// Compare current state to a previous snapshot
    func diff(with index: Int) -> StateDiff? {
        guard index >= 0 && index < snapshots.count else { return nil }
        guard let currentSnapshot = snapshots.last else { return nil }
        
        let previousSnapshot = snapshots[index]
        
        var changes: [String: StateChange] = [:]
        
        // Find added/modified keys
        for (key, currentData) in currentSnapshot.stateData {
            if let previousData = previousSnapshot.stateData[key] {
                if currentData != previousData {
                    changes[key] = .modified(from: previousData, to: currentData)
                }
            } else {
                changes[key] = .added(currentData)
            }
        }
        
        // Find removed keys
        for key in previousSnapshot.stateData.keys {
            if currentSnapshot.stateData[key] == nil {
                changes[key] = .removed(previousSnapshot.stateData[key]!)
            }
        }
        
        return StateDiff(
            fromTimestamp: previousSnapshot.timestamp,
            toTimestamp: currentSnapshot.timestamp,
            changes: changes
        )
    }
    
    // MARK: - Helpers
    
    private func getMemoryUsage() -> UInt64 {
        var info = mach_task_basic_info()
        var count = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size)/4
        
        let result = withUnsafeMutablePointer(to: &info) {
            $0.withMemoryRebound(to: integer_t.self, capacity: 1) {
                task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), $0, &count)
            }
        }
        
        return result == KERN_SUCCESS ? info.resident_size : 0
    }
}

// MARK: - Data Types

struct TimeSnapshot: Identifiable {
    let id: UUID
    let timestamp: Date
    let trigger: SnapshotTrigger
    let label: String?
    let stateData: [String: Data]
    let memoryUsage: UInt64
    let navigationPath: [String]
    
    var formattedTime: String {
        timestamp.formatted(.dateTime.hour().minute().second())
    }
}

enum SnapshotTrigger: String, Codable {
    case automatic
    case manual
    case navigation
    case stateChange
    case error
    case checkpoint
}

struct StateDiff {
    let fromTimestamp: Date
    let toTimestamp: Date
    let changes: [String: StateChange]
    
    var hasChanges: Bool { !changes.isEmpty }
    var changeCount: Int { changes.count }
}

enum StateChange {
    case added(Data)
    case modified(from: Data, to: Data)
    case removed(Data)
}

// MARK: - SwiftUI Timeline View

struct TimeWarpTimeline: View {
    @ObservedObject var timeWarp = TimeWarp.shared
    
    var body: some View {
        VStack(spacing: 12) {
            // Timeline header
            HStack {
                Text("⏱️ Time Warp")
                    .font(.headline)
                
                Spacer()
                
                Button(action: { timeWarp.captureSnapshot(trigger: .checkpoint, label: "Checkpoint") }) {
                    Image(systemName: "flag.fill")
                }
                
                Button(action: { timeWarp.returnToPresent() }) {
                    Image(systemName: "arrow.clockwise")
                }
            }
            
            // Timeline scrubber
            if !timeWarp.snapshots.isEmpty {
                GeometryReader { geometry in
                    ZStack(alignment: .leading) {
                        // Track
                        Rectangle()
                            .fill(Color.gray.opacity(0.3))
                            .frame(height: 4)
                        
                        // Snapshots
                        ForEach(Array(timeWarp.snapshots.enumerated()), id: \.element.id) { index, snapshot in
                            Circle()
                                .fill(colorFor(snapshot))
                                .frame(width: 12, height: 12)
                                .offset(x: xPosition(for: index, in: geometry.size.width))
                                .onTapGesture {
                                    timeWarp.rewind(to: index)
                                }
                        }
                        
                        // Current position indicator
                        if timeWarp.currentIndex >= 0 {
                            Circle()
                                .stroke(Color.white, lineWidth: 2)
                                .frame(width: 16, height: 16)
                                .offset(x: xPosition(for: timeWarp.currentIndex, in: geometry.size.width) - 2)
                        }
                    }
                }
                .frame(height: 30)
            }
            
            // Controls
            HStack {
                Button(action: { timeWarp.stepBack() }) {
                    Image(systemName: "backward.frame.fill")
                }
                .disabled(timeWarp.currentIndex <= 0)
                
                Text(timeWarp.snapshots[safe: timeWarp.currentIndex]?.formattedTime ?? "--:--:--")
                    .font(.caption.monospacedDigit())
                    .frame(minWidth: 80)
                
                Button(action: { timeWarp.stepForward() }) {
                    Image(systemName: "forward.frame.fill")
                }
                .disabled(timeWarp.currentIndex >= timeWarp.snapshots.count - 1)
            }
        }
        .padding()
        .background(Color(.systemGray6))
        .cornerRadius(12)
    }
    
    private func xPosition(for index: Int, in width: CGFloat) -> CGFloat {
        guard timeWarp.snapshots.count > 1 else { return width / 2 }
        let fraction = CGFloat(index) / CGFloat(timeWarp.snapshots.count - 1)
        return fraction * (width - 12)
    }
    
    private func colorFor(_ snapshot: TimeSnapshot) -> Color {
        switch snapshot.trigger {
        case .checkpoint: return .orange
        case .error: return .red
        case .navigation: return .blue
        default: return .gray
        }
    }
}

// MARK: - Array Extension

extension Array {
    subscript(safe index: Int) -> Element? {
        indices.contains(index) ? self[index] : nil
    }
}

// MARK: - Preview

#Preview {
    VStack {
        TimeWarpTimeline()
        Spacer()
    }
    .padding()
}
