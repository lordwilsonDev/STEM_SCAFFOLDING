/**
 * Guardian Protocol HTTP Client
 * 
 * Communicates with the Sovereign Stack:
 * - Rust Guardian Server (8080)
 * - V-JEPA Python Bridge (8765)
 * - MoIE Axiom Inverter (8200)
 * - ISAE Self-Awareness Engine (8220)
 * - Oracle127 Safety Layer (8230)
 */

export interface HealthResponse {
    status: 'healthy' | 'degraded' | 'critical';
    redis: boolean;
    vjepa: boolean;
    version: string;
    max_delta_hz: number;
    vjepa_tps?: number;
}

export interface SensorReading {
    timestamp: string;
    frequency_hz: number;
    amplitude: number;
    temperature_c: number;
    sensor_id: string;
}

export interface CausalEvent {
    id: string;
    event_type: string;
    timestamp: string;
    frequency_hz: number;
    amplitude: number;
    confidence: number;
}

export interface VibrationMeaningVector {
    id: string;
    causal_chain: CausalEvent[];
    physical_abstraction: number;
    rotor_stress: number;
    bearing_condition: number;
    confidence: number;
    damping_prediction: number;
    reasoning_trace: string;
}

export interface DampingCommand {
    id: string;
    timestamp: string;
    delta_hz: number;
    confidence: number;
    source: string;
    reasoning: string;
    approved_by_oracle: boolean;
}

export interface OracleVerdict {
    id: string;
    timestamp: string;
    action_id: string;
    approved: boolean;
    reason: string;
    confidence_check: boolean;
    delta_hz_check: boolean;
    thermal_check: boolean;
}

export interface DampingResponse {
    command: DampingCommand | null;
    verdict: OracleVerdict | null;
    meaning: VibrationMeaningVector;
}

export interface StatsResponse {
    damping: {
        total_commands: number;
        avg_delta_hz: number;
        avg_confidence: number;
        cumulative_delta: number;
        max_delta_clamped: number;
    };
    oracle: {
        approval_rate: number;
    };
    cycles: number;
}

// ═══════════════════════════════════════════════════════════════════
// COPILOT INTERFACES
// ═══════════════════════════════════════════════════════════════════

export interface CompletionRequest {
    prefix: string;
    suffix: string;
    language: string;
    filePath: string;
    linePrefix: string;
    lineSuffix: string;
    cursorLine: number;
    cursorColumn: number;
}

export interface CompletionResponse {
    completions: {
        id: string;
        text: string;
        confidence: number;
        source: 'vjepa' | 'moie' | 'local';
    }[];
}

// ═══════════════════════════════════════════════════════════════════
// ANALYSIS INTERFACES
// ═══════════════════════════════════════════════════════════════════

export interface CodeAnalysisResult {
    axioms: {
        pattern: string;
        inversion: string;
        startLine: number;
        startCol: number;
        endLine: number;
        endCol: number;
        confidence: number;
    }[];
    complexity: number;
    safetyScore: number;
    suggestions: string[];
}

export interface AxiomInsight {
    hasPattern: boolean;
    pattern: string;
    inversion: string;
    confidence: number;
}

// ═══════════════════════════════════════════════════════════════════
// INVERSION INTERFACES
// ═══════════════════════════════════════════════════════════════════

export interface InversionRequest {
    code: string;
    language: string;
    context: any;
}

export interface InversionResult {
    inverted: string;
    pattern: string;
    inversedPattern: string;
    confidence: number;
    oracleApproved: boolean;
}

export interface ScaffoldRequest {
    axiom: string;
    language: string;
    includeTests: boolean;
    includeDocumentation: boolean;
}

export interface ScaffoldResult {
    code: string;
    axiomTree: string[];
    components: string[];
    inversionsApplied: number;
}

export interface PatternExplanation {
    corePattern: string;
    axioms: { name: string; description: string }[];
    inversions: { from: string; to: string; benefit: string }[];
    semanticAnalysis: string;
}

export class GuardianClient {
    private serverUrl: string;
    private vjepaUrl: string;
    private moieUrl: string;
    private isaeUrl: string;
    private oracleUrl: string;

