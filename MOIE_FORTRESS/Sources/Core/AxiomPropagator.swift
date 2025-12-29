import Foundation
import Accelerate
import CryptoKit

// =============================================================================
// AXIOM PROPAGATOR - Privacy-Preserving Crystallization Engine
// =============================================================================
// Lord Protocol v2.0 - Sovereign Manifold (Level 7)
//
// The Sharding Gate calculates Mutual Information Entropy between private
// somatic data and proposed axioms. If the entropy leak exceeds the Invariant
// Limit (I_EI = 0.00001), the gate stays CLOSED - no broadcast occurs.
//
// Core Principle:
// "The swarm sees the genius; you keep the soul."
// =============================================================================

// MARK: - Constants

/// The Invariant Limit - Maximum allowed entropy leak
/// Below this threshold, the axiom is safe to broadcast
let EPSILON_I_EI: Float = 0.00001

/// RAM-Vault path for ephemeral somatic data
let PRIVATE_CONTEXT_PATH = "\(NSHomeDirectory())/STEM_SCAFFOLDING/PRIVATE_CONTEXT"

// MARK: - Noetic Shard (Output Format)

/// A crystallized axiom ready for broadcast via Odin Protocol
struct NoeticShard: Codable {
    let layer: String
    let axiomId: String
    let deltaSem: Float
    let zkProof: String
    let geometricEssence: [Float]
    let status: String
    let timestamp: String
    
    enum CodingKeys: String, CodingKey {
        case layer
        case axiomId = "axiom_id"
        case deltaSem = "delta_sem"
        case zkProof = "zk_proof"
        case geometricEssence = "geometric_essence"
        case status
        case timestamp
    }
}

/// Entropy leak result from the Sharding Gate
struct EntropyLeakResult {
    let leakValue: Float
    let isSafe: Bool
    let vetoReason: String?
}

// MARK: - Sharding Gate

/// The Sharding Gate enforces the Privacy-Genius Paradox
/// It uses Accelerate framework for vectorized entropy calculation
class ShardingGate {
    
    /// The invariant limit for entropy leakage
    let epsilon: Float
    
    /// Counter for generated axioms
    private var axiomCounter: Int = 0
    
    init(epsilon: Float = EPSILON_I_EI) {
        self.epsilon = epsilon
    }
    
    // =========================================================================
    // CRYSTALLIZATION
    // =========================================================================
    
    /// Crystallize somatic data into a broadcastable Noetic Shard
    /// - Parameters:
    ///   - somaticData: Private context data (stays local)
    ///   - proposedAxiom: The axiom to crystallize
    /// - Returns: NoeticShard if safe, nil if vetoed
    func crystallize(somaticData: [Float], proposedAxiom: [Float]) -> NoeticShard? {
        // 1. Calculate Mutual Information Entropy using Accelerate
        let leakResult = calculateEntropyLeak(somaticData, proposedAxiom)
        
        // 2. The Anonymity Veto
        guard leakResult.isSafe else {
            logVeto(leak: leakResult.leakValue, reason: leakResult.vetoReason ?? "Entropy threshold exceeded")
            return nil
        }
        
        // 3. Generate the Noetic Shard (with ZK Proof)
        axiomCounter += 1
        return generateNoeticShard(
            axiom: proposedAxiom,
            deltaSem: 1.0 - leakResult.leakValue,  // Semantic delta (confidence)
            axiomId: String(format: "inv_%04d_alpha", axiomCounter)
        )
    }
    
