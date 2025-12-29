import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

export class VJEPADashboardProvider implements vscode.WebviewViewProvider {
    private _view?: vscode.WebviewView;
    private _pollingInterval?: NodeJS.Timeout;

    constructor(
        private readonly extensionUri: vscode.Uri,
        private readonly client: GuardianClient
    ) { }

    resolveWebviewView(webviewView: vscode.WebviewView) {
        this._view = webviewView;

        webviewView.webview.options = {
            enableScripts: true,
            localResourceRoots: [this.extensionUri]
        };

        webviewView.webview.html = this.getHtmlContent();

        // Handle messages from webview
        webviewView.webview.onDidReceiveMessage(async (message) => {
            switch (message.type) {
                case 'applyDamping':
                    await vscode.commands.executeCommand('guardian.applyDamping');
                    break;
                case 'refresh':
                    await this.updateDashboard();
                    break;
            }
        });

        // Start polling
        const config = vscode.workspace.getConfiguration('guardian');
        const interval = config.get<number>('pollingInterval') || 100;

        this._pollingInterval = setInterval(() => this.updateDashboard(), interval);

        webviewView.onDidDispose(() => {
            if (this._pollingInterval) {
                clearInterval(this._pollingInterval);
            }
        });
    }

    private async updateDashboard() {
        if (!this._view) return;

        try {
            const stats = await this.client.getStats();
            const health = await this.client.getHealth();

            this._view.webview.postMessage({
                type: 'update',
                data: {
                    stats,
                    health,
                    timestamp: new Date().toISOString()
                }
            });
        } catch (error) {
            this._view.webview.postMessage({
                type: 'error',
                message: 'Connection failed'
            });
        }
    }

    private getHtmlContent(): string {
        return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>V-JEPA Dashboard</title>
    <style>
        :root {
            --bg-primary: #1a1a2e;
            --bg-secondary: #16213e;
            --bg-glass: rgba(255, 255, 255, 0.05);
            --text-primary: #ffffff;
            --text-secondary: #a0a0a0;
            --accent-blue: #00d4ff;
            --accent-red: #ff4757;
            --accent-green: #00d26a;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, var(--bg-primary), var(--bg-secondary));
            color: var(--text-primary);
            min-height: 100vh;
            padding: 16px;
        }
        
        .header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 20px;
        }
        
        .header h1 {
            font-size: 18px;
            font-weight: 600;
        }
        
        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        .status-dot.healthy { background: var(--accent-green); }
        .status-dot.degraded { background: orange; }
        .status-dot.offline { background: var(--accent-red); }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .card {
            background: var(--bg-glass);
            backdrop-filter: blur(10px);
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            padding: 16px;
            margin-bottom: 16px;
        }
        
        .card h3 {
            font-size: 14px;
            color: var(--text-secondary);
            margin-bottom: 12px;
        }
        
        .metric {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        
        .metric-value {
            font-size: 24px;
            font-weight: bold;
            font-family: 'SF Mono', monospace;
        }
        
        .metric-value.blue { color: var(--accent-blue); }
        .metric-value.red { color: var(--accent-red); }
        .metric-value.green { color: var(--accent-green); }
        
        .confidence-gauge {
            width: 100%;
            height: 12px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 6px;
            overflow: hidden;
            margin-top: 8px;
        }
        
        .confidence-fill {
            height: 100%;
            transition: width 0.3s, background 0.3s;
            border-radius: 6px;
        }
        
        .confidence-fill.blue { background: var(--accent-blue); }
        .confidence-fill.red { background: var(--accent-red); }
        
        .stats-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
        }
        
        .stat-item {
            text-align: center;
        }
        
        .stat-value {
            font-size: 20px;
            font-weight: bold;
            color: var(--accent-blue);
        }
        
        .stat-label {
            font-size: 11px;
            color: var(--text-secondary);
        }
        
        button {
            width: 100%;
            padding: 12px;
            background: var(--accent-blue);
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: opacity 0.2s;
        }
        
