//
// DesktopCommanderMCP.swift
// Desktop automation and system control for AI models
//

import Foundation
import AppKit

final class DesktopCommanderMCP: MCPProtocol {
    private let permissionManager: MCPPermissionManager
    
    init(permissionManager: MCPPermissionManager) {
        self.permissionManager = permissionManager
    }
    
    func listTools() async -> [MCPTool] {
        [
            MCPTool(
                id: "open_application",
                name: "open_application",
                description: "Open a macOS application",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "name": PropertyDefinition(
                            type: "string",
                            description: "Application name",
                            examples: ["Xcode", "Safari", "Terminal"]
                        )
                    ],
                    required: ["name"]
                ),
                requiresApproval: true,
                riskLevel: .moderate
            ),
            
            MCPTool(
                id: "get_running_apps",
                name: "get_running_apps",
                description: "Get list of currently running applications",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [:],
                    required: []
                ),
                requiresApproval: false,
                riskLevel: .safe
            ),
            
            MCPTool(
                id: "open_url",
                name: "open_url",
                description: "Open a URL in default browser",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "url": PropertyDefinition(
                            type: "string",
                            description: "URL to open",
                            examples: ["https://developer.apple.com"]
                        )
                    ],
                    required: ["url"]
                ),
                requiresApproval: true,
                riskLevel: .moderate
            ),
            
            MCPTool(
                id: "screenshot",
                name: "screenshot",
                description: "Take a screenshot",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "path": PropertyDefinition(
                            type: "string",
                            description: "Path to save screenshot",
                            examples: ["/tmp/ai_workspace/screenshot.png"]
                        )
                    ],
                    required: ["path"]
                ),
                requiresApproval: true,
                riskLevel: .moderate
            ),
            
            MCPTool(
                id: "system_info",
                name: "system_info",
                description: "Get system information",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [:],
                    required: []
                ),
                requiresApproval: false,
                riskLevel: .safe
            ),
            
            MCPTool(
                id: "clipboard_read",
                name: "clipboard_read",
                description: "Read clipboard contents",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [:],
                    required: []
                ),
                requiresApproval: true,
                riskLevel: .moderate
            ),
            
            MCPTool(
                id: "clipboard_write",
                name: "clipboard_write",
                description: "Write to clipboard",
                inputSchema: MCPInputSchema(
                    type: "object",
                    properties: [
                        "text": PropertyDefinition(
                            type: "string",
                            description: "Text to write to clipboard",
                            examples: ["Hello, world!"]
                        )
                    ],
                    required: ["text"]
                ),
                requiresApproval: true,
                riskLevel: .moderate
            )
        ]
    }
    
    func executeTool(name: String, arguments: [String: Any]) async throws -> MCPToolResult {
        let tools = await listTools()
        guard let tool = tools.first(where: { $0.name == name }) else {
            throw MCPError.toolNotFound(name: name)
        }
        
        if tool.requiresApproval {
            let granted = await permissionManager.requestPermission(for: tool, arguments: arguments)
            guard granted else {
                throw MCPError.userRejected
            }
        }
        
        switch name {
        case "open_application":
            return try await openApplication(arguments: arguments)
        case "get_running_apps":
            return try await getRunningApps()
        case "open_url":
            return try await openURL(arguments: arguments)
        case "screenshot":
            return try await takeScreenshot(arguments: arguments)
        case "system_info":
            return try await getSystemInfo()
        case "clipboard_read":
            return try await readClipboard()
        case "clipboard_write":
            return try await writeClipboard(arguments: arguments)
        default:
            throw MCPError.toolNotFound(name: name)
        }
    }
    
    // MARK: - Desktop Operations
    
    private func openApplication(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let appName = arguments["name"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'name' argument")
        }
        
        let workspace = NSWorkspace.shared
        if let url = workspace.urlForApplication(withBundleIdentifier: "com.apple.\(appName.lowercased())") ??
                      workspace.urlForApplication(withBundleIdentifier: appName) {
            try workspace.openApplication(at: url, configuration: NSWorkspace.OpenConfiguration())
            
            return MCPToolResult(
                success: true,
                output: "Opened \(appName)",
                error: nil,
                metadata: ["application": appName],
                requiresFollowUp: false
            )
        } else {
            // Try opening by name
            let success = workspace.launchApplication(appName)
            
            if success {
                return MCPToolResult(
                    success: true,
                    output: "Opened \(appName)",
                    error: nil,
                    metadata: ["application": appName],
                    requiresFollowUp: false
                )
            } else {
                throw MCPError.executionFailed(error: "Application not found: \(appName)")
            }
        }
    }
    
    private func getRunningApps() async throws -> MCPToolResult {
        let apps = NSWorkspace.shared.runningApplications
            .filter { !$0.isHidden }
            .compactMap { $0.localizedName }
            .sorted()
        
        let output = apps.joined(separator: "\n")
        
        return MCPToolResult(
            success: true,
            output: output,
            error: nil,
            metadata: ["count": "\(apps.count)"],
            requiresFollowUp: false
        )
    }
    
    private func openURL(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let urlString = arguments["url"] as? String,
              let url = URL(string: urlString) else {
            throw MCPError.invalidArguments(details: "Invalid URL")
        }
        
        NSWorkspace.shared.open(url)
        
        return MCPToolResult(
            success: true,
            output: "Opened URL: \(urlString)",
            error: nil,
            metadata: ["url": urlString],
            requiresFollowUp: false
        )
    }
    
    private func takeScreenshot(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let path = arguments["path"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'path' argument")
        }
        
        // Use screencapture command (macOS built-in)
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
        process.arguments = ["-x", path]  // -x = no sound
        
        try process.run()
        process.waitUntilExit()
        
        if process.terminationStatus == 0 {
            return MCPToolResult(
                success: true,
                output: "Screenshot saved to \(path)",
                error: nil,
                metadata: ["path": path],
                requiresFollowUp: false
            )
        } else {
            throw MCPError.executionFailed(error: "Screenshot failed")
        }
    }
    
    private func getSystemInfo() async throws -> MCPToolResult {
        let processInfo = ProcessInfo.processInfo
        
        let info = """
        macOS Version: \(processInfo.operatingSystemVersionString)
        Hostname: \(processInfo.hostName)
        Processor Count: \(processInfo.processorCount)
        Physical Memory: \(ByteCountFormatter.string(fromByteCount: Int64(processInfo.physicalMemory), countStyle: .memory))
        System Uptime: \(Int(processInfo.systemUptime)) seconds
        """
        
        return MCPToolResult(
            success: true,
            output: info,
            error: nil,
            metadata: nil,
            requiresFollowUp: false
        )
    }
    
    private func readClipboard() async throws -> MCPToolResult {
        let pasteboard = NSPasteboard.general
        guard let text = pasteboard.string(forType: .string) else {
            return MCPToolResult(
                success: true,
                output: "(clipboard empty)",
                error: nil,
                metadata: nil,
                requiresFollowUp: false
            )
        }
        
        return MCPToolResult(
            success: true,
            output: text,
            error: nil,
            metadata: ["length": "\(text.count) characters"],
            requiresFollowUp: false
        )
    }
    
    private func writeClipboard(arguments: [String: Any]) async throws -> MCPToolResult {
        guard let text = arguments["text"] as? String else {
            throw MCPError.invalidArguments(details: "Missing 'text' argument")
        }
        
        let pasteboard = NSPasteboard.general
        pasteboard.clearContents()
        pasteboard.setString(text, forType: .string)
        
        return MCPToolResult(
            success: true,
            output: "Text copied to clipboard",
            error: nil,
            metadata: ["length": "\(text.count) characters"],
            requiresFollowUp: false
        )
    }
}
