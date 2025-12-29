import * as vscode from 'vscode';
import { GuardianClient } from './guardianClient';
import { VJEPADashboardProvider } from './vjepaDashboard';
import { CausalChainProvider } from './causalChainTree';
import { OracleVerdictsProvider } from './oracleVerdicts';
import { SensorEditorProvider } from './sensorEditor';
import { SovereignCopilotProvider } from './sovereignCopilot';
import { CodeAnalyzer } from './codeAnalyzer';
import { AxiomInverter } from './axiomInverter';

let guardianClient: GuardianClient;
let statusBarItem: vscode.StatusBarItem;
let copilotProvider: SovereignCopilotProvider;

export async function activate(context: vscode.ExtensionContext) {
    console.log('🛡️ Guardian Protocol extension activating...');

    // ═══════════════════════════════════════════════════════════════════
    // WORKSPACE TRUST CHECK - Ask user to trust this workspace
    // ═══════════════════════════════════════════════════════════════════
    if (!vscode.workspace.isTrusted) {
        const trustResult = await vscode.window.showWarningMessage(
            '🛡️ Guardian Protocol requires workspace trust to enable AI-powered features.\n\n' +
            'This extension connects to your local Sovereign Stack for:\n' +
            '• V-JEPA semantic code analysis\n' +
            '• MoIE axiom inversion\n' +
            '• Oracle127 safety validation\n\n' +
            'Do you trust this workspace?',
            { modal: true },
            'Trust Workspace',
            'Cancel'
        );

        if (trustResult !== 'Trust Workspace') {
            vscode.window.showInformationMessage(
                '⚠️ Guardian Protocol running in restricted mode. AI features disabled.'
            );
            activateRestricted(context);
            return;
        }

        // Request workspace trust
        await vscode.workspace.requestWorkspaceTrust({
            modal: true
        });
    }

    // Full activation with trust
    await activateFull(context);
}

async function activateRestricted(context: vscode.ExtensionContext) {
    // Limited functionality without trust
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
    statusBarItem.text = '$(shield) Guardian (Restricted)';
    statusBarItem.tooltip = 'Guardian Protocol - Restricted Mode (No AI)';
    statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.warningBackground');
    statusBarItem.show();
    context.subscriptions.push(statusBarItem);
}

