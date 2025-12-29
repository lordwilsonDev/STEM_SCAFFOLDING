//
// AxiomLibrary.swift
// MoIE Fortress - The Yang
//
// AXIOM LIBRARY: Catalog of patterns and their inversions
//
// YIN: We invert axioms manually
// YANG: We build a library of inversions for instant application
//
// Every time you invert a pattern, the library learns.
// Next time? One click.
//
// ==============================================================================

import Foundation
import Combine

// MARK: - Axiom Library

/// A growing library of code patterns and their inversions
/// Learns from every transformation you make
final class AxiomLibrary: ObservableObject {
    static let shared = AxiomLibrary()
    
    // MARK: - Published State
    
    @Published private(set) var axioms: [Axiom] = []
    @Published private(set) var recentlyUsed: [UUID] = []
    
    // MARK: - Built-in Axioms
    
    private init() {
        loadBuiltInAxioms()
        loadUserAxioms()
    }
    
    private func loadBuiltInAxioms() {
        axioms = [
            // =====================================================================
            // SWIFT PATTERNS
            // =====================================================================
            
            Axiom(
                name: "Sync → Async",
                category: .concurrency,
                description: "Convert synchronous function to async/await",
                beforePattern: """
                func $NAME$($PARAMS$) -> $RETURN$ {
                    $BODY$
                }
                """,
                afterPattern: """
                func $NAME$($PARAMS$) async throws -> $RETURN$ {
                    $BODY$
                }
                """,
                language: .swift,
                difficulty: .intermediate,
                tags: ["concurrency", "async", "await"]
            ),
            
            Axiom(
                name: "Callback → Async",
                category: .concurrency,
                description: "Convert completion handler to async/await",
                beforePattern: """
                func $NAME$(completion: @escaping (Result<$TYPE$, Error>) -> Void) {
                    $BODY$
                }
                """,
                afterPattern: """
                func $NAME$() async throws -> $TYPE$ {
                    return try await withCheckedThrowingContinuation { continuation in
                        $BODY_ADAPTED$
                    }
                }
                """,
                language: .swift,
                difficulty: .advanced,
                tags: ["concurrency", "callback", "continuation"]
            ),
            
            Axiom(
                name: "Pull → Push (Combine)",
                category: .dataFlow,
                description: "Convert polling to reactive streams",
                beforePattern: """
                Timer.scheduledTimer(withTimeInterval: $INTERVAL$, repeats: true) { _ in
                    let value = $FETCH$
                    $HANDLER$(value)
                }
                """,
                afterPattern: """
                Timer.publish(every: $INTERVAL$, on: .main, in: .common)
                    .autoconnect()
                    .flatMap { _ in $FETCH_PUBLISHER$ }
                    .sink { $HANDLER$($0) }
                    .store(in: &cancellables)
                """,
                language: .swift,
                difficulty: .intermediate,
                tags: ["combine", "reactive", "polling"]
            ),
            
            Axiom(
                name: "@State → @StateObject",
                category: .swiftUI,
                description: "Elevate simple state to managed object",
                beforePattern: """
                struct $VIEW$: View {
                    @State private var $VAR$: $TYPE$ = $DEFAULT$
                """,
                afterPattern: """
                final class $VIEW$Store: ObservableObject {
                    @Published var $VAR$: $TYPE$ = $DEFAULT$
                }

                struct $VIEW$: View {
                    @StateObject private var store = $VIEW$Store()
                """,
                language: .swift,
                difficulty: .beginner,
                tags: ["swiftui", "state", "mvvm"]
            ),
            
            Axiom(
                name: "Optional Chain → Guard",
                category: .errorHandling,
                description: "Convert optional chaining to explicit guard",
                beforePattern: """
                let result = $OBJ$?.$PROP1$?.$PROP2$
                """,
                afterPattern: """
                guard let obj = $OBJ$,
                      let prop1 = obj.$PROP1$,
                      let result = prop1.$PROP2$ else {
                    return nil
                }
                """,
                language: .swift,
                difficulty: .beginner,
                tags: ["optionals", "guard", "safety"]
            ),
            
            Axiom(
                name: "Closure → Async Detached",
                category: .concurrency,
                description: "Fire-and-forget closure to structured concurrency",
                beforePattern: """
                DispatchQueue.global().async {
                    $WORK$
                }
                """,
                afterPattern: """
                Task.detached(priority: .userInitiated) {
                    $WORK$
                }
                """,
                language: .swift,
                difficulty: .beginner,
                tags: ["dispatch", "task", "concurrency"]
            ),
            
            Axiom(
                name: "Delegate → Combine Publisher",
                category: .dataFlow,
                description: "Convert delegate callbacks to publishers",
                beforePattern: """
                protocol $NAME$Delegate: AnyObject {
                    func $NAME$DidUpdate(_ sender: $NAME$, value: $TYPE$)
                }
                """,
                afterPattern: """
                extension $NAME$ {
                    var valuePublisher: AnyPublisher<$TYPE$, Never> {
                        $SUBJECT$.eraseToAnyPublisher()
                    }
                    private var $SUBJECT$ = PassthroughSubject<$TYPE$, Never>()
                }
                """,
                language: .swift,
                difficulty: .advanced,
                tags: ["delegate", "combine", "publisher"]
            ),
            
            Axiom(
                name: "View → Hollow Shell",
                category: .swiftUI,
                description: "Extract state for hot reload persistence",
                beforePattern: """
                struct $VIEW$: View {
                    @State private var $STATES$
                    var body: some View { $BODY$ }
                }
                """,
                afterPattern: """
                struct $VIEW$_Host: View {
                    @StateObject private var store = $VIEW$Store()
                    @ObserveInjection var inject
                    var body: some View {
                        $VIEW$_Impl(store: store).enableInjection()
                    }
                }
                
                struct $VIEW$_Impl: View {
                    @ObservedObject var store: $VIEW$Store
                    var body: some View { $BODY$ }
                }
                """,
                language: .swift,
                difficulty: .intermediate,
                tags: ["swiftui", "inject", "hotreload"]
            ),
            
            // =====================================================================
            // RUST PATTERNS
            // =====================================================================
            
            Axiom(
                name: "Clone → Reference",
                category: .memory,
                description: "Replace cloning with borrowing",
                beforePattern: """
                let copy = data.clone();
                process(copy);
                """,
                afterPattern: """
                process(&data);
                """,
                language: .rust,
                difficulty: .intermediate,
                tags: ["ownership", "borrowing", "performance"]
            ),
            
            Axiom(
                name: "Mutex → RwLock",
                category: .concurrency,
                description: "Allow concurrent reads",
                beforePattern: """
                let data = Arc::new(Mutex::new($INIT$));
                """,
                afterPattern: """
                let data = Arc::new(RwLock::new($INIT$));
                """,
                language: .rust,
                difficulty: .beginner,
                tags: ["sync", "concurrency", "performance"]
            ),
            
            // =====================================================================
            // PYTHON PATTERNS
            // =====================================================================
            
            Axiom(
                name: "Loop → List Comprehension",
                category: .syntax,
                description: "Convert for loop to comprehension",
                beforePattern: """
                result = []
                for $VAR$ in $ITER$:
                    result.append($EXPR$)
                """,
                afterPattern: """
                result = [$EXPR$ for $VAR$ in $ITER$]
                """,
                language: .python,
                difficulty: .beginner,
                tags: ["pythonic", "comprehension", "clean"]
            ),
            
            Axiom(
                name: "Sync → Async (Python)",
                category: .concurrency,
                description: "Convert to async/await",
                beforePattern: """
                def $NAME$($PARAMS$):
                    result = $BLOCKING_CALL$
                    return result
                """,
                afterPattern: """
                async def $NAME$($PARAMS$):
                    result = await asyncio.to_thread($BLOCKING_CALL$)
                    return result
                """,
                language: .python,
                difficulty: .intermediate,
                tags: ["asyncio", "threading", "concurrency"]
            )
        ]
    }
    
