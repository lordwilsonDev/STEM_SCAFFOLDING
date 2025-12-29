//
// FortressShell.swift
// MoIE Fortress - Production Implementation
//
// THE HOLLOW SHELL PATTERN - Production Grade
//
// This is the complete implementation of the pattern described in the
// MoIE Fortress whitepaper. It provides:
//
// 1. Identity/Implementation separation for hot reload survival
// 2. Environment-based state injection (no singletons)
// 3. Automatic state serialization on injection events
// 4. Visual regression detection hooks (V-JEPA ready)
//
// ==============================================================================

import SwiftUI
import Combine

#if DEBUG
import Inject
#endif

// MARK: - Protocol: Restorable State

/// Protocol for states that can be serialized and restored.
/// Solves: Context Switching, State Loss, Session Continuity
public protocol RestorableState: ObservableObject, Codable {
    /// Unique identifier for this state
    static var stateKey: String { get }
    
    /// Encode current state to data
    func encode() throws -> Data
    
    /// Decode state from data
    static func decode(from data: Data) throws -> Self
}

extension RestorableState {
    public func encode() throws -> Data {
        try JSONEncoder().encode(self)
    }
    
    public static func decode(from data: Data) throws -> Self {
        try JSONDecoder().decode(Self.self, from: data)
    }
}

// MARK: - The Axiom State Keeper

/// Central state management with automatic persistence.
/// 
/// Usage:
/// ```
/// @StateObject private var axiom = AxiomStateKeeper()
/// ```
public final class AxiomStateKeeper: ObservableObject {
    
    // MARK: - Core Application State
    
    /// Conversation history with the AI
    @Published public var conversationHistory: [ChatMessage] = []
    
    /// Current draft message being composed
    @Published public var currentDraft: String = ""
    
    /// Currently active file context
    @Published public var activeFileContext: FileContext?
    
    /// Navigation path for deep linking
    @Published public var navigationPath: [NavigationItem] = []
    
    /// User preferences
    @Published public var preferences: UserPreferences = UserPreferences()
    
    /// Processing state
    @Published public var isProcessing: Bool = false
    
    /// Last error message
    @Published public var lastError: String?
    
    // MARK: - Internal
    
    private let storageKey = "com.moie.fortress.axiom.state"
    private var cancellables = Set<AnyCancellable>()
    private let persistenceQueue = DispatchQueue(label: "com.moie.axiom.persistence", qos: .background)
    
    // MARK: - Initialization
    
    public init() {
        // Restore previous state
        restore()
        
        // Subscribe to injection notifications
        #if DEBUG
        NotificationCenter.default.publisher(for: Notification.Name("INJECTION_BUNDLE_NOTIFICATION"))
            .sink { [weak self] _ in
                self?.onInjectionEvent()
            }
            .store(in: &cancellables)
        #endif
        
        // Auto-save on significant changes
        setupAutoSave()
        
        // Subscribe to app lifecycle
        #if os(macOS)
        NotificationCenter.default.publisher(for: NSApplication.willResignActiveNotification)
            .sink { [weak self] _ in
                self?.snapshot()
            }
            .store(in: &cancellables)
        #else
        NotificationCenter.default.publisher(for: UIApplication.willResignActiveNotification)
            .sink { [weak self] _ in
                self?.snapshot()
            }
            .store(in: &cancellables)
        #endif
    }
    
    // MARK: - Injection Event Handler
    
    private func onInjectionEvent() {
        // Called when InjectionIII reloads code
        print("🔥 Injection event - state preserved")
        
        // Optionally trigger a snapshot
        snapshot()
    }
    
    // MARK: - Auto-Save
    
    private func setupAutoSave() {
        // Save when conversation changes
        $conversationHistory
            .debounce(for: .seconds(2), scheduler: persistenceQueue)
            .sink { [weak self] _ in
                self?.snapshot()
            }
            .store(in: &cancellables)
        
        // Save when preferences change
        $preferences
            .debounce(for: .seconds(1), scheduler: persistenceQueue)
            .sink { [weak self] _ in
                self?.snapshot()
            }
            .store(in: &cancellables)
    }
    