async function activateFull(context: vscode.ExtensionContext) {
    // Initialize Guardian client
    const config = vscode.workspace.getConfiguration('guardian');
    guardianClient = new GuardianClient(
        config.get('serverUrl') || 'http://127.0.0.1:8080',
        config.get('vjepaUrl') || 'http://127.0.0.1:8765'
    );

    // ═══════════════════════════════════════════════════════════════════
    // STATUS BAR
    // ═══════════════════════════════════════════════════════════════════
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
    statusBarItem.text = '$(shield) Guardian';
    statusBarItem.tooltip = 'Guardian Protocol - Click for status';
    statusBarItem.command = 'guardian.showDashboard';
    context.subscriptions.push(statusBarItem);

    updateStatusBar();
    const statusInterval = setInterval(updateStatusBar, 2000);
    context.subscriptions.push({ dispose: () => clearInterval(statusInterval) });

    // ═══════════════════════════════════════════════════════════════════
    // SOVEREIGN COPILOT - Inline Code Completions
    // ═══════════════════════════════════════════════════════════════════
    copilotProvider = new SovereignCopilotProvider(guardianClient, context);
    
    // Register for all languages
    const copilotDisposable = vscode.languages.registerInlineCompletionItemProvider(
        { pattern: '**/*' },
        copilotProvider
    );
    context.subscriptions.push(copilotDisposable);

    // ═══════════════════════════════════════════════════════════════════
    // CODE ANALYZER - Real-time axiom detection
    // ═══════════════════════════════════════════════════════════════════
    const codeAnalyzer = new CodeAnalyzer(guardianClient);
    context.subscriptions.push(codeAnalyzer);

    // ═══════════════════════════════════════════════════════════════════
    // AXIOM INVERTER - One-click pattern inversion
    // ═══════════════════════════════════════════════════════════════════
    const axiomInverter = new AxiomInverter(guardianClient);
    context.subscriptions.push(axiomInverter);

    // ═══════════════════════════════════════════════════════════════════
    // REGISTER ALL COMMANDS
    // ═══════════════════════════════════════════════════════════════════
    context.subscriptions.push(
        // Core commands
        vscode.commands.registerCommand('guardian.start', startGuardianServer),
        vscode.commands.registerCommand('guardian.stop', stopGuardianServer),
        vscode.commands.registerCommand('guardian.showDashboard', showDashboard),
        vscode.commands.registerCommand('guardian.applyDamping', applyManualDamping),
        vscode.commands.registerCommand('guardian.runBenchmark', runBenchmark),
        
        // Copilot commands
        vscode.commands.registerCommand('guardian.copilot.trigger', () => copilotProvider.trigger()),
        vscode.commands.registerCommand('guardian.copilot.accept', () => copilotProvider.accept()),
        vscode.commands.registerCommand('guardian.copilot.reject', () => copilotProvider.reject()),
        vscode.commands.registerCommand('guardian.copilot.nextSuggestion', () => copilotProvider.next()),
        vscode.commands.registerCommand('guardian.copilot.prevSuggestion', () => copilotProvider.previous()),
        
        // Analyzer commands
        vscode.commands.registerCommand('guardian.analyze.file', () => codeAnalyzer.analyzeCurrentFile()),
        vscode.commands.registerCommand('guardian.analyze.selection', () => codeAnalyzer.analyzeSelection()),
        vscode.commands.registerCommand('guardian.analyze.workspace', () => codeAnalyzer.analyzeWorkspace()),
        
        // Axiom inversion commands
        vscode.commands.registerCommand('guardian.axiom.invert', () => axiomInverter.invertSelection()),
        vscode.commands.registerCommand('guardian.axiom.scaffold', () => axiomInverter.scaffoldFromAxiom()),
        vscode.commands.registerCommand('guardian.axiom.explain', () => axiomInverter.explainPattern()),
        
        // Quick actions
        vscode.commands.registerCommand('guardian.quickFix', showQuickFix),
        vscode.commands.registerCommand('guardian.refactor', refactorWithVJEPA),
        vscode.commands.registerCommand('guardian.generateTests', generateTests),
        vscode.commands.registerCommand('guardian.explainCode', explainCode),
        vscode.commands.registerCommand('guardian.optimizeCode', optimizeCode),
        
        // Chat commands
        vscode.commands.registerCommand('guardian.chat.open', openSovereignChat),
        vscode.commands.registerCommand('guardian.chat.ask', askSovereignStack)
    );

    // ═══════════════════════════════════════════════════════════════════
    // WEBVIEW PROVIDERS
    // ═══════════════════════════════════════════════════════════════════
    const dashboardProvider = new VJEPADashboardProvider(context.extensionUri, guardianClient);
    context.subscriptions.push(
        vscode.window.registerWebviewViewProvider('guardian.dashboard', dashboardProvider)
    );

    // ═══════════════════════════════════════════════════════════════════
    // TREE VIEW PROVIDERS
    // ═══════════════════════════════════════════════════════════════════
    const causalChainProvider = new CausalChainProvider(guardianClient);
    context.subscriptions.push(
        vscode.window.registerTreeDataProvider('guardian.causalChain', causalChainProvider)
    );

    const oracleProvider = new OracleVerdictsProvider(guardianClient);
    context.subscriptions.push(
        vscode.window.registerTreeDataProvider('guardian.oracleVerdicts', oracleProvider)
    );

    // ═══════════════════════════════════════════════════════════════════
    // CUSTOM EDITOR
    // ═══════════════════════════════════════════════════════════════════
    context.subscriptions.push(
        SensorEditorProvider.register(context, guardianClient)
    );

    // ═══════════════════════════════════════════════════════════════════
    // CODE LENS PROVIDER - Inline actions
    // ═══════════════════════════════════════════════════════════════════
    const codeLensProvider = new GuardianCodeLensProvider(guardianClient);
    context.subscriptions.push(
        vscode.languages.registerCodeLensProvider({ pattern: '**/*' }, codeLensProvider)
    );

    // ═══════════════════════════════════════════════════════════════════
    // HOVER PROVIDER - Axiom insights on hover
    // ═══════════════════════════════════════════════════════════════════
    const hoverProvider = new GuardianHoverProvider(guardianClient);
    context.subscriptions.push(
        vscode.languages.registerHoverProvider({ pattern: '**/*' }, hoverProvider)
    );

    // ═══════════════════════════════════════════════════════════════════
    // CODE ACTION PROVIDER - Quick fixes
    // ═══════════════════════════════════════════════════════════════════
    const codeActionProvider = new GuardianCodeActionProvider(guardianClient);
    context.subscriptions.push(
        vscode.languages.registerCodeActionsProvider({ pattern: '**/*' }, codeActionProvider)
    );

    // ═══════════════════════════════════════════════════════════════════
    // AUTO-START IF CONFIGURED
    // ═══════════════════════════════════════════════════════════════════
    if (config.get('autoStart')) {
        startGuardianServer();
    }

    // Show welcome message on first run
    const hasShownWelcome = context.globalState.get('guardian.welcomeShown');
    if (!hasShownWelcome) {
        showWelcomeMessage();
        context.globalState.update('guardian.welcomeShown', true);
    }

    statusBarItem.show();
    console.log('✅ Guardian Protocol extension activated with FULL capabilities');
    vscode.window.showInformationMessage('🛡️ Guardian Protocol activated - Sovereign Copilot ready!');
}

