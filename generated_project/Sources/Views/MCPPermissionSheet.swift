//
// MCPPermissionSheet.swift
// UI for MCP permission requests
//

import SwiftUI

struct MCPPermissionSheet: View {
    let request: MCPPermissionRequest
    @Environment(\.dismiss) var dismiss
    
    var body: some View {
        NavigationStack {
            VStack(spacing: 20) {
                // Icon based on risk level
                riskIcon
                    .font(.system(size: 60))
                    .padding()
                
                // Tool name
                Text(request.tool.name.replacingOccurrences(of: "_", with: " ").capitalized)
                    .font(.title2)
                    .bold()
                
                // Description
                Text(request.tool.description)
                    .font(.body)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal)
                
                // Risk indicator
                HStack {
                    Image(systemName: "exclamationmark.triangle.fill")
                        .foregroundStyle(riskColor)
                    Text("Risk Level: \(request.tool.riskLevel.rawValue.capitalized)")
                        .foregroundStyle(riskColor)
                }
                .font(.caption)
                .padding(.horizontal)
                .padding(.vertical, 8)
                .background(riskColor.opacity(0.1))
                .cornerRadius(8)
                
                // Arguments
                VStack(alignment: .leading, spacing: 8) {
                    Text("Details:")
                        .font(.headline)
                    
                    ForEach(Array(request.arguments.keys.sorted()), id: \.self) { key in
                        HStack {
                            Text(key)
                                .font(.caption)
                                .foregroundStyle(.secondary)
                            Spacer()
                            Text(String(describing: request.arguments[key] ?? ""))
                                .font(.caption.monospaced())
                                .lineLimit(3)
                        }
                        .padding(.horizontal)
                        .padding(.vertical, 4)
                        .background(Color(uiColor: .secondarySystemGroupedBackground))
                        .cornerRadius(6)
                    }
                }
                .padding()
                .background(Color(uiColor: .tertiarySystemGroupedBackground))
                .cornerRadius(12)
                .padding(.horizontal)
                
                Spacer()
                
                // Buttons
                VStack(spacing: 12) {
                    Button {
                        request.completion(true)
                        dismiss()
                    } label: {
                        Text("Allow")
                            .font(.headline)
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color.blue)
                            .foregroundStyle(.white)
                            .cornerRadius(12)
                    }
                    
                    Button {
                        request.completion(false)
                        dismiss()
                    } label: {
                        Text("Deny")
                            .font(.headline)
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color(uiColor: .secondarySystemGroupedBackground))
                            .foregroundStyle(.primary)
                            .cornerRadius(12)
                    }
                }
                .padding()
            }
            .navigationTitle("Permission Request")
            .navigationBarTitleDisplayMode(.inline)
        }
        .presentationDetents([.medium, .large])
    }
    
    private var riskIcon: some View {
        switch request.tool.riskLevel {
        case .safe:
            return Image(systemName: "checkmark.shield.fill")
                .foregroundStyle(.green)
        case .moderate:
            return Image(systemName: "exclamationmark.shield.fill")
                .foregroundStyle(.orange)
        case .dangerous:
            return Image(systemName: "xmark.shield.fill")
                .foregroundStyle(.red)
        }
    }
    
    private var riskColor: Color {
        switch request.tool.riskLevel {
        case .safe:
            return .green
        case .moderate:
            return .orange
        case .dangerous:
            return .red
        }
    }
}

#Preview {
    MCPPermissionSheet(request: MCPPermissionRequest(
        tool: MCPTool(
            id: "test",
            name: "execute_command",
            description: "Execute a shell command on your system",
            inputSchema: MCPInputSchema(
                type: "object",
                properties: [:],
                required: []
            ),
            requiresApproval: true,
            riskLevel: .dangerous
        ),
        arguments: ["command": "ls -la", "workingDirectory": "/Users/lordwilson"],
        completion: { _ in }
    ))
}