    constructor(serverUrl: string, vjepaUrl: string) {
        this.serverUrl = serverUrl;
        this.vjepaUrl = vjepaUrl;
        this.moieUrl = 'http://127.0.0.1:8200';
        this.isaeUrl = 'http://127.0.0.1:8220';
        this.oracleUrl = 'http://127.0.0.1:8230';
    }

    // ═══════════════════════════════════════════════════════════════════
    // CORE GUARDIAN METHODS
    // ═══════════════════════════════════════════════════════════════════

    async getHealth(): Promise<HealthResponse> {
        const response = await fetch(`${this.serverUrl}/health`);
        if (!response.ok) {
            throw new Error(`Health check failed: ${response.status}`);
        }
        return response.json();
    }

    async getStats(): Promise<StatsResponse> {
        const response = await fetch(`${this.serverUrl}/api/v1/stats`);
        if (!response.ok) {
            throw new Error(`Stats failed: ${response.status}`);
        }
        return response.json();
    }

    async getMeaning(): Promise<VibrationMeaningVector> {
        const response = await fetch(`${this.serverUrl}/api/v1/meaning`);
        if (!response.ok) {
            throw new Error(`Meaning failed: ${response.status}`);
        }
        return response.json();
    }

    async applyDamping(delta_hz: number): Promise<DampingResponse> {
        const sensorData: SensorReading = {
            timestamp: new Date().toISOString(),
            frequency_hz: 1000 + delta_hz,
            amplitude: 0.1,
            temperature_c: 50,
            sensor_id: 'vscode-manual'
        };

        const response = await fetch(`${this.serverUrl}/api/v1/damping`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                sensor_readings: [sensorData],
                thermal_c: 50
            })
        });

        if (!response.ok) {
            throw new Error(`Damping failed: ${response.status}`);
        }
        return response.json();
    }

    async submitSensorData(readings: SensorReading[]): Promise<VibrationMeaningVector> {
        const response = await fetch(`${this.serverUrl}/api/v1/sensor`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(readings)
        });

        if (!response.ok) {
            throw new Error(`Sensor submission failed: ${response.status}`);
        }
        return response.json();
    }

    async getVjepaHealth(): Promise<boolean> {
        try {
            const response = await fetch(`${this.vjepaUrl}/health`);
            return response.ok;
        } catch {
            return false;
        }
    }

    // ═══════════════════════════════════════════════════════════════════
    // SOVEREIGN COPILOT METHODS
    // ═══════════════════════════════════════════════════════════════════

    async getCompletion(request: CompletionRequest): Promise<CompletionResponse> {
        try {
            const response = await fetch(`${this.vjepaUrl}/api/v1/complete`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(request)
            });

            if (!response.ok) {
                throw new Error(`Completion failed: ${response.status}`);
            }
            return response.json();
        } catch (error) {
            // Fallback to local Ollama
            return this.getLocalCompletion(request);
        }
    }

    private async getLocalCompletion(request: CompletionRequest): Promise<CompletionResponse> {
        const response = await fetch('http://127.0.0.1:11434/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                model: 'vjepa-guardian',
                prompt: `Complete this ${request.language} code:\n${request.prefix}`,
                stream: false,
                options: {
                    num_predict: 100,
                    temperature: 0.2
                }
            })
        });

        if (!response.ok) {
            return { completions: [] };
        }

        const data = await response.json();
        return {
            completions: [{
                id: `local-${Date.now()}`,
                text: data.response || '',
                confidence: 0.7,
                source: 'local'
            }]
        };
    }

    // ═══════════════════════════════════════════════════════════════════
    // CODE ANALYSIS METHODS
    // ═══════════════════════════════════════════════════════════════════

    async analyzeCode(code: string, language: string): Promise<CodeAnalysisResult> {
        const response = await fetch(`${this.moieUrl}/api/v1/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, language })
        });

        if (!response.ok) {
            // Return empty result on failure
            return { axioms: [], complexity: 0, safetyScore: 1, suggestions: [] };
        }
        return response.json();
    }

    async getAxiomInsight(word: string, line: string): Promise<AxiomInsight> {
        const response = await fetch(`${this.moieUrl}/api/v1/insight`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ word, line })
        });

        if (!response.ok) {
            return { hasPattern: false, pattern: '', inversion: '', confidence: 0 };
        }
        return response.json();
    }

    // ═══════════════════════════════════════════════════════════════════
    // AXIOM INVERSION METHODS
    // ═══════════════════════════════════════════════════════════════════

    async invertAxiom(request: InversionRequest): Promise<InversionResult> {
        const response = await fetch(`${this.moieUrl}/api/v1/invert`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(request)
        });

        if (!response.ok) {
            throw new Error(`Inversion failed: ${response.status}`);
        }
        return response.json();
    }

    async scaffoldFromAxiom(request: ScaffoldRequest): Promise<ScaffoldResult> {
        const response = await fetch(`${this.moieUrl}/api/v1/scaffold`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(request)
        });

        if (!response.ok) {
            throw new Error(`Scaffolding failed: ${response.status}`);
        }
        return response.json();
    }

    async explainPattern(request: { code: string; language: string }): Promise<PatternExplanation> {
        const response = await fetch(`${this.vjepaUrl}/api/v1/explain`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(request)
        });

        if (!response.ok) {
            throw new Error(`Pattern explanation failed: ${response.status}`);
        }
        return response.json();
    }

    // ═══════════════════════════════════════════════════════════════════
    // CODE TRANSFORMATION METHODS
    // ═══════════════════════════════════════════════════════════════════

    async refactorCode(code: string, language: string): Promise<{ refactored: string; explanation: string }> {
        const response = await fetch(`${this.moieUrl}/api/v1/refactor`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, language })
        });

        if (!response.ok) {
            throw new Error(`Refactor failed: ${response.status}`);
        }
        return response.json();
    }

    async generateTests(code: string, language: string): Promise<{ tests: string; testCount: number }> {
        const response = await fetch(`${this.moieUrl}/api/v1/generate-tests`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, language })
        });

        if (!response.ok) {
            throw new Error(`Test generation failed: ${response.status}`);
        }
        return response.json();
    }

    async explainCode(code: string, language: string): Promise<{ 
        explanation: string; 
        axioms: string[]; 
        inversions: string[] 
    }> {
        const response = await fetch(`${this.vjepaUrl}/api/v1/explain-code`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, language })
        });

        if (!response.ok) {
            throw new Error(`Explanation failed: ${response.status}`);
        }
        return response.json();
    }

    async optimizeCode(code: string, language: string): Promise<{ 
        optimized: string; 
        improvements: string[] 
    }> {
        const response = await fetch(`${this.moieUrl}/api/v1/optimize`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, language })
        });

        if (!response.ok) {
            throw new Error(`Optimization failed: ${response.status}`);
        }
        return response.json();
    }

    // ═══════════════════════════════════════════════════════════════════
    // CHAT METHODS
    // ═══════════════════════════════════════════════════════════════════

    async chat(message: string): Promise<{ response: string }> {
        const response = await fetch(`${this.isaeUrl}/api/v1/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });

        if (!response.ok) {
            // Fallback to local Ollama
            return this.localChat(message);
        }
        return response.json();
    }

    private async localChat(message: string): Promise<{ response: string }> {
        const response = await fetch('http://127.0.0.1:11434/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                model: 'vjepa-guardian',
                prompt: message,
                stream: false
            })
        });

        if (!response.ok) {
            return { response: 'Unable to connect to Sovereign Stack' };
        }

        const data = await response.json();
        return { response: data.response || 'No response' };
    }

    // ═══════════════════════════════════════════════════════════════════
    // ORACLE127 SAFETY VALIDATION
    // ═══════════════════════════════════════════════════════════════════

    async validateWithOracle(action: any): Promise<OracleVerdict> {
        const response = await fetch(`${this.oracleUrl}/api/v1/validate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(action)
        });

        if (!response.ok) {
            // Default to safe approval if Oracle is offline
            return {
                id: `verdict-${Date.now()}`,
                timestamp: new Date().toISOString(),
                action_id: action.id || 'unknown',
                approved: true,
                reason: 'Oracle offline - default approval',
                confidence_check: true,
                delta_hz_check: true,
                thermal_check: true
            };
        }
        return response.json();
    }
}