    // MARK: - Persistence
    
    /// Manually trigger a state snapshot
    public func snapshot() {
        persistenceQueue.async { [weak self] in
            self?.saveState()
        }
    }
    
    private func saveState() {
        do {
            let state = PersistedState(
                conversationHistory: conversationHistory,
                currentDraft: currentDraft,
                navigationPath: navigationPath,
                preferences: preferences,
                savedAt: Date()
            )
            
            let data = try JSONEncoder().encode(state)
            try data.write(to: persistenceURL)
            
        } catch {
            print("❌ Failed to save state: \(error)")
        }
    }
    
    private func restore() {
        guard FileManager.default.fileExists(atPath: persistenceURL.path) else {
            print("📭 No previous state to restore")
            return
        }
        
        do {
            let data = try Data(contentsOf: persistenceURL)
            let state = try JSONDecoder().decode(PersistedState.self, from: data)
            
            // Restore on main thread
            DispatchQueue.main.async {
                self.conversationHistory = state.conversationHistory
                self.currentDraft = state.currentDraft
                self.navigationPath = state.navigationPath
                self.preferences = state.preferences
            }
            
            print("✅ State restored (\(state.conversationHistory.count) messages)")
            
        } catch {
            print("❌ Failed to restore state: \(error)")
        }
    }
    
    private var persistenceURL: URL {
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first!
        return dir.appendingPathComponent("axiom_state.json")
    }
    
    // MARK: - State Mutations
    
    /// Add a message to conversation history
    public func addMessage(_ message: ChatMessage) {
        conversationHistory.append(message)
    }
    
    /// Clear conversation history
    public func clearConversation() {
        conversationHistory = []
        currentDraft = ""
    }
    
    /// Navigate to an item
    public func navigate(to item: NavigationItem) {
        navigationPath.append(item)
    }
    
    /// Pop navigation
    public func navigateBack() {
        if !navigationPath.isEmpty {
            navigationPath.removeLast()
        }
    }
}

// MARK: - Persisted State Container

private struct PersistedState: Codable {
    let conversationHistory: [ChatMessage]
    let currentDraft: String
    let navigationPath: [NavigationItem]
    let preferences: UserPreferences
    let savedAt: Date
}

// MARK: - Data Types

public struct ChatMessage: Identifiable, Codable, Equatable {
    public let id: UUID
    public let role: Role
    public let content: String
    public let timestamp: Date
    public var isStreaming: Bool
    
    public enum Role: String, Codable {
        case user
        case assistant
        case system
    }
    
    public init(
        id: UUID = UUID(),
        role: Role,
        content: String,
        timestamp: Date = Date(),
        isStreaming: Bool = false
    ) {
        self.id = id
        self.role = role
        self.content = content
        self.timestamp = timestamp
        self.isStreaming = isStreaming
    }
}

public struct FileContext: Codable, Equatable {
    public let path: String
    public let content: String
    public let language: String
    public let contentHash: String
    
    public init(path: String, content: String, language: String) {
        self.path = path
        self.content = content
        self.language = language
        self.contentHash = content.hashValue.description
    }
}

public enum NavigationItem: Codable, Hashable {
    case chat
    case settings
    case file(path: String)
    case custom(id: String)
}

public struct UserPreferences: Codable, Equatable {
    public var theme: Theme = .system
    public var fontSize: Int = 14
    public var hotReloadEnabled: Bool = true
    public var autoSaveEnabled: Bool = true
    public var maxHistoryItems: Int = 100
    
    public enum Theme: String, Codable {
        case light, dark, system
    }
}

// MARK: - The Fortress Shell

