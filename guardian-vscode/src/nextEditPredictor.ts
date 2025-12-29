import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';

/**
 * NEXT EDIT SUGGESTIONS (NES)
 * 
 * Like GitHub Copilot NES - predicts not just WHAT to type,
 * but WHERE your next edit will be.
 * 
 * Uses V-JEPA temporal prediction to understand code flow
 * and anticipate developer intent.
 */
export class NextEditPredictor implements vscode.Disposable {
    private client: GuardianClient;
    private disposables: vscode.Disposable[] = [];
    private decorationType: vscode.TextEditorDecorationType;
    private predictedPosition: vscode.Position | null = null;
    private enabled: boolean = true;

    constructor(client: GuardianClient) {
        this.client = client;

        // Create decoration for predicted edit location
        this.decorationType = vscode.window.createTextEditorDecorationType({
            after: {
                contentText: ' ◆',
                color: 'rgba(147, 112, 219, 0.5)',
                fontStyle: 'italic'
            },
            backgroundColor: 'rgba(147, 112, 219, 0.05)',
            borderRadius: '2px'
        });

        // Track edits to learn patterns
        this.disposables.push(
            vscode.workspace.onDidChangeTextDocument((e) => {
                this.onDocumentChange(e);
            })
        );

        // Predict on cursor movement
        this.disposables.push(
            vscode.window.onDidChangeTextEditorSelection((e) => {
                this.predictNextEdit(e.textEditor);
            })
        );
    }

    private editHistory: Array<{
        position: vscode.Position;
        type: 'insert' | 'delete' | 'replace';
        text: string;
    }> = [];

    private async onDocumentChange(e: vscode.TextDocumentChangeEvent) {
        // Track edit patterns
        for (const change of e.contentChanges) {
            this.editHistory.push({
                position: new vscode.Position(change.range.start.line, change.range.start.character),
                type: change.text.length > 0 ? 'insert' : 'delete',
                text: change.text
            });
        }

        // Keep only last 20 edits
        if (this.editHistory.length > 20) {
            this.editHistory.shift();
        }
    }

    private async predictNextEdit(editor: vscode.TextEditor) {
        if (!this.enabled) return;

        const doc = editor.document;
        const currentPos = editor.selection.active;

        try {
            // Get surrounding context
            const context = {
                filePath: doc.uri.fsPath,
                language: doc.languageId,
                currentLine: currentPos.line,
                currentCol: currentPos.character,
                recentEdits: this.editHistory.slice(-5),
                surroundingCode: this.getSurroundingCode(doc, currentPos, 10)
            };

            // Call V-JEPA for prediction
            const prediction = await this.client.predictNextEdit(context);

            if (prediction && prediction.confidence > 0.7) {
                this.showPrediction(editor, prediction);
            } else {
                this.clearPrediction(editor);
            }
        } catch {
            // Silently fail for performance
        }
    }

    private showPrediction(editor: vscode.TextEditor, prediction: any) {
        const position = new vscode.Position(prediction.line, prediction.column);
        this.predictedPosition = position;

        const decoration: vscode.DecorationOptions = {
            range: new vscode.Range(position, position),
            hoverMessage: new vscode.MarkdownString(
                `**🔮 Next Edit Predicted**\n\n` +
                `${prediction.description}\n\n` +
                `Confidence: ${(prediction.confidence * 100).toFixed(0)}%\n\n` +
                `[Jump to Location](command:guardian.nes.jump)`
            )
        };

        editor.setDecorations(this.decorationType, [decoration]);
    }

    private clearPrediction(editor: vscode.TextEditor) {
        this.predictedPosition = null;
        editor.setDecorations(this.decorationType, []);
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

    jumpToPrediction() {
        if (this.predictedPosition) {
            const editor = vscode.window.activeTextEditor;
            if (editor) {
                editor.selection = new vscode.Selection(this.predictedPosition, this.predictedPosition);
                editor.revealRange(new vscode.Range(this.predictedPosition, this.predictedPosition));
            }
        }
    }

    toggle() {
        this.enabled = !this.enabled;
        if (!this.enabled) {
            const editor = vscode.window.activeTextEditor;
            if (editor) this.clearPrediction(editor);
        }
    }

    dispose() {
        this.decorationType.dispose();
        this.disposables.forEach(d => d.dispose());
    }
}
