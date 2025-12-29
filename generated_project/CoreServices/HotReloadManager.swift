//
// HotReloadManager.swift
// FP-19 Mitigation: Safe hot reload boundaries
//

#if DEBUG
import Inject

final class HotReloadManager {
    static let shared = HotReloadManager()
    
    private var activeTransactions: Set<String> = []
    private let lock = NSLock()
    
    // FP-19 Mitigation: Only reload when safe
    func canReload(for context: String) -> Bool {
        lock.lock()
        defer { lock.unlock() }
        
        // Don't reload during active transactions
        return !activeTransactions.contains(context)
    }
    
    func beginTransaction(_ context: String) {
        lock.lock()
        defer { lock.unlock() }
        activeTransactions.insert(context)
    }
    
    func endTransaction(_ context: String) {
        lock.lock()
        defer { lock.unlock() }
        activeTransactions.remove(context)
    }
}

// Transaction boundary for hot reload safety
@propertyWrapper
struct HotReloadSafe<T> {
    private let context: String
    private var value: T
    
    init(wrappedValue: T, context: String) {
        self.value = wrappedValue
        self.context = context
    }
    
    var wrappedValue: T {
        get { value }
        set {
            HotReloadManager.shared.beginTransaction(context)
            value = newValue
            HotReloadManager.shared.endTransaction(context)
        }
    }
}
#endif