/// The Hollow Shell container for hot-reload-safe views.
///
/// The Shell provides:
/// 1. Injection observer (triggers reload)
/// 2. State injection from environment
/// 3. View invalidation on reload
///
/// Usage:
/// ```
/// FortressShell {
///     MyContentView()
/// }
/// .environmentObject(axiomStateKeeper)
/// ```
public struct FortressShell<Content: View>: View {
    
    #if DEBUG
    @ObservedObject private var injectionObserver = Inject.observer
    #endif
    
    @EnvironmentObject private var axiom: AxiomStateKeeper
    
    private let contentBuilder: () -> Content
    
    public init(@ViewBuilder content: @escaping () -> Content) {
        self.contentBuilder = content
    }
    
    public var body: some View {
        contentBuilder()
            .environmentObject(axiom)
            #if DEBUG
            .enableInjection()
            #endif
    }
}

// MARK: - View Extensions

public extension View {
    /// Wrap a view in the Fortress Shell pattern
    func fortressShell() -> some View {
        FortressShell { self }
    }
}

// MARK: - Fortress Host Pattern

/// A convenience wrapper for the Host/Impl pattern.
///
/// Usage:
/// ```
/// struct MyView_Host: View {
///     @StateObject private var store = MyStore()
///     var body: some View {
///         FortressHost(store: store) { store in
///             MyView_Impl(store: store)
///         }
///     }
/// }
/// ```
public struct FortressHost<Store: ObservableObject, Content: View>: View {
    
    #if DEBUG
    @ObservedObject private var injectionObserver = Inject.observer
    #endif
    
    @ObservedObject private var store: Store
    private let contentBuilder: (Store) -> Content
    
    public init(
        store: Store,
        @ViewBuilder content: @escaping (Store) -> Content
    ) {
        self.store = store
        self.contentBuilder = content
    }
    
    public var body: some View {
        contentBuilder(store)
            #if DEBUG
            .enableInjection()
            #endif
    }
}

// MARK: - Visual Snapshot (V-JEPA Preparation)

/// Protocol for views that support visual regression detection
public protocol VisuallyVerifiable: View {
    /// Capture a visual snapshot for comparison
    func captureSnapshot() -> Data?
    
    /// Golden master identifier for this view
    var snapshotIdentifier: String { get }
}

/// Visual Verifier for V-JEPA integration
public final class VisualVerifier: ObservableObject {
    public static let shared = VisualVerifier()
    
    @Published public var lastSnapshot: Data?
    @Published public var regressionDetected: Bool = false
    
    private let snapshotDir: URL
    
    private init() {
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first!
        snapshotDir = docs.appendingPathComponent("visual_snapshots", isDirectory: true)
        try? FileManager.default.createDirectory(at: snapshotDir, withIntermediateDirectories: true)
    }
    
    /// Save a golden master snapshot
    public func saveGoldenMaster(id: String, snapshot: Data) {
        let url = snapshotDir.appendingPathComponent("\(id)_golden.png")
        try? snapshot.write(to: url)
    }
    
    /// Compare snapshot against golden master
    public func verify(id: String, snapshot: Data) -> Bool {
        let goldenURL = snapshotDir.appendingPathComponent("\(id)_golden.png")
        
        guard let goldenData = try? Data(contentsOf: goldenURL) else {
            // No golden master - save this as the master
            saveGoldenMaster(id: id, snapshot: snapshot)
            return true
        }
        
        // Simple byte comparison (V-JEPA would use embedding comparison)
        let match = goldenData == snapshot
        
        if !match {
            regressionDetected = true
            lastSnapshot = snapshot
        }
        
        return match
    }
}

// MARK: - Preview

#if DEBUG
struct FortressShell_Previews: PreviewProvider {
    static var previews: some View {
        FortressShell {
            VStack {
                Text("MoIE Fortress")
                    .font(.title)
                Text("Hot Reload Ready")
                    .foregroundColor(.green)
            }
        }
        .environmentObject(AxiomStateKeeper())
    }
}
#endif
