import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

/**
 * AXIOM INVERTER
 * 
 * The core innovation - one-click pattern inversion using MoIE.
 * 
 * "Inversion is Illumination"
 * 
 * Takes any code pattern and finds its inverse:
 * - Pull → Push
 * - Sync → Async  
 * - Imperative → Declarative
 * - Monolith → Microservice
 * - And 1000s more...
 */
export class AxiomInverter implements vscode.Disposable {
    private client: GuardianClient;
    private disposables: vscode.Disposable[] = [];
    private outputChannel: vscode.OutputChannel;

    constructor(client: GuardianClient) {
        this.client = client;
        this.outputChannel = vscode.window.createOutputChannel('Axiom Inverter');
    }

    async invertSelection() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active editor');
            return;
        }

        const selection = editor.selection;
        const text = selection.isEmpty 
            ? editor.document.lineAt(selection.active.line).text
            : editor.document.getText(selection);

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '⚡ Inverting axiom...',
            cancellable: true
        }, async (progress, token) => {
            try {
                const result = await this.client.invertAxiom({
                    code: text,
                    language: editor.document.languageId,
                    context: this.getContext(editor)
                });

                if (token.isCancellationRequested) return;

                // Show preview with diff
                const preview = await this.showInversionPreview(text, result);
                
                if (preview === 'apply') {
                    const range = selection.isEmpty
                        ? editor.document.lineAt(selection.active.line).range
                        : selection;
                    
                    const edit = new vscode.WorkspaceEdit();
                    edit.replace(editor.document.uri, range, result.inverted);
                    await vscode.workspace.applyEdit(edit);
                    
                    vscode.window.showInformationMessage(
                        `✅ Applied: ${result.pattern} → ${result.inversedPattern}`
                    );
                }
            } catch (error) {
                vscode.window.showErrorMessage(`Inversion failed: ${error}`);
            }
        });
    }

    async scaffoldFromAxiom() {
        const axiom = await vscode.window.showInputBox({
            prompt: 'Enter the axiom to scaffold from',
            placeHolder: 'e.g., "synchronous file reader with error handling"'
        });

        if (!axiom) return;

        const language = await vscode.window.showQuickPick([
            'typescript',
            'python',
            'rust',
            'swift',
            'javascript',
            'go'
        ], {
            placeHolder: 'Select target language'
        });

        if (!language) return;

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🏗️ Scaffolding from axiom...',
            cancellable: true
        }, async (progress, token) => {
            try {
                const result = await this.client.scaffoldFromAxiom({
                    axiom,
                    language,
                    includeTests: true,
                    includeDocumentation: true
                });

                if (token.isCancellationRequested) return;

                // Create new file with scaffolded code
                const doc = await vscode.workspace.openTextDocument({
                    language,
                    content: result.code
                });
                
                await vscode.window.showTextDocument(doc);
                
                // Log the axiom tree
                this.outputChannel.clear();
                this.outputChannel.appendLine('═══════════════════════════════════════════════════════');
                this.outputChannel.appendLine('  🏗️ AXIOM SCAFFOLD RESULTS');
                this.outputChannel.appendLine('═══════════════════════════════════════════════════════');
                this.outputChannel.appendLine('');
                this.outputChannel.appendLine(`📌 Original Axiom: ${axiom}`);
                this.outputChannel.appendLine(`🔄 Inversions Applied: ${result.inversionsApplied}`);
                this.outputChannel.appendLine('');
                this.outputChannel.appendLine('📊 Axiom Tree:');
                result.axiomTree.forEach((node: string, i: number) => {
                    this.outputChannel.appendLine(`  ${'  '.repeat(i)}└─ ${node}`);
                });
                this.outputChannel.appendLine('');
                this.outputChannel.appendLine('💡 Generated Components:');
                result.components.forEach((c: string) => {
                    this.outputChannel.appendLine(`  • ${c}`);
                });
                this.outputChannel.show();
                
                vscode.window.showInformationMessage(
                    `✅ Scaffolded ${result.components.length} components from axiom`
                );
            } catch (error) {
                vscode.window.showErrorMessage(`Scaffolding failed: ${error}`);
            }
        });
    }

    async explainPattern() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active editor');
            return;
        }

        const selection = editor.selection;
        const text = selection.isEmpty 
            ? editor.document.getText()
            : editor.document.getText(selection);

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🧠 Analyzing pattern...',
            cancellable: true
        }, async (progress, token) => {
            try {
                const result = await this.client.explainPattern({
                    code: text,
                    language: editor.document.languageId
                });

                if (token.isCancellationRequested) return;

                // Show explanation in panel
                const panel = vscode.window.createWebviewPanel(
                    'patternExplanation',
                    '🧠 Pattern Analysis',
                    vscode.ViewColumn.Beside,
                    { enableScripts: true }
                );

                panel.webview.html = this.getExplanationHtml(result);
            } catch (error) {
                vscode.window.showErrorMessage(`Pattern analysis failed: ${error}`);
            }
        });
    }

    private getContext(editor: vscode.TextEditor): any {
        const doc = editor.document;
        const pos = editor.selection.active;
        
        return {
            fileName: doc.fileName,
            language: doc.languageId,
            lineNumber: pos.line,
            surroundingCode: this.getSurroundingCode(doc, pos, 10)
        };
    }

    private getSurroundingCode(doc: vscode.TextDocument, pos: vscode.Position, lines: number): string {
        const startLine = Math.max(0, pos.line - lines);
        const endLine = Math.min(doc.lineCount - 1, pos.line + lines);
        
        const result: string[] = [];
        for (let i = startLine; i <= endLine; i++) {
            result.push(doc.lineAt(i).text);
        }
        return result.join('\n');
    }

    private async showInversionPreview(original: string, result: any): Promise<string | undefined> {
        const panel = vscode.window.createWebviewPanel(
            'inversionPreview',
            '⚡ Inversion Preview',
            vscode.ViewColumn.Beside,
            { enableScripts: true }
        );

        return new Promise((resolve) => {
            panel.webview.html = `
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: var(--vscode-font-family); padding: 20px; }
        .diff { display: flex; gap: 20px; }
        .panel { flex: 1; padding: 15px; border-radius: 8px; }
        .original { background: rgba(255, 100, 100, 0.1); }
        .inverted { background: rgba(100, 255, 100, 0.1); }
        pre { background: var(--vscode-textCodeBlock-background); padding: 15px; border-radius: 8px; overflow-x: auto; }
        .info { padding: 10px; margin: 10px 0; background: var(--vscode-editor-background); border-radius: 8px; }
        .buttons { display: flex; gap: 10px; margin-top: 20px; }
        button { padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        .apply { background: #4CAF50; color: white; }
        .cancel { background: #666; color: white; }
    </style>
</head>
<body>
    <h1>⚡ Axiom Inversion</h1>
    
    <div class="info">
        <strong>Pattern:</strong> ${result.pattern} → ${result.inversedPattern}<br>
        <strong>Confidence:</strong> ${(result.confidence * 100).toFixed(1)}%<br>
        <strong>Oracle127:</strong> ${result.oracleApproved ? '✅ Approved' : '⚠️ Review Required'}
    </div>
    
    <div class="diff">
        <div class="panel original">
            <h3>❌ Original</h3>
            <pre>${escapeHtml(original)}</pre>
        </div>
        <div class="panel inverted">
            <h3>✅ Inverted</h3>
            <pre>${escapeHtml(result.inverted)}</pre>
        </div>
    </div>
    
    <div class="buttons">
        <button class="apply" onclick="apply()">Apply Inversion</button>
        <button class="cancel" onclick="cancel()">Cancel</button>
    </div>
    
    <script>
        const vscode = acquireVsCodeApi();
        function apply() { vscode.postMessage({ action: 'apply' }); }
        function cancel() { vscode.postMessage({ action: 'cancel' }); }
        
        function escapeHtml(text) {
            return text.replace(/[&<>"']/g, m => ({
                '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
            })[m]);
        }
    </script>
</body>
</html>`;

            panel.webview.onDidReceiveMessage(message => {
                panel.dispose();
                resolve(message.action);
            });

            panel.onDidDispose(() => {
                resolve(undefined);
            });
        });

        function escapeHtml(text: string): string {
            return text
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
        }
    }

    private getExplanationHtml(result: any): string {
        return `
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: var(--vscode-font-family); padding: 20px; }
        .section { margin: 20px 0; padding: 15px; border-radius: 8px; background: var(--vscode-editor-background); }
        .axiom { padding: 10px; margin: 5px 0; border-left: 3px solid #9370db; }
        .inversion { padding: 10px; margin: 5px 0; border-left: 3px solid #4CAF50; }
        h2 { color: var(--vscode-foreground); }
    </style>
</head>
<body>
    <h1>🧠 Pattern Explanation</h1>
    
    <div class="section">
        <h2>📌 Core Pattern</h2>
        <p>${result.corePattern}</p>
    </div>
    
    <div class="section">
        <h2>⚡ Detected Axioms</h2>
        ${result.axioms.map((a: any) => `
            <div class="axiom">
                <strong>${a.name}</strong><br>
                <em>${a.description}</em>
            </div>
        `).join('')}
    </div>
    
    <div class="section">
        <h2>🔄 Possible Inversions</h2>
        ${result.inversions.map((i: any) => `
            <div class="inversion">
                <strong>${i.from} → ${i.to}</strong><br>
                <em>${i.benefit}</em>
            </div>
        `).join('')}
    </div>
    
    <div class="section">
        <h2>💡 V-JEPA Semantic Analysis</h2>
        <p>${result.semanticAnalysis}</p>
    </div>
</body>
</html>`;
    }

    dispose() {
        this.outputChannel.dispose();
        this.disposables.forEach(d => d.dispose());
    }
}
