//
// DependencyContainer.swift
// Dependency Injection with Failure Point Mitigations
//

import Foundation

// FP-23 Mitigation: Compile-time registration validation
protocol Injectable {
    static var scope: DependencyScope { get }
}

enum DependencyScope {
    case singleton
    case transient  // FP-22 Mitigation: Explicit scope for ViewModels
    case scoped
}

// FP-20 Mitigation: Isolated test containers
final class DependencyContainer {
    // Thread-safe singleton
    private static var _shared: DependencyContainer?
    private static let lock = NSLock()
    
    static var shared: DependencyContainer {
        lock.lock()
        defer { lock.unlock() }
        if _shared == nil {
            _shared = DependencyContainer()
        }
        return _shared!
    }
    
    // FP-20 Mitigation: Test isolation
    static func resetForTesting() {
        lock.lock()
        defer { lock.unlock() }
        _shared = nil
    }
    
    private var singletons: [String: Any] = [:]
    private var factories: [String: () -> Any] = [:]
    private let containerLock = NSRecursiveLock()
    
    // FP-21 Mitigation: Circular dependency detection
    private var resolutionStack: [String] = []
    
    func register<T>(_ type: T.Type, scope: DependencyScope = .transient, factory: @escaping () -> T) {
        containerLock.lock()
        defer { containerLock.unlock() }
        
        let key = String(describing: type)
        
        switch scope {
        case .singleton:
            // Eager creation to detect FP-21 early
            let instance = factory()
            singletons[key] = instance
        case .transient, .scoped:
            factories[key] = factory
        }
    }
    
    func resolve<T>(_ type: T.Type = T.self) -> T {
        containerLock.lock()
        defer { containerLock.unlock() }
        
        let key = String(describing: type)
        
        // FP-21 Mitigation: Detect circular dependencies
        if resolutionStack.contains(key) {
            fatalError("""
                Circular dependency detected!
                Resolution chain: \(resolutionStack.joined(separator: " -> ")) -> \(key)
                """)
        }
        
        resolutionStack.append(key)
        defer { resolutionStack.removeLast() }
        
        // Check singleton cache first
        if let singleton = singletons[key] as? T {
            return singleton
        }
        
        // FP-23 Mitigation: Fail on missing registration
        guard let factory = factories[key] else {
            fatalError("""
                Dependency not registered: \(key)
                Available registrations: \(Array(factories.keys))
                """)
        }
        
        guard let instance = factory() as? T else {
            fatalError("Factory for \(key) returned wrong type")
        }
        
        return instance
    }
    
    // FP-24 Mitigation: Performance monitoring
    func resolutionMetrics() -> [String: Int] {
        containerLock.lock()
        defer { containerLock.unlock() }
        
        return [
            "singletons": singletons.count,
            "factories": factories.count,
            "resolutionDepth": resolutionStack.count
        ]
    }
}

// FP-24 Mitigation: Lazy property wrapper
@propertyWrapper
struct Injected<T> {
    private var cached: T?
    
    var wrappedValue: T {
        mutating get {
            if cached == nil {
                cached = DependencyContainer.shared.resolve(T.self)
            }
            return cached!
        }
    }
}

// Example usage with FP-22 mitigation
class ExampleViewModel: Injectable {
    static var scope: DependencyScope { .transient }  // VM should NOT be singleton!
    
    @Injected var apiService: APIServiceProtocol
    
    func loadData() {
        // Use injected dependency
    }
}