    // MARK: - User Axioms
    
    private var userAxiomsURL: URL {
        let appSupport = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        return appSupport.appendingPathComponent("MoIE-Fortress/user_axioms.json")
    }
    
    private func loadUserAxioms() {
        guard FileManager.default.fileExists(atPath: userAxiomsURL.path) else { return }
        
        do {
            let data = try Data(contentsOf: userAxiomsURL)
            let userAxioms = try JSONDecoder().decode([Axiom].self, from: data)
            axioms.append(contentsOf: userAxioms)
        } catch {
            print("Failed to load user axioms: \(error)")
        }
    }
    
    private func saveUserAxioms() {
        let userAxioms = axioms.filter { !$0.isBuiltIn }
        
        do {
            let data = try JSONEncoder().encode(userAxioms)
            try data.write(to: userAxiomsURL)
        } catch {
            print("Failed to save user axioms: \(error)")
        }
    }
    
    // MARK: - Axiom Operations
    
    func addAxiom(_ axiom: Axiom) {
        var newAxiom = axiom
        newAxiom.isBuiltIn = false
        axioms.append(newAxiom)
        saveUserAxioms()
    }
    
    func useAxiom(_ id: UUID) {
        guard let index = axioms.firstIndex(where: { $0.id == id }) else { return }
        
        axioms[index].usageCount += 1
        axioms[index].lastUsed = Date()
        
        recentlyUsed.insert(id, at: 0)
        if recentlyUsed.count > 10 {
            recentlyUsed.removeLast()
        }
    }
    