// ═══════════════════════════════════════════════════════════════════════════
// COMMAND IMPLEMENTATIONS
// ═══════════════════════════════════════════════════════════════════════════

async function updateStatusBar() {
    try {
        const health = await guardianClient.getHealth();
        if (health.status === 'healthy') {
            const tps = health.vjepa_tps || 0;
            statusBarItem.text = `$(shield) Guardian ✓ ${tps} tps`;
            statusBarItem.backgroundColor = undefined;
        } else {
            statusBarItem.text = '$(shield) Guardian ⚠';
            statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.warningBackground');
        }
    } catch {
        statusBarItem.text = '$(shield) Guardian ✗';
        statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.errorBackground');
    }
}

async function startGuardianServer() {
    const terminal = vscode.window.createTerminal('Guardian Server');
    terminal.show();
    terminal.sendText('cd ~/STEM_SCAFFOLDING/GUARDIAN_PROTOCOL && ./infrastructure/guardian-service.sh start');
    vscode.window.showInformationMessage('🛡️ Guardian Server starting...');
}

async function stopGuardianServer() {
    const terminal = vscode.window.createTerminal('Guardian Server');
    terminal.show();
    terminal.sendText('cd ~/STEM_SCAFFOLDING/GUARDIAN_PROTOCOL && ./infrastructure/guardian-service.sh stop');
    vscode.window.showInformationMessage('🛑 Guardian Server stopping...');
}

async function showDashboard() {
    await vscode.commands.executeCommand('guardian.dashboard.focus');
}

async function applyManualDamping() {
    const config = vscode.workspace.getConfiguration('guardian');
    const maxDelta = config.get<number>('maxDeltaHz') || 10;

    const input = await vscode.window.showInputBox({
        prompt: `Enter damping delta (Hz, max ±${maxDelta})`,
        placeHolder: '0.0',
        validateInput: (value) => {
            const num = parseFloat(value);
            if (isNaN(num)) return 'Please enter a number';
            if (Math.abs(num) > maxDelta) return `Exceeds MAX_DELTA_HZ (±${maxDelta})`;
            return null;
        }
    });

    if (input !== undefined) {
        const delta = parseFloat(input);
        try {
            const result = await guardianClient.applyDamping(delta);
            if (result.verdict?.approved) {
                vscode.window.showInformationMessage(`✅ Damping +${delta} Hz approved by Oracle127`);
            } else {
                vscode.window.showWarningMessage(`❌ Damping rejected: ${result.verdict?.reason}`);
            }
        } catch (error) {
            vscode.window.showErrorMessage(`Failed to apply damping: ${error}`);
        }
    }
}