        button:hover {
            opacity: 0.8;
        }
        
        .error {
            color: var(--accent-red);
            text-align: center;
            padding: 20px;
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="status-dot" id="statusDot"></div>
        <h1>🧠 V-JEPA Guardian</h1>
    </div>
    
    <div class="card">
        <h3>Confidence</h3>
        <div class="metric">
            <span>Status</span>
            <span class="metric-value" id="confidenceStatus">--</span>
        </div>
        <div class="confidence-gauge">
            <div class="confidence-fill" id="confidenceFill" style="width: 0%"></div>
        </div>
    </div>
    
    <div class="card">
        <h3>Damping Stats</h3>
        <div class="stats-grid">
            <div class="stat-item">
                <div class="stat-value" id="totalCommands">0</div>
                <div class="stat-label">Commands</div>
            </div>
            <div class="stat-item">
                <div class="stat-value" id="approvalRate">100%</div>
                <div class="stat-label">Approval</div>
            </div>
            <div class="stat-item">
                <div class="stat-value" id="avgDelta">0.0</div>
                <div class="stat-label">Avg Δ Hz</div>
            </div>
            <div class="stat-item">
                <div class="stat-value" id="clamped">0</div>
                <div class="stat-label">Clamped</div>
            </div>
        </div>
    </div>
    
    <div class="card">
        <h3>System</h3>
        <div class="metric">
            <span>Redis</span>
            <span id="redisStatus">--</span>
        </div>
        <div class="metric">
            <span>V-JEPA</span>
            <span id="vjepaStatus">--</span>
        </div>
        <div class="metric">
            <span>Version</span>
            <span id="version">--</span>
        </div>
    </div>
    
    <button onclick="applyDamping()">Apply Manual Damping</button>
    
    <div class="error" id="errorMessage" style="display: none;"></div>
    
    <script>
        const vscode = acquireVsCodeApi();
        
        window.addEventListener('message', event => {
            const message = event.data;
            
            if (message.type === 'update') {
                updateUI(message.data);
            } else if (message.type === 'error') {
                showError(message.message);
            }
        });
        
        function updateUI(data) {
            const { stats, health } = data;
            
            // Status dot
            const statusDot = document.getElementById('statusDot');
            statusDot.className = 'status-dot ' + (health.status || 'offline');
            
            // Confidence
            const confidence = stats.damping.avg_confidence || 0;
            const isBlue = confidence >= 0.85;
            
            document.getElementById('confidenceStatus').textContent = 
                (confidence * 100).toFixed(0) + '% ' + (isBlue ? '🔵' : '🔴');
            document.getElementById('confidenceStatus').className = 
                'metric-value ' + (isBlue ? 'blue' : 'red');
            
            const fill = document.getElementById('confidenceFill');
            fill.style.width = (confidence * 100) + '%';
            fill.className = 'confidence-fill ' + (isBlue ? 'blue' : 'red');
            
            // Stats
            document.getElementById('totalCommands').textContent = stats.damping.total_commands;
            document.getElementById('approvalRate').textContent = 
                (stats.oracle.approval_rate * 100).toFixed(0) + '%';
            document.getElementById('avgDelta').textContent = 
                stats.damping.avg_delta_hz.toFixed(1);
            document.getElementById('clamped').textContent = stats.damping.max_delta_clamped;
            
            // System
            document.getElementById('redisStatus').textContent = health.redis ? '✓' : '✗';
            document.getElementById('vjepaStatus').textContent = health.vjepa ? '✓' : '✗';
            document.getElementById('version').textContent = 'v' + health.version;
            
            // Hide error
            document.getElementById('errorMessage').style.display = 'none';
        }
        
        function showError(message) {
            document.getElementById('errorMessage').textContent = message;
            document.getElementById('errorMessage').style.display = 'block';
        }
        
        function applyDamping() {
            vscode.postMessage({ type: 'applyDamping' });
        }
    </script>
</body>
</html>`;
    }
}
