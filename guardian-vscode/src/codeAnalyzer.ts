import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

/**
 * CODE ANALYZER
 * 
 * Real-time axiom detection and pattern analysis using V-JEPA.
 * Identifies:
 * - Hidden axioms in code structure
 * - Invertible patterns
 * - Optimization opportunities
 * - Safety violations
 */
export class CodeAnalyzer implements vscode.Disposable {
    private client: GuardianClient;
    private diagnosticCollection: vscode.DiagnosticCollection;
    private decorationType: vscode.TextEditorDecorationType;
    private disposables: vscode.Disposable[] = [];

    constructor(client: GuardianClient) {
        this.client = client;
        
        // Create diagnostic collection for axiom insights
        this.diagnosticCollection = vscode.languages.createDiagnosticCollection('guardian');
        
        // Create decoration for axiom highlighting
        this.decorationType = vscode.window.createTextEditorDecorationType({
            backgroundColor: 'rgba(147, 112, 219, 0.1)',
            border: '1px solid rgba(147, 112, 219, 0.3)',
            borderRadius: '3px',
            after: {
                contentText: ' ⚡',
                color: 'rgba(147, 112, 219, 0.7)'
            }
        });

        // Watch for document changes
        this.disposables.push(
            vscode.workspace.onDidChangeTextDocument((e) => {
                this.debounceAnalyze(e.document);
            })
        );

        // Watch for active editor changes
        this.disposables.push(
            vscode.window.onDidChangeActiveTextEditor((editor) => {
                if (editor) {
                    this.analyzeDocument(editor.document);
                }
            })
        );
    }

    private debounceTimer: NodeJS.Timeout | null = null;
    
    private debounceAnalyze(document: vscode.TextDocument) {
        if (this.debounceTimer) {
            clearTimeout(this.debounceTimer);
        }
        this.debounceTimer = setTimeout(() => {
            this.analyzeDocument(document);
        }, 1000); // Analyze 1 second after last change
    }

    async analyzeCurrentFile() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active file to analyze');
            return;
        }
        
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🔍 Analyzing with V-JEPA...',
            cancellable: false
        }, async () => {
            await this.analyzeDocument(editor.document, true);
        });
    }

    async analyzeSelection() {
        const editor = vscode.window.activeTextEditor;
        if (!editor || editor.selection.isEmpty) {
            vscode.window.showWarningMessage('No selection to analyze');
            return;
        }

        const text = editor.document.getText(editor.selection);
        
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🔍 Analyzing selection...',
            cancellable: false
        }, async () => {
            try {
                const result = await this.client.analyzeCode(text, editor.document.languageId);
                this.showAnalysisResults(result);
            } catch (error) {
                vscode.window.showErrorMessage(`Analysis failed: ${error}`);
            }
        });
    }

    async analyzeWorkspace() {
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🔍 Analyzing workspace...',
            cancellable: true
        }, async (progress, token) => {
            const files = await vscode.workspace.findFiles('**/*.{ts,js,py,rs,swift}', '**/node_modules/**');
            
            let analyzed = 0;
            for (const file of files) {
                if (token.isCancellationRequested) break;
                
                const document = await vscode.workspace.openTextDocument(file);
                await this.analyzeDocument(document);
                
                analyzed++;
                progress.report({
                    increment: (100 / files.length),
                    message: `${analyzed}/${files.length} files`
                });
            }
            
            vscode.window.showInformationMessage(`✅ Analyzed ${analyzed} files`);
        });
    }

    private async analyzeDocument(document: vscode.TextDocument, showNotification = false) {
        try {
            const text = document.getText();
            const result = await this.client.analyzeCode(text, document.languageId);
            
            // Update diagnostics
            const diagnostics: vscode.Diagnostic[] = [];
            const decorations: vscode.DecorationOptions[] = [];
            
            for (const axiom of result.axioms || []) {
                const range = new vscode.Range(
                    axiom.startLine,
                    axiom.startCol,
                    axiom.endLine,
                    axiom.endCol
                );
                
                // Add diagnostic
                const diagnostic = new vscode.Diagnostic(
                    range,
                    `Axiom: ${axiom.pattern}\nInversion: ${axiom.inversion}`,
                    vscode.DiagnosticSeverity.Information
                );
                diagnostic.source = 'Guardian';
                diagnostic.code = 'axiom-detected';
                diagnostics.push(diagnostic);
                
                // Add decoration
                decorations.push({
                    range,
                    hoverMessage: new vscode.MarkdownString(
                        `**🔍 Axiom Pattern**\n\n` +
                        `*${axiom.pattern}*\n\n` +
                        `**Inversion:** ${axiom.inversion}\n\n` +
                        `[Apply Inversion](command:guardian.axiom.invert)`
                    )
                });
            }
            
            // Apply diagnostics
            this.diagnosticCollection.set(document.uri, diagnostics);
            
            // Apply decorations
            const editor = vscode.window.activeTextEditor;
            if (editor && editor.document.uri.toString() === document.uri.toString()) {
                editor.setDecorations(this.decorationType, decorations);
            }
            
            if (showNotification && diagnostics.length > 0) {
                vscode.window.showInformationMessage(
                    `🔍 Found ${diagnostics.length} axiom patterns`
                );
            }
        } catch (error) {
            console.error('Code analysis error:', error);
        }
    }

    private showAnalysisResults(result: any) {
        const panel = vscode.window.createWebviewPanel(
            'guardianAnalysis',
            '🔍 Code Analysis',
            vscode.ViewColumn.Beside,
            { enableScripts: true }
        );

        panel.webview.html = `
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: var(--vscode-font-family); padding: 20px; }
        .section { margin: 20px 0; padding: 15px; border-radius: 8px; background: var(--vscode-editor-background); }
        .axiom { padding: 10px; margin: 5px 0; border-left: 3px solid #9370db; }
        h2 { color: var(--vscode-foreground); }
        code { background: var(--vscode-textCodeBlock-background); padding: 2px 6px; border-radius: 4px; }
    </style>
</head>
<body>
    <h1>🔍 V-JEPA Code Analysis</h1>
    
    <div class="section">
        <h2>📊 Summary</h2>
        <p>Found <strong>${result.axioms?.length || 0}</strong> axiom patterns</p>
        <p>Complexity Score: <strong>${result.complexity || 'N/A'}</strong></p>
        <p>Safety Score: <strong>${result.safetyScore || 'N/A'}</strong></p>
    </div>
    
    <div class="section">
        <h2>⚡ Axioms Detected</h2>
        ${(result.axioms || []).map((a: any) => `
            <div class="axiom">
                <strong>${a.pattern}</strong><br>
                <em>Inversion: ${a.inversion}</em>
            </div>
        `).join('')}
    </div>
    
    <div class="section">
        <h2>💡 Optimization Suggestions</h2>
        ${(result.suggestions || []).map((s: string) => `<p>• ${s}</p>`).join('')}
    </div>
</body>
</html>`;
    }

    dispose() {
        this.diagnosticCollection.dispose();
        this.decorationType.dispose();
        this.disposables.forEach(d => d.dispose());
    }
}
