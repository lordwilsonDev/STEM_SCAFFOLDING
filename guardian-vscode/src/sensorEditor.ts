import * as vscode from 'vscode';
import { GuardianClient, SensorReading } from './guardianClient';

/**
 * Custom Editor for .sensor files
 * Provides visual editing of vibration sensor data
 */
export class SensorEditorProvider implements vscode.CustomTextEditorProvider {
    public static readonly viewType = 'guardian.sensorEditor';

    constructor(
        private readonly context: vscode.ExtensionContext,
        private readonly client: GuardianClient
    ) { }

    public static register(context: vscode.ExtensionContext, client: GuardianClient): vscode.Disposable {
        const provider = new SensorEditorProvider(context, client);
        const registration = vscode.window.registerCustomEditorProvider(
            SensorEditorProvider.viewType,
            provider
        );
        return registration;
    }

    async resolveCustomTextEditor(
        document: vscode.TextDocument,
        webviewPanel: vscode.WebviewPanel,
        _token: vscode.CancellationToken
    ): Promise<void> {
        webviewPanel.webview.options = {
            enableScripts: true,
            localResourceRoots: [this.context.extensionUri]
        };

        webviewPanel.webview.html = this.getHtml(document);

        // Handle messages from webview
        webviewPanel.webview.onDidReceiveMessage(async (message) => {
            switch (message.type) {
                case 'update':
                    this.updateDocument(document, message.data);
                    break;
                case 'analyze':
                    await this.analyzeSensorData(document, webviewPanel);
                    break;
            }
        });

        // Update webview when document changes
        const changeDocumentSubscription = vscode.workspace.onDidChangeTextDocument(e => {
            if (e.document.uri.toString() === document.uri.toString()) {
                webviewPanel.webview.postMessage({
                    type: 'documentUpdate',
                    data: this.parseSensorData(document.getText())
                });
            }
        });

        webviewPanel.onDidDispose(() => {
            changeDocumentSubscription.dispose();
        });
    }

    private parseSensorData(text: string): SensorReading[] {
        try {
            return JSON.parse(text);
        } catch {
            return [];
        }
    }

    private async updateDocument(document: vscode.TextDocument, data: SensorReading[]): Promise<void> {
        const edit = new vscode.WorkspaceEdit();
        edit.replace(
            document.uri,
            new vscode.Range(0, 0, document.lineCount, 0),
            JSON.stringify(data, null, 2)
        );
        await vscode.workspace.applyEdit(edit);
    }

    private async analyzeSensorData(
        document: vscode.TextDocument,
        webviewPanel: vscode.WebviewPanel
    ): Promise<void> {
        try {
            const readings = this.parseSensorData(document.getText());
            if (readings.length === 0) {
                vscode.window.showWarningMessage('No sensor data to analyze');
                return;
            }

            const meaning = await this.client.submitSensorData(readings);
            webviewPanel.webview.postMessage({
                type: 'analysisResult',
                data: meaning
            });

            vscode.window.showInformationMessage(
                `V-JEPA Analysis: Confidence ${(meaning.confidence * 100).toFixed(0)}%, ` +
                `Rotor Stress ${(meaning.rotor_stress * 100).toFixed(0)}%`
            );
        } catch (error) {
            vscode.window.showErrorMessage(`Analysis failed: ${error}`);
        }
    }

