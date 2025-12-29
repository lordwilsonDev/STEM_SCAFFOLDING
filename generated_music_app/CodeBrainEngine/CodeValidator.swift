//
// CodeValidator.swift
// FP-41, FP-43 Mitigations: Validate AI-generated code
//

import Foundation

// FP-41: Prevent malicious code injection
// FP-43: Validate code before integration
final class CodeValidator {
    private let dangerousPatterns = [
        "UserDefaults\.standard\.set",  // Potential data leakage
        "ProcessInfo\.processInfo\.environment",  // Environment access
        "FileManager\.default\.removeItem",  // File deletion
        "URLSession.*ephemeral",  // Network without tracking
        "\bexec\\(",  // Shell execution
        "\bsystem\\(",
        "\b__bridge\b",  // Unsafe bridging
    ]
    
    func validate(code: String) -> ValidationResult {
        var warnings: [String] = []
        var errors: [String] = []
        
        // Check for dangerous patterns
        for pattern in dangerousPatterns {
            if let regex = try? NSRegularExpression(pattern: pattern),
               regex.firstMatch(in: code, range: NSRange(code.startIndex..., in: code)) != nil {
                warnings.append("Potentially dangerous pattern detected: \(pattern)")
            }
        }
        
        // Check for syntax validity (basic)
        if !hasBalancedBraces(code) {
            errors.append("Unbalanced braces detected")
        }
        
        // Check for imports
        if !code.contains("import Foundation") && code.contains("URL(") {
            warnings.append("Uses Foundation types without import")
        }
        
        return ValidationResult(
            isValid: errors.isEmpty,
            warnings: warnings,
            errors: errors,
            sanitizedCode: sanitize(code)
        )
    }
    
    private func hasBalancedBraces(_ code: String) -> Bool {
        var stack: [Character] = []
        
        for char in code {
            switch char {
            case "{", "[", "(":
                stack.append(char)
            case "}":
                if stack.isEmpty || stack.removeLast() != "{" { return false }
            case "]":
                if stack.isEmpty || stack.removeLast() != "[" { return false }
            case ")":
                if stack.isEmpty || stack.removeLast() != "(" { return false }
            default:
                break
            }
        }
        
        return stack.isEmpty
    }
    
    private func sanitize(_ code: String) -> String {
        // Remove potentially dangerous calls
        var sanitized = code
        
        for pattern in dangerousPatterns {
            sanitized = sanitized.replacingOccurrences(
                of: pattern,
                with: "/* REMOVED: \(pattern) */",
                options: .regularExpression
            )
        }
        
        return sanitized
    }
}

struct ValidationResult {
    let isValid: Bool
    let warnings: [String]
    let errors: [String]
    let sanitizedCode: String
}
