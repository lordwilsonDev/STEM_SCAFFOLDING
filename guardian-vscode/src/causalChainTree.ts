import * as vscode from 'vscode';
import { GuardianClient, CausalEvent } from './guardianClient';

export class CausalChainProvider implements vscode.TreeDataProvider<CausalEventItem> {
    private _onDidChangeTreeData = new vscode.EventEmitter<CausalEventItem | undefined | null | void>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;

    constructor(private readonly client: GuardianClient) {
        // Refresh every 500ms
        setInterval(() => this.refresh(), 500);
    }

    refresh(): void {
        this._onDidChangeTreeData.fire();
    }

    getTreeItem(element: CausalEventItem): vscode.TreeItem {
        return element;
    }

    async getChildren(): Promise<CausalEventItem[]> {
        try {
            const meaning = await this.client.getMeaning();
            return meaning.causal_chain.map(event => new CausalEventItem(event));
        } catch {
            return [new CausalEventItem({
                id: 'error',
                event_type: 'No connection',
                timestamp: new Date().toISOString(),
                frequency_hz: 0,
                amplitude: 0,
                confidence: 0
            })];
        }
    }
}

class CausalEventItem extends vscode.TreeItem {
    constructor(event: CausalEvent) {
        super(event.event_type, vscode.TreeItemCollapsibleState.None);

        const isBlue = event.confidence >= 0.85;
        const confidencePercent = (event.confidence * 100).toFixed(0);

        this.description = `${confidencePercent}%`;
        this.tooltip = `${event.event_type}\nConfidence: ${confidencePercent}%\nFrequency: ${event.frequency_hz} Hz\nAmplitude: ${event.amplitude}\nTime: ${event.timestamp}`;

        // Icon based on confidence
        this.iconPath = new vscode.ThemeIcon(
            'circle-filled',
            new vscode.ThemeColor(isBlue ? 'charts.blue' : 'charts.red')
        );

        // Context for right-click menu
        this.contextValue = isBlue ? 'stableEvent' : 'unstableEvent';
    }
}