    private getHtml(document: vscode.TextDocument): string {
        const sensorData = this.parseSensorData(document.getText());

        return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sensor Data Editor</title>
    <style>
        :root {
            --bg: #1e1e1e;
            --text: #d4d4d4;
            --accent: #00d4ff;
            --border: #3c3c3c;
        }
        
        body {
            font-family: 'Segoe UI', sans-serif;
            background: var(--bg);
            color: var(--text);
            padding: 20px;
            margin: 0;
        }
        
        h2 {
            color: var(--accent);
            margin-bottom: 16px;
        }
        
        .toolbar {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }
        
        button {
            padding: 8px 16px;
            background: var(--accent);
            color: #000;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-weight: 600;
        }
        
        button:hover {
            opacity: 0.8;
        }
        
        button.secondary {
            background: var(--border);
            color: var(--text);
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
        }
        
        th, td {
            border: 1px solid var(--border);
            padding: 10px;
            text-align: left;
        }
        
        th {
            background: #2d2d2d;
            color: var(--accent);
        }
        
        input {
            width: 100%;
            background: var(--bg);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 6px;
            border-radius: 4px;
        }
        
        input:focus {
            outline: none;
            border-color: var(--accent);
        }
        
        .analysis-result {
            margin-top: 20px;
            padding: 16px;
            background: #2d2d2d;
            border-radius: 8px;
            display: none;
        }
        
        .analysis-result.visible {
            display: block;
        }
        
        .metric {
            display: flex;
            justify-content: space-between;
            margin-bottom: 8px;
        }
        
        .metric-value {
            font-weight: bold;
            color: var(--accent);
        }
    </style>
</head>
<body>
    <h2>🎚️ Sensor Data Editor</h2>
    
    <div class="toolbar">
        <button onclick="addReading()">+ Add Reading</button>
        <button class="secondary" onclick="analyze()">🧠 Analyze with V-JEPA</button>
        <button class="secondary" onclick="saveData()">💾 Save</button>
    </div>
    
    <table id="dataTable">
        <thead>
            <tr>
                <th>Timestamp</th>
                <th>Frequency (Hz)</th>
                <th>Amplitude</th>
                <th>Temperature (°C)</th>
                <th>Sensor ID</th>
                <th></th>
            </tr>
        </thead>
        <tbody id="tableBody">
        </tbody>
    </table>
    
    <div class="analysis-result" id="analysisResult">
        <h3>V-JEPA Analysis Result</h3>
        <div class="metric">
            <span>Confidence</span>
            <span class="metric-value" id="resConfidence">--</span>
        </div>
        <div class="metric">
            <span>Rotor Stress</span>
            <span class="metric-value" id="resRotorStress">--</span>
        </div>
        <div class="metric">
            <span>Physical Abstraction</span>
            <span class="metric-value" id="resPhysical">--</span>
        </div>
        <div class="metric">
            <span>Damping Prediction</span>
            <span class="metric-value" id="resDamping">--</span>
        </div>
    </div>
    
    <script>
        const vscode = acquireVsCodeApi();
        let sensorData = ${JSON.stringify(sensorData)};
        
        function renderTable() {
            const tbody = document.getElementById('tableBody');
            tbody.innerHTML = sensorData.map((reading, index) => \`
                <tr>
                    <td><input type="text" value="\${reading.timestamp}" onchange="updateReading(\${index}, 'timestamp', this.value)"></td>
                    <td><input type="number" value="\${reading.frequency_hz}" onchange="updateReading(\${index}, 'frequency_hz', parseFloat(this.value))"></td>
                    <td><input type="number" step="0.01" value="\${reading.amplitude}" onchange="updateReading(\${index}, 'amplitude', parseFloat(this.value))"></td>
                    <td><input type="number" value="\${reading.temperature_c}" onchange="updateReading(\${index}, 'temperature_c', parseFloat(this.value))"></td>
                    <td><input type="text" value="\${reading.sensor_id}" onchange="updateReading(\${index}, 'sensor_id', this.value)"></td>
                    <td><button class="secondary" onclick="removeReading(\${index})">✕</button></td>
                </tr>
            \`).join('');
        }
        
        function addReading() {
            sensorData.push({
                timestamp: new Date().toISOString(),
                frequency_hz: 1000,
                amplitude: 0.1,
                temperature_c: 50,
                sensor_id: 'sensor1'
            });
            renderTable();
        }
        
        function updateReading(index, field, value) {
            sensorData[index][field] = value;
        }
        
        function removeReading(index) {
            sensorData.splice(index, 1);
            renderTable();
        }
        
        function saveData() {
            vscode.postMessage({ type: 'update', data: sensorData });
        }
        
        function analyze() {
            vscode.postMessage({ type: 'analyze' });
        }
        
        window.addEventListener('message', event => {
            const message = event.data;
            
            if (message.type === 'documentUpdate') {
                sensorData = message.data;
                renderTable();
            } else if (message.type === 'analysisResult') {
                const result = message.data;
                document.getElementById('resConfidence').textContent = 
                    (result.confidence * 100).toFixed(0) + '%';
                document.getElementById('resRotorStress').textContent = 
                    (result.rotor_stress * 100).toFixed(0) + '%';
                document.getElementById('resPhysical').textContent = 
                    (result.physical_abstraction * 100).toFixed(0) + '%';
                document.getElementById('resDamping').textContent = 
                    result.damping_prediction.toFixed(2) + ' Hz';
                document.getElementById('analysisResult').classList.add('visible');
            }
        });
        
        renderTable();
    </script>
</body>
</html>`;
    }
}