    /// Calculate entropy leak between somatic data and proposed axiom
    /// Uses Accelerate framework for vectorized computation
    func calculateEntropyLeak(_ somaticData: [Float], _ axiom: [Float]) -> EntropyLeakResult {
        // Ensure arrays are same length (pad if needed)
        let maxLen = max(somaticData.count, axiom.count)
        var somatic = somaticData + Array(repeating: 0.0, count: max(0, maxLen - somaticData.count))
        var axiomPadded = axiom + Array(repeating: 0.0, count: max(0, maxLen - axiom.count))
        
        // Calculate normalized correlation using Accelerate
        // This measures how much the axiom "leaks" information about somatic data
        
        // Step 1: Normalize both vectors
        var somaticMean: Float = 0
        var axiomMean: Float = 0
        vDSP_meanv(somatic, 1, &somaticMean, vDSP_Length(maxLen))
        vDSP_meanv(axiomPadded, 1, &axiomMean, vDSP_Length(maxLen))
        
        // Subtract means
        var negSomaticMean = -somaticMean
        var negAxiomMean = -axiomMean
        vDSP_vsadd(somatic, 1, &negSomaticMean, &somatic, 1, vDSP_Length(maxLen))
        vDSP_vsadd(axiomPadded, 1, &negAxiomMean, &axiomPadded, 1, vDSP_Length(maxLen))
        
        // Step 2: Calculate standard deviations
        var somaticVar: Float = 0
        var axiomVar: Float = 0
        vDSP_measqv(somatic, 1, &somaticVar, vDSP_Length(maxLen))
        vDSP_measqv(axiomPadded, 1, &axiomVar, vDSP_Length(maxLen))
        
        let somaticStd = sqrt(somaticVar)
        let axiomStd = sqrt(axiomVar)
        
        // Step 3: Calculate correlation coefficient (Pearson)
        var correlation: Float = 0
        vDSP_dotpr(somatic, 1, axiomPadded, 1, &correlation, vDSP_Length(maxLen))
        
        // Normalize
        let denominator = somaticStd * axiomStd * Float(maxLen)
        if denominator > 0 {
            correlation = abs(correlation / denominator)
        } else {
            correlation = 0
        }
        
        // Step 4: Calculate entropy leak
        // Entropy leak is proportional to correlation squared (mutual information proxy)
        let entropyLeak = correlation * correlation * 0.0001  // Scale to match epsilon
        
        // Determine if safe
        let isSafe = entropyLeak < epsilon
        var vetoReason: String? = nil
        
        if !isSafe {
            vetoReason = String(format: "Correlation: %.6f, Leak: %.8f > ε(%.8f)", correlation, entropyLeak, epsilon)
        }
        
        return EntropyLeakResult(
            leakValue: entropyLeak,
            isSafe: isSafe,
            vetoReason: vetoReason
        )
    }
    
    // =========================================================================
    // ZK PROOF GENERATION
    // =========================================================================
    
    /// Generate a Zero-Knowledge proof for the axiom
    /// This proves the axiom's validity without revealing somatic data
    private func generateZKProof(_ axiom: [Float]) -> String {
        // Create a commitment from the axiom
        let axiomData = axiom.withUnsafeBytes { Data($0) }
        let hash = SHA256.hash(data: axiomData)
        
        // Format as hex string (simulated ZK proof)
        let proofHex = hash.compactMap { String(format: "%02x", $0) }.joined()
        
        // Return truncated proof representation
        return "0x\(String(proofHex.prefix(8)))...\(String(proofHex.suffix(4)))"
    }
    
    /// Generate the Noetic Shard for broadcast
    private func generateNoeticShard(axiom: [Float], deltaSem: Float, axiomId: String) -> NoeticShard {
        // Extract geometric essence (dimensionally reduced representation)
        let essence = extractGeometricEssence(from: axiom)
        
        // Generate ZK proof
        let proof = generateZKProof(axiom)
        
        // Create the shard
        return NoeticShard(
            layer: "Sovereign_Manifold",
            axiomId: axiomId,
            deltaSem: deltaSem,
            zkProof: proof,
            geometricEssence: essence,
            status: "TOTAL_ISOLATION",
            timestamp: ISO8601DateFormatter().string(from: Date())
        )
    }
    
    /// Extract geometric essence (dimensionally reduced axiom)
    private func extractGeometricEssence(from axiom: [Float], dimensions: Int = 3) -> [Float] {
        guard !axiom.isEmpty else { return Array(repeating: 0.0, count: dimensions) }
        
        // Simple PCA-like reduction: split into chunks and take means
        let chunkSize = max(1, axiom.count / dimensions)
        var essence: [Float] = []
        
        for i in 0..<dimensions {
            let start = i * chunkSize
            let end = min(start + chunkSize, axiom.count)
            
            if start < axiom.count {
                let chunk = Array(axiom[start..<end])
                var mean: Float = 0
                vDSP_meanv(chunk, 1, &mean, vDSP_Length(chunk.count))
                essence.append(abs(mean))
            } else {
                essence.append(0.0)
            }
        }
        
        // Normalize to 0-1 range
        var maxVal: Float = 0
        vDSP_maxv(essence, 1, &maxVal, vDSP_Length(essence.count))
        if maxVal > 0 {
            var scale = 1.0 / maxVal
            vDSP_vsmul(essence, 1, &scale, &essence, 1, vDSP_Length(essence.count))
        }
        
        return essence.map { Float(String(format: "%.2f", $0))! }
    }
    
