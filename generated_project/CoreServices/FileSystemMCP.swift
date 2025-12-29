//
// FileSystemMCP.swift
// Secure file system operations for AI models
//

import Foundation

final class FileSystemMCP: MCPProtocol {
    private let permissionManager: MCPPermissionManager
    private let fileManager = FileManager.default
    
    // Sandboxed workspace - AI can freely work here
    private let workspacePath = "/tmp/ai_workspace"
    
    init(permissionManager: MCPPermissionManager) {
        self.permissionManager = permissionManager
        setupWorkspace()
    }
    
    private func setupWorkspace() {
        try? fileManager.createDirectory(
            atPath: workspacePath,
            withIntermediateDirectories: true
        )
    }
    
    func listTools() async -> [MCPTool] {
        [
            MCPTool(
                id: "read_file",
                name: "read_file",
                description: "Read contents of a file",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "path": PropertyDefinition(
                            type: "string",
                            description: "Absolute path to file",
                            examples: ["/Users/lordwilson/STEM_SCAFFOLDING/README.md"]
                        )
                    ],
                    required: ["path"]
                ),
                requiresApproval: true,
                riskLevel: .safe
            ),
            
            MCPTool(
                id: "write_file",
                name: "write_file",
                description: "Write content to a file",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "path": PropertyDefinition(
                            type: "string",
                            description: "Absolute path to file",
                            examples: ["/tmp/ai_workspace/output.txt"]
                        ),
                        "content": PropertyDefinition(
                            type: "string",
                            description: "Content to write",
                            examples: ["Hello, world!"]
                        )
                    ],
                    required: ["path", "content"]
                ),
                requiresApproval: true,
                riskLevel: .moderate
            ),
            
            MCPTool(
                id: "list_directory",
                name: "list_directory",
                description: "List contents of a directory",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "path": PropertyDefinition(
                            type: "string",
                            description: "Absolute path to directory",
                            examples: ["/Users/lordwilson/STEM_SCAFFOLDING"]
                        )
                    ],
                    required: ["path"]
                ),
                requiresApproval: true,
                riskLevel: .safe
            ),
            
            MCPTool(
                id: "create_directory",
                name: "create_directory",
                description: "Create a new directory",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "path": PropertyDefinition(
                            type: "string",
                            description: "Absolute path to new directory",
                            examples: ["/tmp/ai_workspace/new_folder"]
                        )
                    ],
                    required: ["path"]
                ),
                requiresApproval: true,
                riskLevel: .moderate
            ),
            
            MCPTool(
                id: "delete_file",
                name: "delete_file",
                description: "Delete a file or directory",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "path": PropertyDefinition(
                            type: "string",
                            description: "Absolute path to delete",
                            examples: ["/tmp/ai_workspace/temp.txt"]
                        )
                    ],
                    required: ["path"]
                ),
                requiresApproval: true,
                riskLevel: .dangerous
            )
        ]
    }
    
    func executeTool(name: String, arguments: [String: Any]) async throws -> MCPToolResult {
        // Find the tool
        let tools = await listTools()
        guard let tool = tools.first(where: { $0.name == name }) else {
            throw MCPError.toolNotFound(name: name)
        }
        
        // Request permission if needed
        if tool.requiresApproval {
            let granted = await permissionManager.requestPermission(for: tool, arguments: arguments)
            guard granted else {
                throw MCPError.userRejected
            }
        }
        
        // Execute the tool
        switch name {
        case "read_file":
            return try await readFile(arguments: arguments)
        case "write_file":
            return try await writeFile(arguments: arguments)
        case "list_directory":
            return try await listDirectory(arguments: arguments)
        case "create_directory":
            return try await createDirectory(arguments: arguments)
        case "delete_file":
            return try await deleteFile(arguments: arguments)
        default:
            throw MCPError.toolNotFound(name: name)
        }
    }
    
    // MARK: - File Operations
    
    private func readFile(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let path = arguments["path"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'path' argument")
        }
        
        // Validate path
        try validatePath(path, forOperation: .read)
        
        do {
            let content = try String(contentsOfFile: path, encoding: .utf8)
            return MCPToolResult(
                success: true,
                output: content,
                error: nil,
                metadata: [
                    "path": path,
                    "size": "\(content.count) bytes"
                ],
                requiresFollowUp: false
            )
        } catch {
            throw MCPError.executionFailed(error: error.localizedDescription)
        }
    }
    
    private func writeFile(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let path = arguments["path"] as? String,
              let content = arguments["content"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'path' or 'content' argument")
        }
        
        // Validate path
        try validatePath(path, forOperation: .write)
        
        do {
            try content.write(toFile: path, atomically: true, encoding: .utf8)
            return MCPToolResult(
                success: true,
                output: "File written successfully",
                error: nil,
                metadata: [
                    "path": path,
                    "size": "\(content.count) bytes"
                ],
                requiresFollowUp: false
            )
        } catch {
            throw MCPError.executionFailed(error: error.localizedDescription)
        }
    }
    
    private func listDirectory(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let path = arguments["path"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'path' argument")
        }
        
        // Validate path
        try validatePath(path, forOperation: .read)
        
        do {
            let contents = try fileManager.contentsOfDirectory(atPath: path)
            let output = contents.joined(separator: "\n")
            return MCPToolResult(
                success: true,
                output: output,
                error: nil,
                metadata: [
                    "path": path,
                    "count": "\(contents.count) items"
                ],
                requiresFollowUp: false
            )
        } catch {
            throw MCPError.executionFailed(error: error.localizedDescription)
        }
    }
    
    private func createDirectory(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let path = arguments["path"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'path' argument")
        }
        
        // Validate path
        try validatePath(path, forOperation: .write)
        
        do {
            try fileManager.createDirectory(
                atPath: path,
                withIntermediateDirectories: true
            )
            return MCPToolResult(
                success: true,
                output: "Directory created successfully",
                error: nil,
                metadata: ["path": path],
                requiresFollowUp: false
            )
        } catch {
            throw MCPError.executionFailed(error: error.localizedDescription)
        }
    }
    
    private func deleteFile(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let path = arguments["path"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'path' argument")
        }
        
        // Validate path
        try validatePath(path, forOperation: .delete)
        
        do {
            try fileManager.removeItem(atPath: path)
            return MCPToolResult(
                success: true,
                output: "Deleted successfully",
                error: nil,
                metadata: ["path": path],
                requiresFollowUp: false
            )
        } catch {
            throw MCPError.executionFailed(error: error.localizedDescription)
        }
    }
    
    // MARK: - Path Validation
    
    private enum FileOperation {
        case read, write, delete
    }
    
    private func validatePath(_ path: String, forOperation operation: FileOperation) throws {
        // Prevent directory traversal attacks
        let normalizedPath = (path as NSString).standardizingPath
        
        // Critical system paths that are always forbidden
        let forbiddenPaths = [
            "/System",
            "/Library/System",
            "/private/var/db",
            "/bin",
            "/sbin",
            "/usr/bin",
            "/usr/sbin"
        ]
        
        for forbidden in forbiddenPaths {
            if normalizedPath.hasPrefix(forbidden) {
                throw MCPError.pathNotAllowed(path: path)
            }
        }
        
        // Write and delete operations require workspace or explicit approval
        if operation == .write || operation == .delete {
            let allowedWritePaths = [
                workspacePath,
                "/Users/lordwilson/STEM_SCAFFOLDING",
                "/tmp"
            ]
            
            guard allowedWritePaths.contains(where: { normalizedPath.hasPrefix($0) }) else {
                throw MCPError.permissionDenied(reason: "Write access not allowed to this path")
            }
        }
    }
}
