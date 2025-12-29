import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

/**
 * SOVEREIGN COPILOT
 * 
 * AI-powered inline code completions using the Sovereign Stack:
 * - V-JEPA for semantic understanding
 * - MoIE for axiom inversion
 * - Oracle127 for safety validation
 * 
 * Unlike GitHub Copilot, this runs 100% LOCALLY on your Mac Mini M4.
 * Your code never leaves your machine. Full sovereignty.
 */
export class SovereignCopilotProvider implements vscode.InlineCompletionItemProvider {
    private client: GuardianClient;
    private context: vscode.ExtensionContext;
    private currentCompletions: vscode.InlineCompletionItem[] = [];
    private currentIndex: number = 0;
    private statusBarItem: vscode.StatusBarItem;
    private isEnabled: boolean = true;
    private debounceTimer: NodeJS.Timeout | null = null;
    private lastRequestTime: number = 0;
    private cache: Map<string, vscode.InlineCompletionItem[]> = new Map();

    constructor(client: GuardianClient, context: vscode.ExtensionContext) {
        this.client = client;
        this.context = context;
        
        // Status bar for copilot status
        this.statusBarItem = vscode.window.createStatusBarItem(
            vscode.StatusBarAlignment.Right,
            100
        );
        this.statusBarItem.text = '$(sparkle) Sovereign';
        this.statusBarItem.tooltip = 'Sovereign Copilot - Powered by V-JEPA';
        this.statusBarItem.command = 'guardian.copilot.toggle';
        this.statusBarItem.show();
        
        context.subscriptions.push(this.statusBarItem);
        
        // Register toggle command
        context.subscriptions.push(
            vscode.commands.registerCommand('guardian.copilot.toggle', () => {
                this.toggle();
            })
        );
    }

    async provideInlineCompletionItems(
        document: vscode.TextDocument,
        position: vscode.Position,
        context: vscode.InlineCompletionContext,
        token: vscode.CancellationToken
    ): Promise<vscode.InlineCompletionItem[] | vscode.InlineCompletionList | null> {
        if (!this.isEnabled) return null;
        
        // Debounce rapid requests
        const now = Date.now();
        if (now - this.lastRequestTime < 100) {
            return null;
        }
        this.lastRequestTime = now;

        // Get context around cursor
        const linePrefix = document.lineAt(position.line).text.substring(0, position.character);
        const lineSuffix = document.lineAt(position.line).text.substring(position.character);
        
        // Get surrounding lines for context
        const startLine = Math.max(0, position.line - 10);
        const endLine = Math.min(document.lineCount - 1, position.line + 5);
        const contextLines: string[] = [];
        
        for (let i = startLine; i <= endLine; i++) {
            if (i === position.line) {
                contextLines.push(linePrefix + '█' + lineSuffix); // Cursor marker
            } else {
                contextLines.push(document.lineAt(i).text);
            }
        }

        // Check cache
        const cacheKey = `${document.uri.toString()}:${position.line}:${linePrefix}`;
        if (this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey) || null;
        }

        // Update status
        this.statusBarItem.text = '$(loading~spin) Thinking...';

        try {
            // Call Sovereign Stack for completion
            const response = await this.client.getCompletion({
                prefix: contextLines.slice(0, position.line - startLine + 1).join('\n'),
                suffix: contextLines.slice(position.line - startLine + 1).join('\n'),
                language: document.languageId,
                filePath: document.uri.fsPath,
                linePrefix,
                lineSuffix,
                cursorLine: position.line,
                cursorColumn: position.character
            });

            if (token.isCancellationRequested) return null;

            // Convert response to inline completions
            const completions = response.completions.map((completion: any) => {
                const item = new vscode.InlineCompletionItem(
                    completion.text,
                    new vscode.Range(position, position)
                );
                
                // Add command to track acceptance
                item.command = {
                    command: 'guardian.copilot.accepted',
                    title: 'Completion Accepted',
                    arguments: [completion.id]
                };
                
                return item;
            });

            this.currentCompletions = completions;
            this.currentIndex = 0;

            // Cache results
            this.cache.set(cacheKey, completions);
            
            // Clear old cache entries
            if (this.cache.size > 100) {
                const firstKey = this.cache.keys().next().value;
                if (firstKey) this.cache.delete(firstKey);
            }

            this.statusBarItem.text = `$(sparkle) Sovereign (${completions.length})`;
            
            return completions;
        } catch (error) {
            console.error('Sovereign Copilot error:', error);
            this.statusBarItem.text = '$(sparkle) Sovereign';
            return null;
        }
    }

    toggle() {
        this.isEnabled = !this.isEnabled;
        if (this.isEnabled) {
            this.statusBarItem.text = '$(sparkle) Sovereign';
            this.statusBarItem.tooltip = 'Sovereign Copilot - Enabled';
            vscode.window.showInformationMessage('🧠 Sovereign Copilot enabled');
        } else {
            this.statusBarItem.text = '$(sparkle) Sovereign (off)';
            this.statusBarItem.tooltip = 'Sovereign Copilot - Disabled';
            vscode.window.showInformationMessage('Sovereign Copilot disabled');
        }
    }

    trigger() {
        // Manually trigger completion
        vscode.commands.executeCommand('editor.action.inlineSuggest.trigger');
    }

    accept() {
        vscode.commands.executeCommand('editor.action.inlineSuggest.commit');
    }

    reject() {
        vscode.commands.executeCommand('editor.action.inlineSuggest.hide');
    }

    next() {
        vscode.commands.executeCommand('editor.action.inlineSuggest.showNext');
    }

    previous() {
        vscode.commands.executeCommand('editor.action.inlineSuggest.showPrevious');
    }
}
