//
// HollowShellPattern.swift
// MoIE Fortress
//
// The "Hollow Shell" View Pattern for Hot Reload State Persistence
//
// PROBLEM:
//   When Inject hot-reloads a View, SwiftUI destroys @State/@StateObject
//   if the structural identity changes (e.g., CodeBrain wrapped it in a Group).
//
// SOLUTION:
//   Separate STATE OWNERSHIP from VIEW RENDERING.
//   - Host view owns the state (survives reload)
//   - Impl view renders the UI (gets replaced)
//   - Inject observer lives at the Host level
//
// PATTERN:
//   FeatureView_Host (@StateObject) → FeatureView_Impl (stateless rendering)
//
// ==============================================================================

import SwiftUI
import Combine

#if DEBUG
import Inject // https://github.com/krzysztofzablocki/Inject

// MARK: - Inject Observer Extension

extension View {
    /// Enables hot reload for this view
    /// Place at the TOP of the view hierarchy that should be reloaded
    @ViewBuilder
    func enableInjection() -> some View {
        self
            .onReceive(Inject.observer.objectWillChange) { _ in
                // Force SwiftUI to re-evaluate when Inject signals
            }
    }
}
#else
extension View {
    @ViewBuilder
    func enableInjection() -> some View {
        self
    }
}
#endif

// MARK: - Hollow Shell Protocol

/// Protocol for feature stores that can be preserved across hot reloads
protocol HollowShellStore: ObservableObject {
    /// Called when the view is about to be replaced by hot reload
    /// Use this to snapshot any non-published state
    func prepareForReload()
    
    /// Called after hot reload completes
    /// Use this to restore any transient state
    func didReload()
}

extension HollowShellStore {
    func prepareForReload() {}
    func didReload() {}
}

// MARK: - Example: Counter Feature

/// The State Host - SURVIVES hot reload
struct CounterView_Host: View {
    /// State lives HERE, in the Host, NOT in the Impl
    /// This StateObject survives because CounterView_Host's identity doesn't change
    @StateObject private var store = CounterStore()
    
    #if DEBUG
    @ObserveInjection var inject
    #endif
    
    var body: some View {
        // CounterView_Impl is the "shell" that gets replaced on hot reload
        // The store is passed in, so its data survives
        CounterView_Impl(store: store)
            .enableInjection()
    }
}

/// The Store - Owned by Host, passed to Impl
final class CounterStore: HollowShellStore {
    @Published var count: Int = 0
    @Published var history: [Int] = []
    
    func increment() {
        count += 1
        history.append(count)
    }
    
    func decrement() {
        count -= 1
        history.append(count)
    }
    
    func reset() {
        count = 0
        history.removeAll()
    }
}

/// The Implementation - Gets REPLACED on hot reload
/// This struct is STATELESS - all state comes from the store
struct CounterView_Impl: View {
    /// Use ObservedObject, NOT StateObject - we don't own this
    @ObservedObject var store: CounterStore
    
    var body: some View {
        VStack(spacing: 20) {
            Text("Count: \(store.count)")
                .font(.largeTitle)
                .fontWeight(.bold)
            
            HStack(spacing: 40) {
                Button(action: store.decrement) {
                    Image(systemName: "minus.circle.fill")
                        .font(.title)
                }
                
                Button(action: store.increment) {
                    Image(systemName: "plus.circle.fill")
                        .font(.title)
                }
            }
            
            // Hot reload THIS part - change colors, layout, etc.
            // The count value persists!
            Text("History: \(store.history.map(String.init).joined(separator: " → "))")
                .font(.caption)
                .foregroundColor(.secondary)
            
            Button("Reset", action: store.reset)
                .buttonStyle(.borderedProminent)
        }
        .padding()
    }
}

// MARK: - Example: Complex Feature with Navigation State

/// Complex feature demonstrating nested state preservation
struct SettingsView_Host: View {
    @StateObject private var store = SettingsStore()
    
    #if DEBUG
    @ObserveInjection var inject
    #endif

    var body: some View {
        SettingsView_Impl(store: store)
            .enableInjection()
    }
}

final class SettingsStore: HollowShellStore {
    @Published var username: String = ""
    @Published var notificationsEnabled: Bool = true
    @Published var selectedTab: Int = 0
    @Published var expandedSections: Set<String> = []
    
    // Navigation state - critical to preserve!
    @Published var navigationPath: [SettingsDestination] = []
}

enum SettingsDestination: Hashable {
    case profile
    case notifications
    case privacy
    case about
}

struct SettingsView_Impl: View {
    @ObservedObject var store: SettingsStore
    
    var body: some View {
        NavigationStack(path: $store.navigationPath) {
            List {
                Section("Account") {
                    TextField("Username", text: $store.username)
                    
                    NavigationLink(value: SettingsDestination.profile) {
                        Label("Profile", systemImage: "person.circle")
                    }
                }
                
                Section("Preferences") {
                    Toggle("Notifications", isOn: $store.notificationsEnabled)
                    
                    NavigationLink(value: SettingsDestination.notifications) {
                        Label("Notification Settings", systemImage: "bell")
                    }
                }
            }
            .navigationTitle("Settings")
            .navigationDestination(for: SettingsDestination.self) { destination in
                switch destination {
                case .profile:
                    Text("Profile View - Edit and reload!")
                case .notifications:
                    Text("Notifications View - Edit and reload!")
                case .privacy:
                    Text("Privacy View")
                case .about:
                    Text("About View")
                }
            }
        }
    }
}

// MARK: - Environment Object Pattern (Alternative)

/// For app-wide state, use EnvironmentObject with a shared store
final class AppStore: ObservableObject {
    static let shared = AppStore()
    
    @Published var isLoggedIn: Bool = false
    @Published var currentUser: String? = nil
    @Published var theme: AppTheme = .system
    
    private init() {}
}

enum AppTheme: String, CaseIterable {
    case light, dark, system
}

/// Root view that provides the environment
struct RootView_Host: View {
    @StateObject private var appStore = AppStore.shared
    
    var body: some View {
        RootView_Impl()
            .environmentObject(appStore)
    }
}

struct RootView_Impl: View {
    @EnvironmentObject var appStore: AppStore
    
    #if DEBUG
    @ObserveInjection var inject
    #endif
    
    var body: some View {
        TabView {
            CounterView_Host()
                .tabItem {
                    Label("Counter", systemImage: "number")
                }
            
            SettingsView_Host()
                .tabItem {
                    Label("Settings", systemImage: "gear")
                }
        }
        .enableInjection()
    }
}

// MARK: - Preview

#Preview("Counter") {
    CounterView_Host()
}

#Preview("Settings") {
    SettingsView_Host()
}

#Preview("Root") {
    RootView_Host()
}