    // MARK: - Search
    
    func search(_ query: String) -> [Axiom] {
        let lowercased = query.lowercased()
        
        return axioms.filter { axiom in
            axiom.name.lowercased().contains(lowercased) ||
            axiom.description.lowercased().contains(lowercased) ||
            axiom.tags.contains { $0.lowercased().contains(lowercased) }
        }
    }
    
    func axioms(for language: ProgrammingLanguage) -> [Axiom] {
        axioms.filter { $0.language == language }
    }
    
    func axioms(in category: AxiomCategory) -> [Axiom] {
        axioms.filter { $0.category == category }
    }
    
    func mostUsed(limit: Int = 5) -> [Axiom] {
        axioms.sorted { $0.usageCount > $1.usageCount }.prefix(limit).map { $0 }
    }
    
    // MARK: - Pattern Matching (Future: Use V-JEPA)
    
    func suggestAxiom(for code: String) -> Axiom? {
        // Simple keyword matching for now
        // Future: Use V-JEPA semantic matching
        
        if code.contains("completion:") {
            return axioms.first { $0.name == "Callback → Async" }
        }
        
        if code.contains("@State") {
            return axioms.first { $0.name == "@State → @StateObject" }
        }
        
        if code.contains("DispatchQueue") {
            return axioms.first { $0.name == "Closure → Async Detached" }
        }
        
        return nil
    }
}

// MARK: - Data Types

struct Axiom: Identifiable, Codable {
    let id: UUID
    var name: String
    var category: AxiomCategory
    var description: String
    var beforePattern: String
    var afterPattern: String
    var language: ProgrammingLanguage
    var difficulty: Difficulty
    var tags: [String]
    var usageCount: Int
    var lastUsed: Date?
    var isBuiltIn: Bool
    
    init(
        id: UUID = UUID(),
        name: String,
        category: AxiomCategory,
        description: String,
        beforePattern: String,
        afterPattern: String,
        language: ProgrammingLanguage,
        difficulty: Difficulty,
        tags: [String],
        usageCount: Int = 0,
        lastUsed: Date? = nil,
        isBuiltIn: Bool = true
    ) {
        self.id = id
        self.name = name
        self.category = category
        self.description = description
        self.beforePattern = beforePattern
        self.afterPattern = afterPattern
        self.language = language
        self.difficulty = difficulty
        self.tags = tags
        self.usageCount = usageCount
        self.lastUsed = lastUsed
        self.isBuiltIn = isBuiltIn
    }
}

enum AxiomCategory: String, Codable, CaseIterable {
    case concurrency
    case dataFlow
    case errorHandling
    case memory
    case swiftUI
    case syntax
    case architecture
    case performance
    case security
    
    var emoji: String {
        switch self {
        case .concurrency: return "⚡"
        case .dataFlow: return "🔄"
        case .errorHandling: return "🛡️"
        case .memory: return "🧠"
        case .swiftUI: return "📱"
        case .syntax: return "✨"
        case .architecture: return "🏛️"
        case .performance: return "🚀"
        case .security: return "🔐"
        }
    }
}

enum ProgrammingLanguage: String, Codable, CaseIterable {
    case swift
    case rust
    case python
    case typescript
    case javascript
    case go
    
    var emoji: String {
        switch self {
        case .swift: return "🍎"
        case .rust: return "🦀"
        case .python: return "🐍"
        case .typescript: return "💙"
        case .javascript: return "💛"
        case .go: return "🐹"
        }
    }
}

enum Difficulty: String, Codable, CaseIterable {
    case beginner
    case intermediate
    case advanced
    
    var emoji: String {
        switch self {
        case .beginner: return "🟢"
        case .intermediate: return "🟡"
        case .advanced: return "🔴"
        }
    }
}
