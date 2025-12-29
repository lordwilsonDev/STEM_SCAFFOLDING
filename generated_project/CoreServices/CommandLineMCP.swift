//
// CommandLineMCP.swift
// Secure CLI command execution for AI models
//

import Foundation

final class CommandLineMCP: MCPProtocol {
    private let permissionManager: MCPPermissionManager
    
    // Commands that are NEVER allowed (too dangerous)
    private let blockedCommands = [
        "rm -rf /",
        "dd",
        "mkfs",
        ":(){ :|:& };:",  // Fork bomb
        "sudo",
        "su"
    ]
    
    // Commands that require explicit approval
    private let dangerousCommands = [
        "rm", "mv", "chmod", "chown", "kill", "killall",
        "defaults", "launchctl"
    ]
    
    // Safe commands that can auto-approve
    private let safeCommands = [
        "ls", "cat", "pwd", "echo", "date", "whoami",
        "git status", "git log", "git diff",
        "python3 --version", "swift --version"
    ]
    
    init(permissionManager: MCPPermissionManager) {
        self.permissionManager = permissionManager
    }
    
    func listTools() async -> [MCPTool] {
        [
            MCPTool(
                id: "execute_command",
                name: "execute_command",
                description: "Execute a shell command",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "command": PropertyDefinition(
                            type: "string",
                            description: "Shell command to execute",
                            examples: ["ls -la", "git status", "python3 script.py"]
                        ),
                        "workingDirectory": PropertyDefinition(
                            type: "string",
                            description: "Working directory for command execution",
                            examples: ["/Users/lordwilson/STEM_SCAFFOLDING"]
                        )
                    ],
                    required: ["command"]
                ),
                requiresApproval: true,
                riskLevel: .dangerous
            ),
            
            MCPTool(
                id: "execute_script",
                name: "execute_script",
                description: "Execute a Python or shell script",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "interpreter": PropertyDefinition(
                            type: "string",
                            description: "Script interpreter (python3, bash, etc.)",
                            examples: ["python3", "bash"]
                        ),
                        "script": PropertyDefinition(
                            type: "string",
                            description: "Script content to execute",
                            examples: ["print('Hello, world!')"]
                        ),
                        "args": PropertyDefinition(
                            type: "array",
                            description: "Arguments to pass to script",
                            examples: [["--help"]]
                        )
                    ],
                    required: ["interpreter", "script"]
                ),
                requiresApproval: true,
                riskLevel: .dangerous
            )
        ]
    }
    
    func executeTool(name: String, arguments: [String: Any]) async throws -> MCPToolResult {
        let tools = await listTools()
        guard let tool = tools.first(where: { $0.name == name }) else {
            throw MCPError.toolNotFound(name: name)
        }
        
        // Request permission
        if tool.requiresApproval {
            let granted = await permissionManager.requestPermission(for: tool, arguments: arguments)
            guard granted else {
                throw MCPError.userRejected
            }
        }
        
        switch name {
        case "execute_command":
            return try await executeCommand(arguments: arguments)
        case "execute_script":
            return try await executeScript(arguments: arguments)
        default:
            throw MCPError.toolNotFound(name: name)
        }
    }
    
    // MARK: - Command Execution
    
    private func executeCommand(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let command = arguments["command"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'command' argument")
        }
        
        // Validate command
        try validateCommand(command)
        
        let workingDir = arguments["workingDirectory"] as? String ?? FileManager.default.currentDirectoryPath
        
        return try await runCommand(command, in: workingDir)
    }
    
    private func executeScript(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let interpreter = arguments["interpreter"] as? String,
              let script = arguments["script"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'interpreter' or 'script' argument")
        }
        
        // Validate interpreter
        guard ["python3", "bash", "zsh", "swift"].contains(interpreter) else {
            throw MCPError.invalidArguments(details: "Unsupported interpreter: \(interpreter)")
        }
        
        // Write script to temp file
        let tempDir = "/tmp/ai_workspace"
        try? FileManager.default.createDirectory(atPath: tempDir, withIntermediateDirectories: true)
        
        let scriptPath = "\(tempDir)/script_\(UUID().uuidString).sh"
        try script.write(toFile: scriptPath, atomically: true, encoding: .utf8)
        
        defer {
            try? FileManager.default.removeItem(atPath: scriptPath)
        }
        
        // Execute script
        let command = "\(interpreter) \(scriptPath)"
        return try await runCommand(command, in: tempDir)
    }
    
    private func runCommand(_ command: String, in workingDir: String) async throws -> MCPToolResult {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/bin/zsh")
        process.arguments = ["-c", command]
        process.currentDirectoryURL = URL(fileURLWithPath: workingDir)
        
        let outputPipe = Pipe()
        let errorPipe = Pipe()
        process.standardOutput = outputPipe
        process.standardError = errorPipe
        
        let startTime = Date()
        
        try process.run()
        process.waitUntilExit()
        
        let processingTime = Date().timeIntervalSince(startTime)
        
        let outputData = outputPipe.fileHandleForReading.readDataToEndOfFile()
        let errorData = errorPipe.fileHandleForReading.readDataToEndOfFile()
        
        let output = String(data: outputData, encoding: .utf8) ?? ""
        let error = String(data: errorData, encoding: .utf8) ?? ""
        
        let success = process.terminationStatus == 0
        
        return MCPToolResult(
            success: success,
            output: output.isEmpty ? nil : output,
            error: error.isEmpty ? nil : error,
            metadata: [
                "exitCode": "\(process.terminationStatus)",
                "processingTime": String(format: "%.2fs", processingTime),
                "workingDirectory": workingDir
            ],
            requiresFollowUp: !success
        )
    }
    
    // MARK: - Command Validation
    
    private func validateCommand(_ command: String) throws {
        // Check blocked commands
        for blocked in blockedCommands {
            if command.contains(blocked) {
                throw MCPError.permissionDenied(reason: "Command contains blocked operation: \(blocked)")
            }
        }
        
        // Check for shell injection attempts
        let dangerousPatterns = [
            "; rm ", "&& rm ", "| rm ",
            "; curl ", "&& curl ",
            "> /dev/", "< /dev/"
        ]
        
        for pattern in dangerousPatterns {
            if command.contains(pattern) {
                throw MCPError.permissionDenied(reason: "Command contains potentially dangerous pattern")
            }
        }
    }
}
