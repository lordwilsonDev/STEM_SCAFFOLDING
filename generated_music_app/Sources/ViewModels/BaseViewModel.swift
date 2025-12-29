//
// BaseViewModel.swift
// FP-28, FP-30 Mitigations
//

import SwiftUI
import Combine

// FP-28 Mitigation: All state changes on main actor
@MainActor
protocol BaseViewModel: ObservableObject {
    var loadingState: LoadingState { get }
    var errorMessage: String? { get }
}

enum LoadingState {
    case idle
    case loading
    case loaded
    case failed(Error)
}

// FP-30 Mitigation: Type-safe environment
struct AppEnvironment {
    let container: DependencyContainer
    
    static var current: AppEnvironment {
        AppEnvironment(container: .shared)
    }
}

extension EnvironmentValues {
    private struct AppEnvironmentKey: EnvironmentKey {
        static let defaultValue = AppEnvironment.current
    }
    
    var appEnvironment: AppEnvironment {
        get { self[AppEnvironmentKey.self] }
        set { self[AppEnvironmentKey.self] = newValue }
    }
}
