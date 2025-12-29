//
// MCPProtocol.swift
// Model Context Protocol - Secure tool access for AI
//

import Foundation

// MARK: - MCP Protocol

/// Model Context Protocol - allows AI models to request tool usage
protocol MCPProtocol {
    func listTools() async -> [MCPTool]
    func executeTool(name: String, arguments: [String: Any]) async throws -> MCPToolResult
}

// MARK: - MCP Tool Definition

struct MCPTool: Codable, Identifiable {
    let id: String
    let name: String
    let description: String
    let inputSchema: MCPInputSchema
    let requiresApproval: Bool
    let riskLevel: RiskLevel
    
    enum RiskLevel: String, Codable {
        case safe       // Read-only, no side effects
        case moderate   // Can modify files in allowed dirs
        case dangerous  // Can execute commands, delete files
    }
}

struct MCPInputSchema: Codable {
    let type: String
    let properties: [String: PropertyDefinition]
    let required: [String]
}

struct PropertyDefinition: Codable {
    let type: String
    let description: String
    let examples: [String]?
}

// MARK: - MCP Tool Result

struct MCPToolResult: Codable {
    let success: Bool
    let output: String?
    let error: String?
    let metadata: [String: String]?
    let requiresFollowUp: Bool
}

// MARK: - MCP Error

enum MCPError: LocalizedError {
    case toolNotFound(name: String)
    case permissionDenied(reason: String)
    case invalidArguments(details: String)
    case executionFailed(error: String)
    case userRejected
    case pathNotAllowed(path: String)
    
    var errorDescription: String? {
        switch self {
        case .toolNotFound(let name):
            return "Tool '\(name)' not found"
        case .permissionDenied(let reason):
            return "Permission denied: \(reason)"
        case .invalidArguments(let details):
            return "Invalid arguments: \(details)"
        case .executionFailed(let error):
            return "Execution failed: \(error)"
        case .userRejected:
            return "User rejected the operation"
        case .pathNotAllowed(let path):
            return "Access to path not allowed: \(path)"
        }
    }
}

// MARK: - Permission Manager

@MainActor
class MCPPermissionManager: ObservableObject {
    @Published var pendingRequest: MCPPermissionRequest?
    @Published var permissionHistory: [MCPPermissionRecord] = []
    
    // Trusted paths that don't require approval
    private let trustedPaths = [
        "/Users/lordwilson/STEM_SCAFFOLDING",
        "/tmp/ai_workspace"
    ]
    
    // Always-allowed safe commands
    private let safeCommands = [
        "ls", "cat", "pwd", "echo", "date", "whoami"
    ]
    
    func requestPermission(for tool: MCPTool, arguments: [String: Any]) async -> Bool {
        // Auto-approve safe operations in trusted paths
        if tool.riskLevel == .safe {
            if let path = arguments["path"] as? String,
               trustedPaths.contains(where: { path.hasPrefix($0) }) {
                recordPermission(tool: tool, arguments: arguments, granted: true, autoApproved: true)
                return true
            }
        }
        
        // Auto-approve safe commands
        if tool.name == "execute_command",
           let command = arguments["command"] as? String {
            let commandName = command.split(separator: " ").first.map(String.init) ?? ""
            if safeCommands.contains(commandName) {
                recordPermission(tool: tool, arguments: arguments, granted: true, autoApproved: true)
                return true
            }
        }
        
        // Request user approval for everything else
        return await withCheckedContinuation { continuation in
            let request = MCPPermissionRequest(
                tool: tool,
                arguments: arguments,
                completion: { granted in
                    self.recordPermission(tool: tool, arguments: arguments, granted: granted, autoApproved: false)
                    continuation.resume(returning: granted)
                }
            )
            
            self.pendingRequest = request
        }
    }
    
    private func recordPermission(tool: MCPTool, arguments: [String: Any], granted: Bool, autoApproved: Bool) {
        let record = MCPPermissionRecord(
            toolName: tool.name,
            arguments: arguments,
            granted: granted,
            autoApproved: autoApproved,
            timestamp: Date()
        )
        permissionHistory.append(record)
    }
}

struct MCPPermissionRequest: Identifiable {
    let id = UUID()
    let tool: MCPTool
    let arguments: [String: Any]
    let completion: (Bool) -> Void
}

struct MCPPermissionRecord: Identifiable {
    let id = UUID()
    let toolName: String
    let arguments: [String: Any]
    let granted: Bool
    let autoApproved: Bool
    let timestamp: Date
}
