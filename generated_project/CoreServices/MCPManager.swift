//
// MCPManager.swift
// Central manager for all MCP services
//

import Foundation

@MainActor
final class MCPManager: ObservableObject {
    @Published var permissionManager = MCPPermissionManager()
    @Published var availableTools: [MCPTool] = []
    @Published var executionHistory: [MCPExecutionRecord] = []
    
    private var mcpServices: [MCPProtocol] = []
    
    init() {
        setupServices()
    }
    
    private func setupServices() {
        // Initialize all MCP services
        let fileSystem = FileSystemMCP(permissionManager: permissionManager)
        let commandLine = CommandLineMCP(permissionManager: permissionManager)
        let desktopCommander = DesktopCommanderMCP(permissionManager: permissionManager)
        
        mcpServices = [fileSystem, commandLine, desktopCommander]
        
        // Load all available tools
        Task {
            await loadAvailableTools()
        }
    }
    
    func loadAvailableTools() async {
        var tools: [MCPTool] = []
        for service in mcpServices {
            let serviceTools = await service.listTools()
            tools.append(contentsOf: serviceTools)
        }
        self.availableTools = tools
    }
    
    func executeTool(name: String, arguments: [String: Any]) async throws -> MCPToolResult {
        // Find the service that has this tool
        for service in mcpServices {
            let tools = await service.listTools()
            if tools.contains(where: { $0.name == name }) {
                let result = try await service.executeTool(name: name, arguments: arguments)
                
                // Record execution
                let record = MCPExecutionRecord(
                    toolName: name,
                    arguments: arguments,
                    result: result,
                    timestamp: Date()
                )
                executionHistory.append(record)
                
                return result
            }
        }
        
        throw MCPError.toolNotFound(name: name)
    }
    
    // Parse AI response for tool calls
    func parseToolCalls(from aiResponse: String) -> [ToolCall] {
        var toolCalls: [ToolCall] = []
        
        // Look for tool call patterns in AI response
        // Format: <tool>tool_name</tool><args>{"arg": "value"}</args>
        let pattern = #"<tool>([^<]+)</tool>\s*<args>(\{[^}]+\})</args>"#
        
        if let regex = try? NSRegularExpression(pattern: pattern, options: []) {
            let nsString = aiResponse as NSString
            let matches = regex.matches(in: aiResponse, range: NSRange(location: 0, length: nsString.length))
            
            for match in matches {
                if match.numberOfRanges >= 3 {
                    let toolNameRange = match.range(at: 1)
                    let argsRange = match.range(at: 2)
                    
                    let toolName = nsString.substring(with: toolNameRange)
                    let argsString = nsString.substring(with: argsRange)
                    
                    if let argsData = argsString.data(using: .utf8),
                       let args = try? JSONSerialization.jsonObject(with: argsData) as? [String: Any] {
                        toolCalls.append(ToolCall(name: toolName, arguments: args))
                    }
                }
            }
        }
        
        return toolCalls
    }
    
    // Generate tool documentation for AI context
    func generateToolDocumentation() -> String {
        var docs = "# Available Tools\n\n"
        docs += "You can use tools by including them in your response with this format:\n"
        docs += "<tool>tool_name</tool><args>{\"param\": \"value\"}</args>\n\n"
        
        for tool in availableTools {
            docs += "## \(tool.name)\n"
            docs += "\(tool.description)\n"
            docs += "Risk Level: \(tool.riskLevel.rawValue)\n"
            docs += "Required parameters:\n"
            for (param, def) in tool.inputSchema.properties {
                let required = tool.inputSchema.required.contains(param) ? "REQUIRED" : "optional"
                docs += "- \(param) (\(required)): \(def.description)\n"
                if let examples = def.examples {
                    docs += "  Examples: \(examples.joined(separator: ", "))\n"
                }
            }
            docs += "\n"
        }
        
        return docs
    }
}

struct ToolCall {
    let name: String
    let arguments: [String: Any]
}

struct MCPExecutionRecord: Identifiable {
    let id = UUID()
    let toolName: String
    let arguments: [String: Any]
    let result: MCPToolResult
    let timestamp: Date
}