async function runBenchmark() {
    const terminal = vscode.window.createTerminal('Guardian Benchmark');
    terminal.show();
    terminal.sendText('~/STEM_SCAFFOLDING/GUARDIAN_PROTOCOL/deployment/target/release/guardian-bench');
}

async function showQuickFix() {
    await vscode.commands.executeCommand('editor.action.quickFix');
}

async function refactorWithVJEPA() {
    const editor = vscode.window.activeTextEditor;
    if (!editor) return;

    const selection = editor.selection;
    const text = editor.document.getText(selection);
    
    vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: '🧠 V-JEPA analyzing code pattern...',
        cancellable: true
    }, async (progress, token) => {
        try {
            const result = await guardianClient.refactorCode(text, editor.document.languageId);
            
            if (token.isCancellationRequested) return;
            
            const edit = new vscode.WorkspaceEdit();
            edit.replace(editor.document.uri, selection, result.refactored);
            await vscode.workspace.applyEdit(edit);
            
            vscode.window.showInformationMessage(`✅ Refactored: ${result.explanation}`);
        } catch (error) {
            vscode.window.showErrorMessage(`Refactor failed: ${error}`);
        }
    });
}

async function generateTests() {
    const editor = vscode.window.activeTextEditor;
    if (!editor) return;

    const text = editor.document.getText();
    
    vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: '🧪 Generating tests with axiom inversion...',
        cancellable: true
    }, async (progress, token) => {
        try {
            const result = await guardianClient.generateTests(text, editor.document.languageId);
            
            if (token.isCancellationRequested) return;
            
            // Create test file
            const testUri = vscode.Uri.parse(editor.document.uri.toString().replace(/\.(\w+)$/, '.test.$1'));
            const edit = new vscode.WorkspaceEdit();
            edit.createFile(testUri, { ignoreIfExists: true });
            edit.insert(testUri, new vscode.Position(0, 0), result.tests);
            await vscode.workspace.applyEdit(edit);
            
            // Open the test file
            await vscode.window.showTextDocument(testUri);
            
            vscode.window.showInformationMessage(`✅ Generated ${result.testCount} tests`);
        } catch (error) {
            vscode.window.showErrorMessage(`Test generation failed: ${error}`);
        }
    });
}

async function explainCode() {
    const editor = vscode.window.activeTextEditor;
    if (!editor) return;

    const selection = editor.selection;
    const text = selection.isEmpty 
        ? editor.document.getText()
        : editor.document.getText(selection);

    vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: '🔍 V-JEPA semantic analysis...',
        cancellable: true
    }, async (progress, token) => {
        try {
            const result = await guardianClient.explainCode(text, editor.document.languageId);
            
            if (token.isCancellationRequested) return;
            
            // Show in output panel
            const outputChannel = vscode.window.createOutputChannel('Guardian Explanation');
            outputChannel.clear();
            outputChannel.appendLine('═══════════════════════════════════════════════════════');
            outputChannel.appendLine('  🧠 V-JEPA SEMANTIC CODE EXPLANATION');
            outputChannel.appendLine('═══════════════════════════════════════════════════════');
            outputChannel.appendLine('');
            outputChannel.appendLine(result.explanation);
            outputChannel.appendLine('');
            outputChannel.appendLine('📊 AXIOMS DETECTED:');
            result.axioms.forEach((axiom: string, i: number) => {
                outputChannel.appendLine(`  ${i + 1}. ${axiom}`);
            });
            outputChannel.appendLine('');
            outputChannel.appendLine('🔄 POTENTIAL INVERSIONS:');
            result.inversions.forEach((inv: string, i: number) => {
                outputChannel.appendLine(`  ${i + 1}. ${inv}`);
            });
            outputChannel.show();
        } catch (error) {
            vscode.window.showErrorMessage(`Explanation failed: ${error}`);
        }
    });
}

