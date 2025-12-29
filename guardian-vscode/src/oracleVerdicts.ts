import * as vscode from 'vscode';
import { GuardianClient, OracleVerdict } from './guardianClient';

export class OracleVerdictsProvider implements vscode.TreeDataProvider<VerdictItem> {
    private _onDidChangeTreeData = new vscode.EventEmitter<VerdictItem | undefined | null | void>();
    readonly onDidChangeTreeData = this._onDidChangeTreeData.event;

    private verdicts: OracleVerdict[] = [];

    constructor(private readonly client: GuardianClient) {
        // Refresh every second
        setInterval(() => this.refresh(), 1000);
    }

    refresh(): void {
        this._onDidChangeTreeData.fire();
    }

    addVerdict(verdict: OracleVerdict): void {
        this.verdicts.unshift(verdict);
        if (this.verdicts.length > 20) {
            this.verdicts.pop();
        }
        this.refresh();
    }

    getTreeItem(element: VerdictItem): vscode.TreeItem {
        return element;
    }

    async getChildren(): Promise<VerdictItem[]> {
        if (this.verdicts.length === 0) {
            return [new VerdictItem({
                id: 'none',
                timestamp: new Date().toISOString(),
                action_id: '',
                approved: true,
                reason: 'No verdicts yet',
                confidence_check: true,
                delta_hz_check: true,
                thermal_check: true
            })];
        }

        return this.verdicts.map(v => new VerdictItem(v));
    }
}

class VerdictItem extends vscode.TreeItem {
    constructor(verdict: OracleVerdict) {
        const label = verdict.approved ? '✓ Approved' : '✗ Rejected';
        super(label, vscode.TreeItemCollapsibleState.None);

        this.description = verdict.reason.substring(0, 30);

        this.tooltip = new vscode.MarkdownString();
        this.tooltip.appendMarkdown(`**Oracle127 Verdict**\n\n`);
        this.tooltip.appendMarkdown(`- **Status:** ${verdict.approved ? 'Approved ✓' : 'Rejected ✗'}\n`);
        this.tooltip.appendMarkdown(`- **Reason:** ${verdict.reason}\n`);
        this.tooltip.appendMarkdown(`- **Confidence:** ${verdict.confidence_check ? '✓' : '✗'}\n`);
        this.tooltip.appendMarkdown(`- **Delta Hz:** ${verdict.delta_hz_check ? '✓' : '✗'}\n`);
        this.tooltip.appendMarkdown(`- **Thermal:** ${verdict.thermal_check ? '✓' : '✗'}\n`);
        this.tooltip.appendMarkdown(`- **Time:** ${verdict.timestamp}\n`);

        this.iconPath = new vscode.ThemeIcon(
            verdict.approved ? 'pass' : 'error',
            new vscode.ThemeColor(verdict.approved ? 'testing.iconPassed' : 'testing.iconFailed')
        );
    }
}
