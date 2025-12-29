//
// OptimizedList.swift
// FP-32 Mitigation: List performance
//

import SwiftUI

// FP-32: Use List for large datasets, LazyVStack for small
struct OptimizedList<Data: RandomAccessCollection, Content: View>: View where Data.Element: Identifiable {
    let data: Data
    let content: (Data.Element) -> Content
    
    private let threshold = 50
    
    var body: some View {
        if data.count > threshold {
            // Large dataset: Use List
            List(data) { item in
                content(item)
                    .id(item.id)  // FP-31: Explicit identity
            }
        } else {
            // Small dataset: LazyVStack for flexibility
            ScrollView {
                LazyVStack {
                    ForEach(data) { item in
                        content(item)
                            .id(item.id)
                    }
                }
            }
        }
    }
}