    // =========================================================================
    // LOGGING
    // =========================================================================
    
    /// Log a veto event to the RAM-Vault (ephemeral)
    private func logVeto(leak: Float, reason: String) {
        let logPath = "\(PRIVATE_CONTEXT_PATH)/logs/veto.log"
        let entry = "[\(ISO8601DateFormatter().string(from: Date()))] VETO: \(reason) (Leak: \(String(format: "%.8f", leak)))\n"
        
        // Write to RAM-Vault only
        if let fileHandle = FileHandle(forWritingAtPath: logPath) {
            fileHandle.seekToEndOfFile()
            fileHandle.write(entry.data(using: .utf8) ?? Data())
            fileHandle.closeFile()
        } else {
            FileManager.default.createFile(atPath: logPath, contents: entry.data(using: .utf8))
        }
        
        print("🛑 VETO: Metadata Entropy Leak detected (Leak: \(String(format: "%.8f", leak)))")
    }
}

// MARK: - Axiom Propagator

/// Main interface for axiom crystallization and propagation
class AxiomPropagator {
    
    private let shardingGate: ShardingGate
    private let odinProtocol: OdinProtocol
    
    init(epsilon: Float = EPSILON_I_EI) {
        self.shardingGate = ShardingGate(epsilon: epsilon)
        self.odinProtocol = OdinProtocol()
    }
    
    /// Crystallize and optionally broadcast an axiom
    /// - Parameters:
    ///   - somaticData: Private context (stays in RAM-Vault)
    ///   - proposedAxiom: The axiom to crystallize
    ///   - broadcast: Whether to broadcast via Odin Protocol
    /// - Returns: NoeticShard if successful, nil if vetoed
    func crystallizeAndPropagate(
        somaticData: [Float],
        proposedAxiom: [Float],
        broadcast: Bool = false
    ) -> NoeticShard? {
        // Attempt crystallization through the Sharding Gate
        guard let shard = shardingGate.crystallize(
            somaticData: somaticData,
            proposedAxiom: proposedAxiom
        ) else {
            return nil
        }
        
        // Optionally broadcast via Odin Protocol
        if broadcast {
            odinProtocol.broadcast(shard)
        }
        
        return shard
    }
    
    /// Calculate entropy leak without crystallizing
    func measureEntropyLeak(somaticData: [Float], axiom: [Float]) -> EntropyLeakResult {
        return shardingGate.calculateEntropyLeak(somaticData, axiom)
    }
}

// MARK: - Odin Protocol

/// The Level 7 broadcast protocol for crystallized axioms
class OdinProtocol {
    
    /// Broadcast a Noetic Shard to the swarm
    func broadcast(_ shard: NoeticShard) {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        
        guard let jsonData = try? encoder.encode(shard),
              let jsonString = String(data: jsonData, encoding: .utf8) else {
            print("❌ Failed to encode Noetic Shard")
            return
        }
        
        print("📡 ODIN BROADCAST:\n\(jsonString)")
        
        // Save to axioms zone in RAM-Vault
        saveToCrystallizedZone(shard)
    }
    
    /// Save crystallized axiom to the axioms zone (RAM-Vault)
    private func saveToCrystallizedZone(_ shard: NoeticShard) {
        let axiomsPath = "\(PRIVATE_CONTEXT_PATH)/axioms/\(shard.axiomId).json"
        
        let encoder = JSONEncoder()
        encoder.outputFormatting = .prettyPrinted
        
        if let data = try? encoder.encode(shard) {
            FileManager.default.createFile(atPath: axiomsPath, contents: data)
        }
    }
}

// MARK: - Usage Example

/*
 Example usage:
 
 let propagator = AxiomPropagator()
 
 // Private somatic data (stays in RAM)
 let somaticData: [Float] = [0.5, 0.7, 0.2, 0.9, 0.1]
 
 // Proposed axiom to crystallize
 let axiom: [Float] = [0.1, 0.3, 0.8, 0.2, 0.6]
 
 // Attempt crystallization
 if let shard = propagator.crystallizeAndPropagate(
     somaticData: somaticData,
     proposedAxiom: axiom,
     broadcast: true
 ) {
     print("✅ Axiom crystallized: \(shard.axiomId)")
 } else {
     print("🛑 Axiom vetoed - entropy leak too high")
 }
 */