async function optimizeCode() {
    const editor = vscode.window.activeTextEditor;
    if (!editor) return;

    const selection = editor.selection;
    const text = selection.isEmpty 
        ? editor.document.getText()
        : editor.document.getText(selection);

    vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: '⚡ MoIE optimization analysis...',
        cancellable: true
    }, async (progress, token) => {
        try {
            const result = await guardianClient.optimizeCode(text, editor.document.languageId);
            
            if (token.isCancellationRequested) return;
            
            const edit = new vscode.WorkspaceEdit();
            const range = selection.isEmpty 
                ? new vscode.Range(0, 0, editor.document.lineCount, 0)
                : selection;
            edit.replace(editor.document.uri, range, result.optimized);
            await vscode.workspace.applyEdit(edit);
            
            vscode.window.showInformationMessage(
                `✅ Optimized: ${result.improvements.join(', ')}`
            );
        } catch (error) {
            vscode.window.showErrorMessage(`Optimization failed: ${error}`);
        }
    });
}

async function openSovereignChat() {
    // Create webview panel for chat
    const panel = vscode.window.createWebviewPanel(
        'guardianChat',
        '🧠 Sovereign Chat',
        vscode.ViewColumn.Beside,
        {
            enableScripts: true,
            retainContextWhenHidden: true
        }
    );
    
    panel.webview.html = getChatWebviewContent();
}

async function askSovereignStack() {
    const question = await vscode.window.showInputBox({
        prompt: 'Ask the Sovereign Stack',
        placeHolder: 'How can I improve this code pattern?'
    });
    
    if (question) {
        const result = await guardianClient.chat(question);
        vscode.window.showInformationMessage(`🧠 ${result.response}`);
    }
}

function showWelcomeMessage() {
    vscode.window.showInformationMessage(
        '🛡️ Welcome to Guardian Protocol! Your Sovereign Copilot is ready.\n\n' +
        'Press Cmd+Shift+G to access the command palette.',
        'Show Dashboard',
        'Start Server',
        'Learn More'
    ).then(selection => {
        if (selection === 'Show Dashboard') {
            showDashboard();
        } else if (selection === 'Start Server') {
            startGuardianServer();
        } else if (selection === 'Learn More') {
            vscode.env.openExternal(vscode.Uri.parse('https://github.com/lord-protocol/guardian'));
        }
    });
}

function getChatWebviewContent(): string {
    return `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sovereign Chat</title>
    <style>
        body { font-family: var(--vscode-font-family); padding: 20px; }
        .chat-container { display: flex; flex-direction: column; height: 100vh; }
        .messages { flex: 1; overflow-y: auto; padding: 10px; }
        .message { padding: 10px; margin: 5px 0; border-radius: 8px; }
        .user { background: var(--vscode-button-background); color: var(--vscode-button-foreground); }
        .assistant { background: var(--vscode-editor-background); border: 1px solid var(--vscode-panel-border); }
        .input-area { display: flex; gap: 10px; }
        input { flex: 1; padding: 10px; }
        button { padding: 10px 20px; }
    </style>
</head>
<body>
    <div class="chat-container">
        <h2>🧠 Sovereign Stack Chat</h2>
        <div class="messages" id="messages"></div>
        <div class="input-area">
            <input type="text" id="input" placeholder="Ask the Sovereign Stack..." />
            <button onclick="sendMessage()">Send</button>
        </div>
    </div>
    <script>
        const vscode = acquireVsCodeApi();
        function sendMessage() {
            const input = document.getElementById('input');
            const message = input.value.trim();
            if (message) {
                vscode.postMessage({ type: 'chat', message });
                addMessage('user', message);
                input.value = '';
            }
        }
        function addMessage(role, content) {
            const messages = document.getElementById('messages');
            const div = document.createElement('div');
            div.className = 'message ' + role;
            div.textContent = content;
            messages.appendChild(div);
            messages.scrollTop = messages.scrollHeight;
        }
        window.addEventListener('message', event => {
            if (event.data.type === 'response') {
                addMessage('assistant', event.data.content);
            }
        });
        document.getElementById('input').addEventListener('keypress', e => {
            if (e.key === 'Enter') sendMessage();
        });
    </script>
</body>
</html>`;
}

