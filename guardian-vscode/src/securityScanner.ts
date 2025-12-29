import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

/**
 * SECURITY SCANNER
 * 
 * Real-time security vulnerability detection powered by Oracle127.
 * Scans for:
 * - OWASP Top 10 vulnerabilities
 * - Hardcoded secrets & credentials
 * - SQL injection patterns
 * - XSS vulnerabilities
 * - Insecure cryptographic patterns
 * - Dependency vulnerabilities
 */
export class SecurityScanner implements vscode.Disposable {
    private client: GuardianClient;
    private diagnosticCollection: vscode.DiagnosticCollection;
    private disposables: vscode.Disposable[] = [];
    private statusBarItem: vscode.StatusBarItem;

    constructor(client: GuardianClient) {
        this.client = client;
        this.diagnosticCollection = vscode.languages.createDiagnosticCollection('guardian-security');

        // Status bar for security status
        this.statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 99);
        this.statusBarItem.text = '$(shield) Secure';
        this.statusBarItem.tooltip = 'Oracle127 Security Scanner';
        this.statusBarItem.command = 'guardian.security.showReport';
        this.statusBarItem.show();

        // Scan on save
        this.disposables.push(
            vscode.workspace.onDidSaveTextDocument((doc) => {
                this.scanDocument(doc);
            })
        );

        // Scan on open
        this.disposables.push(
            vscode.workspace.onDidOpenTextDocument((doc) => {
                this.scanDocument(doc);
            })
        );
    }

    async scanDocument(document: vscode.TextDocument) {
        const text = document.getText();
        const language = document.languageId;

        try {
            const result = await this.client.scanSecurity({
                code: text,
                language,
                filePath: document.uri.fsPath
            });

            const diagnostics: vscode.Diagnostic[] = [];

            for (const vuln of result.vulnerabilities || []) {
                const range = new vscode.Range(
                    vuln.startLine,
                    vuln.startCol,
                    vuln.endLine,
                    vuln.endCol
                );

                const severity = this.getSeverity(vuln.severity);
                
                const diagnostic = new vscode.Diagnostic(
                    range,
                    `🔒 ${vuln.type}: ${vuln.description}\n\nFix: ${vuln.fix}`,
                    severity
                );
                diagnostic.source = 'Oracle127';
                diagnostic.code = vuln.id;
                diagnostic.tags = vuln.severity === 'critical' ? [vscode.DiagnosticTag.Deprecated] : [];
                
                diagnostics.push(diagnostic);
            }

            this.diagnosticCollection.set(document.uri, diagnostics);
            this.updateStatusBar(result);
        } catch {
            // Silent fail
        }
    }

    async scanWorkspace() {
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🔒 Scanning workspace for vulnerabilities...',
            cancellable: true
        }, async (progress, token) => {
            const files = await vscode.workspace.findFiles(
                '**/*.{ts,js,py,rs,swift,java,go,rb,php}',
                '**/node_modules/**'
            );

            let scanned = 0;
            let totalVulns = 0;

            for (const file of files) {
                if (token.isCancellationRequested) break;

                const doc = await vscode.workspace.openTextDocument(file);
                await this.scanDocument(doc);
                
                scanned++;
                const diags = this.diagnosticCollection.get(doc.uri);
                totalVulns += diags?.length || 0;

                progress.report({
                    increment: 100 / files.length,
                    message: `${scanned}/${files.length} files (${totalVulns} issues)`
                });
            }

            this.showSecurityReport(scanned, totalVulns);
        });
    }

    private getSeverity(level: string): vscode.DiagnosticSeverity {
        switch (level) {
            case 'critical': return vscode.DiagnosticSeverity.Error;
            case 'high': return vscode.DiagnosticSeverity.Error;
            case 'medium': return vscode.DiagnosticSeverity.Warning;
            case 'low': return vscode.DiagnosticSeverity.Information;
            default: return vscode.DiagnosticSeverity.Hint;
        }
    }

    private updateStatusBar(result: any) {
        const critical = (result.vulnerabilities || []).filter((v: any) => v.severity === 'critical').length;
        const high = (result.vulnerabilities || []).filter((v: any) => v.severity === 'high').length;
        const total = result.vulnerabilities?.length || 0;

        if (critical > 0) {
            this.statusBarItem.text = `$(shield) ⚠ ${critical} Critical`;
            this.statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.errorBackground');
        } else if (high > 0) {
            this.statusBarItem.text = `$(shield) ${high} High`;
            this.statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.warningBackground');
        } else if (total > 0) {
            this.statusBarItem.text = `$(shield) ${total} Issues`;
            this.statusBarItem.backgroundColor = undefined;
        } else {
            this.statusBarItem.text = '$(shield) Secure';
            this.statusBarItem.backgroundColor = undefined;
        }
    }

    private showSecurityReport(filesScanned: number, totalVulns: number) {
        vscode.window.showInformationMessage(
            `🔒 Security Scan Complete\n\n` +
            `Files scanned: ${filesScanned}\n` +
            `Issues found: ${totalVulns}`,
            'Show Details'
        ).then(selection => {
            if (selection === 'Show Details') {
                vscode.commands.executeCommand('workbench.action.problems.focus');
            }
        });
    }

    dispose() {
        this.diagnosticCollection.dispose();
        this.statusBarItem.dispose();
        this.disposables.forEach(d => d.dispose());
    }
}
