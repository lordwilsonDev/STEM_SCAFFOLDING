//
// SafeView.swift
// FP-29, FP-31, FP-33 Mitigations
//

import SwiftUI

// FP-29 Mitigation: View update detection
@MainActor
protocol SafeView: View {
    var updateCount: Int { get }
}

extension SafeView {
    func validateUpdates() -> some View {
        self.onAppear {
            #if DEBUG
            if updateCount > 100 {
                assertionFailure("Infinite view update detected! Count: \(updateCount)")
            }
            #endif
        }
    }
}

// FP-31 Mitigation: Explicit view identity
struct IdentifiableView<Content: View>: View {
    let id: String
    let content: Content
    
    init(id: String, @ViewBuilder content: () -> Content) {
        self.id = id
        self.content = content()
    }
    
    var body: some View {
        content
            .id(id)  // Explicit identity
    }
}

// FP-33 Mitigation: Safe animation state
@MainActor
final class AnimationState: ObservableObject {
    @Published private(set) var isAnimating = false
    
    func withAnimation<T>(_ animation: Animation, _ action: () -> T) -> T {
        guard !isAnimating else {
            // FP-33: Prevent animation interruption
            return action()
        }
        
        isAnimating = true
        defer {
            Task { @MainActor in
                try? await Task.sleep(nanoseconds: 500_000_000) // 0.5s
                isAnimating = false
            }
        }
        
        return SwiftUI.withAnimation(animation, action)
    }
}