// ═══════════════════════════════════════════════════════════════════════════
// CODE LENS PROVIDER
// ═══════════════════════════════════════════════════════════════════════════

class GuardianCodeLensProvider implements vscode.CodeLensProvider {
    constructor(private client: GuardianClient) {}

    provideCodeLenses(document: vscode.TextDocument): vscode.CodeLens[] {
        const lenses: vscode.CodeLens[] = [];
        const text = document.getText();
        
        // Add lens at top of file
        lenses.push(new vscode.CodeLens(
            new vscode.Range(0, 0, 0, 0),
            {
                title: '🧠 Explain with V-JEPA',
                command: 'guardian.explainCode'
            }
        ));

        lenses.push(new vscode.CodeLens(
            new vscode.Range(0, 0, 0, 0),
            {
                title: '⚡ Optimize',
                command: 'guardian.optimizeCode'
            }
        ));

        lenses.push(new vscode.CodeLens(
            new vscode.Range(0, 0, 0, 0),
            {
                title: '🧪 Generate Tests',
                command: 'guardian.generateTests'
            }
        ));

        return lenses;
    }
}

// ═══════════════════════════════════════════════════════════════════════════
// HOVER PROVIDER
// ═══════════════════════════════════════════════════════════════════════════

class GuardianHoverProvider implements vscode.HoverProvider {
    constructor(private client: GuardianClient) {}

    async provideHover(
        document: vscode.TextDocument,
        position: vscode.Position
    ): Promise<vscode.Hover | undefined> {
        const wordRange = document.getWordRangeAtPosition(position);
        if (!wordRange) return undefined;

        const word = document.getText(wordRange);
        const line = document.lineAt(position.line).text;

        try {
            // Get axiom insight for this pattern
            const insight = await this.client.getAxiomInsight(word, line);
            if (insight && insight.hasPattern) {
                return new vscode.Hover([
                    new vscode.MarkdownString(`**🔍 Axiom Pattern Detected**`),
                    new vscode.MarkdownString(`*${insight.pattern}*`),
                    new vscode.MarkdownString(`\n**Inversion:** ${insight.inversion}`),
                    new vscode.MarkdownString(`\n[Apply Inversion](command:guardian.axiom.invert)`)
                ]);
            }
        } catch {
            // Silently fail for performance
        }

        return undefined;
    }
}

// ═══════════════════════════════════════════════════════════════════════════
// CODE ACTION PROVIDER
// ═══════════════════════════════════════════════════════════════════════════

class GuardianCodeActionProvider implements vscode.CodeActionProvider {
    constructor(private client: GuardianClient) {}

    provideCodeActions(
        document: vscode.TextDocument,
        range: vscode.Range
    ): vscode.CodeAction[] {
        const actions: vscode.CodeAction[] = [];

        // Add Guardian quick actions
        const explainAction = new vscode.CodeAction(
            '🧠 Explain with V-JEPA',
            vscode.CodeActionKind.QuickFix
        );
        explainAction.command = {
            command: 'guardian.explainCode',
            title: 'Explain Code'
        };
        actions.push(explainAction);

        const refactorAction = new vscode.CodeAction(
            '🔄 Refactor with MoIE',
            vscode.CodeActionKind.RefactorRewrite
        );
        refactorAction.command = {
            command: 'guardian.refactor',
            title: 'Refactor Code'
        };
        actions.push(refactorAction);

        const invertAction = new vscode.CodeAction(
            '⚡ Invert Axiom',
            vscode.CodeActionKind.RefactorRewrite
        );
        invertAction.command = {
            command: 'guardian.axiom.invert',
            title: 'Invert Axiom'
        };
        actions.push(invertAction);

        return actions;
    }
}

export function deactivate() {
    console.log('Guardian Protocol extension deactivated');
}
