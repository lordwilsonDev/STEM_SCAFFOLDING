import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

/**
 * GIT INTEGRATION
 * 
 * AI-powered Git features:
 * - Smart commit message generation
 * - PR description generation
 * - Diff summarization
 * - Branch naming suggestions
 * - Code review assistance
 */
export class GitIntegration implements vscode.Disposable {
    private client: GuardianClient;
    private disposables: vscode.Disposable[] = [];

    constructor(client: GuardianClient) {
        this.client = client;

        // Register commands
        this.disposables.push(
            vscode.commands.registerCommand('guardian.git.generateCommitMessage', () => this.generateCommitMessage()),
            vscode.commands.registerCommand('guardian.git.generatePRDescription', () => this.generatePRDescription()),
            vscode.commands.registerCommand('guardian.git.summarizeDiff', () => this.summarizeDiff()),
            vscode.commands.registerCommand('guardian.git.suggestBranchName', () => this.suggestBranchName()),
            vscode.commands.registerCommand('guardian.git.reviewChanges', () => this.reviewChanges())
        );
    }

    async generateCommitMessage() {
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '📝 Generating commit message...',
            cancellable: false
        }, async () => {
            try {
                // Get staged changes
                const diff = await this.getStagedDiff();
                
                if (!diff) {
                    vscode.window.showWarningMessage('No staged changes found');
                    return;
                }

                const result = await this.client.generateCommitMessage(diff);

                // Show in quick pick with options
                const selected = await vscode.window.showQuickPick([
                    { label: '📝 Conventional', detail: result.conventional },
                    { label: '📋 Descriptive', detail: result.descriptive },
                    { label: '⚡ Short', detail: result.short }
                ], {
                    placeHolder: 'Select commit message style'
                });

                if (selected) {
                    // Copy to clipboard
                    await vscode.env.clipboard.writeText(selected.detail || '');
                    vscode.window.showInformationMessage('✅ Commit message copied to clipboard');

                    // Also try to set it in SCM input
                    const gitExtension = vscode.extensions.getExtension('vscode.git');
                    if (gitExtension) {
                        const git = gitExtension.exports.getAPI(1);
                        if (git.repositories.length > 0) {
                            git.repositories[0].inputBox.value = selected.detail || '';
                        }
                    }
                }
            } catch (error) {
                vscode.window.showErrorMessage(`Failed to generate commit message: ${error}`);
            }
        });
    }

    async generatePRDescription() {
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '📋 Generating PR description...',
            cancellable: false
        }, async () => {
            try {
                const diff = await this.getBranchDiff();
                
                if (!diff) {
                    vscode.window.showWarningMessage('No changes found compared to main branch');
                    return;
                }

                const result = await this.client.generatePRDescription(diff);

                // Show in a new document
                const doc = await vscode.workspace.openTextDocument({
                    language: 'markdown',
                    content: result.description
                });
                
                await vscode.window.showTextDocument(doc);
                vscode.window.showInformationMessage('✅ PR description generated');
            } catch (error) {
                vscode.window.showErrorMessage(`Failed to generate PR description: ${error}`);
            }
        });
    }

    async summarizeDiff() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active editor');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '📊 Summarizing changes...',
            cancellable: false
        }, async () => {
            try {
                const diff = await this.getFileDiff(editor.document.uri);
                
                if (!diff) {
                    vscode.window.showInformationMessage('No changes in current file');
                    return;
                }

                const result = await this.client.summarizeDiff(diff);

                vscode.window.showInformationMessage(
                    `📊 Summary: ${result.summary}`,
                    'Copy'
                ).then(selection => {
                    if (selection === 'Copy') {
                        vscode.env.clipboard.writeText(result.summary);
                    }
                });
            } catch (error) {
                vscode.window.showErrorMessage(`Failed to summarize diff: ${error}`);
            }
        });
    }

    async suggestBranchName() {
        const description = await vscode.window.showInputBox({
            prompt: 'Describe what you\'re working on',
            placeHolder: 'e.g., Add user authentication with OAuth2'
        });

        if (!description) return;

        try {
            const result = await this.client.suggestBranchName(description);

            const selected = await vscode.window.showQuickPick(
                result.suggestions.map((s: string) => ({ label: s })),
                { placeHolder: 'Select branch name' }
            );

            if (selected) {
                await vscode.env.clipboard.writeText(selected.label);
                vscode.window.showInformationMessage(`✅ Branch name copied: ${selected.label}`);
            }
        } catch (error) {
            vscode.window.showErrorMessage(`Failed to suggest branch name: ${error}`);
        }
    }

    async reviewChanges() {
        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: '🔍 Reviewing changes...',
            cancellable: true
        }, async (progress, token) => {
            try {
                const diff = await this.getStagedDiff() || await this.getBranchDiff();
                
                if (!diff) {
                    vscode.window.showWarningMessage('No changes to review');
                    return;
                }

                const result = await this.client.reviewCode(diff);

                // Create webview panel for review
                const panel = vscode.window.createWebviewPanel(
                    'guardianCodeReview',
                    '🔍 Code Review',
                    vscode.ViewColumn.Beside,
                    { enableScripts: true }
                );

                panel.webview.html = this.getReviewHtml(result);
            } catch (error) {
                vscode.window.showErrorMessage(`Failed to review changes: ${error}`);
            }
        });
    }

    private async getStagedDiff(): Promise<string | null> {
        try {
            const gitExtension = vscode.extensions.getExtension('vscode.git');
            if (!gitExtension) return null;

            const git = gitExtension.exports.getAPI(1);
            if (git.repositories.length === 0) return null;

            const repo = git.repositories[0];
            const diff = await repo.diff(true); // true = staged
            return diff || null;
        } catch {
            return null;
        }
    }

    private async getBranchDiff(): Promise<string | null> {
        try {
            const gitExtension = vscode.extensions.getExtension('vscode.git');
            if (!gitExtension) return null;

            const git = gitExtension.exports.getAPI(1);
            if (git.repositories.length === 0) return null;

            const repo = git.repositories[0];
            const diff = await repo.diffWith('main');
            return diff || null;
        } catch {
            return null;
        }
    }

    private async getFileDiff(uri: vscode.Uri): Promise<string | null> {
        try {
            const gitExtension = vscode.extensions.getExtension('vscode.git');
            if (!gitExtension) return null;

            const git = gitExtension.exports.getAPI(1);
            if (git.repositories.length === 0) return null;

            const repo = git.repositories[0];
            const diff = await repo.diffWithHEAD(uri.fsPath);
            return diff || null;
        } catch {
            return null;
        }
    }

    private getReviewHtml(result: any): string {
        return `
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: var(--vscode-font-family); padding: 20px; }
        .section { margin: 20px 0; padding: 15px; border-radius: 8px; background: var(--vscode-editor-background); }
        .issue { padding: 10px; margin: 5px 0; border-left: 3px solid #f44336; }
        .suggestion { padding: 10px; margin: 5px 0; border-left: 3px solid #4CAF50; }
        .positive { padding: 10px; margin: 5px 0; border-left: 3px solid #2196F3; }
        h2 { color: var(--vscode-foreground); }
    </style>
</head>
<body>
    <h1>🔍 Code Review</h1>
    
    <div class="section">
        <h2>📊 Summary</h2>
        <p>${result.summary}</p>
        <p>Score: <strong>${result.score}/10</strong></p>
    </div>
    
    <div class="section">
        <h2>⚠️ Issues</h2>
        ${(result.issues || []).map((i: any) => `
            <div class="issue">
                <strong>${i.type}</strong>: ${i.description}<br>
                <em>Line ${i.line}: ${i.suggestion}</em>
            </div>
        `).join('') || '<p>No issues found! 🎉</p>'}
    </div>
    
    <div class="section">
        <h2>💡 Suggestions</h2>
        ${(result.suggestions || []).map((s: string) => `
            <div class="suggestion">${s}</div>
        `).join('') || '<p>No suggestions</p>'}
    </div>
    
    <div class="section">
        <h2>✅ Positives</h2>
        ${(result.positives || []).map((p: string) => `
            <div class="positive">${p}</div>
        `).join('') || '<p>Keep up the good work!</p>'}
    </div>
</body>
</html>`;
    }

    dispose() {
        this.disposables.forEach(d => d.dispose());
    }
}
