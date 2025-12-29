//
// ChatView.swift
// Main chat interface with all UI failure point mitigations
//

import SwiftUI

struct ChatView: View {
    @StateObject private var viewModel = ChatViewModel()
    @State private var scrollProxy: ScrollViewProxy?
    
    var body: some View {
        VStack(spacing: 0) {
            // Header
            headerView
            
            // Messages
            messageListView
            
            // Input
            inputView
        }
        .background(Color(uiColor: .systemGroupedBackground))
        .navigationTitle("AI Chat")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Menu {
                    Button("Clear Chat", role: .destructive) {
                        viewModel.clearChat()
                    }
                    
                    Button("Check Model Status") {
                        Task {
                            await viewModel.checkModelStatus()
                        }
                    }
                    
                    Button("View Tool History") {
                        // TODO: Show tool execution history
                    }
                } label: {
                    Image(systemName: "ellipsis.circle")
                }
            }
        }
        .sheet(item: $viewModel.mcpManager.permissionManager.pendingRequest) { request in
            MCPPermissionSheet(request: request)
        }
        .task {
            await viewModel.checkModelStatus()
        }
    }
    
    // MARK: - Header
    
    private var headerView: some View {
        HStack {
            Image(systemName: "brain.head.profile")
                .foregroundStyle(.blue)
            Text(viewModel.modelStatus)
                .font(.caption)
                .foregroundStyle(.secondary)
            Spacer()
        }
        .padding()
        .background(Color(uiColor: .secondarySystemGroupedBackground))
    }
    
    // MARK: - Message List
    
    private var messageListView: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 12) {
                    ForEach(viewModel.currentSession.messages) { message in
                        MessageBubble(message: message)
                            .id(message.id) // FP-31: Explicit view identity
                    }
                }
                .padding()
            }
            .onAppear {
                scrollProxy = proxy
            }
            .onChange(of: viewModel.currentSession.messages.count) { _ in
                // Auto-scroll to bottom on new message
                if let lastMessage = viewModel.currentSession.messages.last {
                    withAnimation {
                        proxy.scrollTo(lastMessage.id, anchor: .bottom)
                    }
                }
            }
        }
    }
    
    // MARK: - Input
    
    private var inputView: some View {
        VStack(spacing: 8) {
            if let error = viewModel.errorMessage {
                HStack {
                    Text(error)
                        .font(.caption)
                        .foregroundStyle(.red)
                    
                    Spacer()
                    
                    Button("Retry") {
                        Task {
                            await viewModel.retryLastMessage()
                        }
                    }
                    .font(.caption)
                }
                .padding(.horizontal)
            }
            
            HStack(spacing: 12) {
                TextField("Ask anything...", text: $viewModel.inputText, axis: .vertical)
                    .textFieldStyle(.roundedBorder)
                    .lineLimit(1...5)
                    .disabled(viewModel.isProcessing)
                    .onSubmit {
                        Task {
                            await viewModel.sendMessage()
                        }
                    }
                
                Button {
                    Task {
                        // FP-44: Task wrapper for async UI updates
                        await viewModel.sendMessage()
                    }
                } label: {
                    if viewModel.isProcessing {
                        ProgressView()
                            .progressViewStyle(.circular)
                    } else {
                        Image(systemName: "arrow.up.circle.fill")
                            .font(.title2)
                            .foregroundStyle(.blue)
                    }
                }
                .disabled(viewModel.inputText.isEmpty || viewModel.isProcessing)
            }
            .padding()
            .background(Color(uiColor: .secondarySystemGroupedBackground))
        }
    }
}

// MARK: - Message Bubble

struct MessageBubble: View {
    let message: ChatMessage
    
    var body: some View {
        HStack {
            if message.role == .user {
                Spacer(minLength: 50)
            }
            
            VStack(alignment: message.role == .user ? .trailing : .leading, spacing: 4) {
                Text(message.content)
                    .padding(12)
                    .background(backgroundColor)
                    .foregroundStyle(textColor)
                    .cornerRadius(16)
                
                // Metadata
                if let metadata = message.metadata {
                    HStack(spacing: 8) {
                        if let model = metadata.modelUsed {
                            Text(model)
                                .font(.caption2)
                        }
                        
                        if let time = metadata.processingTime {
                            Text(String(format: "%.1fs", time))
                                .font(.caption2)
                        }
                        
                        if let tokens = metadata.tokensUsed {
                            Text("\(tokens) tokens")
                                .font(.caption2)
                        }
                    }
                    .foregroundStyle(.secondary)
                }
                
                Text(message.timestamp, style: .time)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
            
            if message.role == .assistant {
                Spacer(minLength: 50)
            }
        }
    }
    
    private var backgroundColor: Color {
        switch message.role {
        case .user:
            return .blue
        case .assistant:
            return Color(uiColor: .tertiarySystemGroupedBackground)
        case .system:
            return .orange
        }
    }
    
    private var textColor: Color {
        message.role == .user ? .white : .primary
    }
}

#Preview {
    NavigationStack {
        ChatView()
    }
}
