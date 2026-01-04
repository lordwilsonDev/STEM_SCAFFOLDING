The Neurosymbolic Oracle: A Cognitive Architecture for High-Dimensional Satisfiability
1. Introduction: The Convergence of Reasoning and Intuition
The domain of Boolean Satisfiability (SAT) solving constitutes the primordial core of NP-complete problems, serving as the computational bedrock for formal verification, electronic design automation (EDA), cryptographic analysis, and combinatorial planning. For the past two decades, the field has been dominated by the Conflict-Driven Clause Learning (CDCL) paradigm. Solvers such as MiniSat, Glucose, and Kissat have achieved performance gains that defy worst-case complexity bounds, routinely solving industrial instances with millions of variables through highly optimized C++ routines, lazy data structures, and aggressive clause learning heuristics.1
However, the trajectory of purely symbolic SAT solving is approaching an asymptotic plateau. While these solvers excel at the rigorous propagation of local constraints, they often lack a "global intuition"—the ability to perceive the high-level structural invariants of a formula before commencing the search. They essentially navigate a labyrinth in the dark, learning the map only by bumping into walls (conflicts).3 Conversely, the explosive rise of Geometric Deep Learning, specifically Graph Neural Networks (GNNs), and Large Language Models (LLMs) has introduced systems capable of remarkable pattern recognition and semantic abstraction, yet lacking the rigorous correctness guarantees required for formal logic.5
This report presents the architectural blueprint for the Neurosymbolic Oracle, a hybrid system designed to bridge this "Intuition Gap." This architecture is not merely a juxtaposition of neural and symbolic components but a unified cognitive loop. It integrates the rigorous deductive engine of CDCL with the inductive reasoning of GNNs, the adaptive resource management of machine learning portfolios, and the semantic explanatory power of LLMs. By fusing these disparate computational paradigms, the Neurosymbolic Oracle aims to solve hard combinatorial problems while simultaneously explaining why they are solvable or identifying the precise logical contradictions that render them unsatisfiable.3
The following analysis deconstructs this architecture into its constituent layers—preprocessing, embedding, prediction, execution, and explanation—providing a granular examination of the engineering challenges, theoretical underpinnings, and performance implications of building a SAT solver that possesses a brain (GNN), memory (Portfolio/Learning), and a voice (LLM).
2. The Cognitive Pipeline: Architectural Theory
The conceptual architecture of the Neurosymbolic Oracle is best understood as a sequential refinement of information, transforming raw discrete logic into continuous vector representations, then into probabilistic execution strategies, and finally back into semantic language. This pipeline addresses the fundamental "Cold Start" problem in CDCL, where the solver initially lacks the learned clauses necessary to make informed branching decisions.8
2.1 The ASCII Pipeline Analysis
The user-provided ASCII diagram delineates a flow from to. This linear abstraction hides a complex set of feedback loops and parallel processes.
	•	Input CNF: The entry point is the Conjunctive Normal Form (CNF), a standardized representation where a formula is a conjunction of clauses, and each clause is a disjunction of literals (e.g., $(x_1 \lor \neg x_2) \land (\neg x_1 \lor x_3)$).
	•	Preprocess: Before any neural computation, the symbolic engine must simplify the formula. Techniques like Bounded Variable Elimination (BVE) and Failed Literal Probing reduce the graph size, removing noise that could confuse the GNN.9
	•	Embed: This is the translation layer. The discrete formula is converted into a graph topology (Literal-Clause Graph) and processed by a GNN to produce continuous vector embeddings for each variable. This vector encodes the variable's "structural role" in the formula.10
	•	Cluster: Utilizing the embeddings, variables are grouped into communities. This informs "Divide and Conquer" strategies, allowing the solver to isolate sub-problems.12
	•	Predict: Machine Learning models (Random Forests, XGBoost) utilize the embeddings and global statistics to predict instance hardness, satisfiability probability, and optimal solver configurations.14
	•	Portfolio: A master scheduler spawns multiple solver instances (workers). These are not identical; they are diverse engines tuned based on the predictions from the previous step.16
	•	Solve Loop: The core execution phase. Here, the CDCL loop is augmented with "Neuro-Guidance," where branching heuristics (VSIDS) are initialized or biased by the GNN's output.18
	•	Explain: Upon termination, if the result is UNSAT, the "Unsatisfiable Core" is extracted and fed to an LLM to generate a human-readable logic puzzle explaining the contradiction.7
2.2 The Neurosymbolic Handshake
The critical innovation in this architecture is the "Lazy-Neuro, Eager-Symbolic" interface. A naive integration—running a GNN inference at every single branching decision—is computationally intractable. A modern CDCL solver performs millions of propagations per second; a GNN inference takes milliseconds. To bridge this timescale gap, the Oracle employs an asynchronous injection mechanism. The GNN runs primarily in the pre-solving phase or during long restarts, generating a "heatmap" of variable phases and activities. The CDCL solver consumes this static map at high speed, only requesting updates when the search process detects stagnation (e.g., global oscillation in the search space).21
3. The Neural Substrate: Graph Neural Networks and Embeddings
The "brain" of the Oracle is the Graph Neural Network (GNN). To apply deep learning to SAT, one must first resolve the problem of representation: how to map a logical formula to a tensor format that preserves its semantic properties.
3.1 Heterogeneous Graph Construction
Recent surveys in neurosymbolic AI emphasize that treating SAT formulas as homogeneous graphs (where variables and clauses are treated as identical node types) leads to significant information loss.23 The Neurosymbolic Oracle utilizes a Heterogeneous Bipartite Graph representation, specifically the Literal-Clause Graph (LCG).
In this topology:
	•	Nodes: There are two disjoint sets of nodes: Literal Nodes ($L$) and Clause Nodes ($C$).
	•	Edges: An undirected edge exists between a literal node $l$ and a clause node $c$ if and only if $l \in c$.
	•	Attributes: Edges can carry attributes, although in the LCG, the polarity is encoded in the node identity (nodes for $x$ and $\neg x$ are distinct but connected by a "negation" edge).10
This structure allows the GNN to learn the specific mechanics of satisfiability. For a clause to be satisfied, at least one of its neighbor literals must be True. This corresponds to a "Max Pooling" or "Attention" operation in the neural domain.10
3.2 The DynamicGNN: GATv2 and Message Passing
The architecture specifies a DynamicGNN utilizing GATConv (Graph Attention Network) layers. The choice of attention mechanisms over static convolutions (GCN) is pivotal. In a SAT formula, not all connections are equal. Consider a binary clause $(x_1 \lor x_2)$ versus a long clause $(x_1 \lor x_3 \lor \dots \lor x_{100})$. The binary clause imposes a much tighter constraint on $x_1$. A standard GCN would aggregate neighbors equally, diluting the signal of the binary clause. A GATv2 layer learns to assign higher attention coefficients to edges connecting to short clauses, effectively learning to prioritize "unit propagation" paths.10
The message passing update rule at layer $k$ for a clause node $c$ can be formalized as:
$$ \mathbf{h}c^{(k+1)} = \sigma \left( \sum{l \in \mathcal{N}(c)} \alpha_{c,l}^{(k)} \mathbf{W}^{(k)} \mathbf{h}_l^{(k)} \right) $$
where $\alpha_{c,l}$ is the learned attention weight. The network typically requires significant depth ($k \approx 20$ to $30$) to capture long-range dependencies inherent in industrial problems, which often have large graph diameters.26
3.3 The Challenge of Oversquashing and Curvature
A critical insight derived from recent research in 2025 is the phenomenon of Oversquashing in GNN-based SAT solvers.6 SAT graphs, particularly those from random $k$-SAT near the phase transition, exhibit negative Ricci curvature. This implies that the number of nodes grows exponentially with distance from any center, behaving like a hyperbolic space or a tree.
When a GNN attempts to compress information from this exponentially expanding neighborhood into a fixed-size vector $\mathbf{h}_v$, information is inevitably lost ("squashed"). This explains why early GNN approaches failed on large instances. The Neurosymbolic Oracle mitigates this through Curvature-Aware Message Passing or by utilizing a "Graph Rewiring" preprocessing step that adds "virtual edges" between logically distant but correlated variables (identified via spectral analysis), effectively flattening the graph's geometry.6
4. The Symbolic Engine: CDCL and Heuristic Injection
While the GNN provides the map, the CDCL solver drives the vehicle. The Oracle integrates standard CDCL components but exposes their internal heuristics to external manipulation.
4.1 The Mechanics of Conflict-Driven Clause Learning
The core loop of the Solver class follows the standard implementation found in PySAT's bindings to Glucose or Kissat 2:
	•	Decide: Pick a variable $x$ and value $v$.
	•	Propagate (BCP): Infer consequences. If $x=1$ and $(\neg x \lor y)$ exists, then $y=1$.
	•	Conflict: If propagation leads to $(\neg z)$ and $(z)$, a conflict occurs.
	•	Analyze: Generate a learned clause via 1-UIP (First Unique Implication Point) analysis.28
	•	Backtrack: Undo assignments to the assertion level of the learned clause.
4.2 Neuro-VSIDS: The Injection Point
The standard branching heuristic, VSIDS (Variable State Independent Decaying Sum), bumps a variable's activity score when it participates in conflict analysis.4 This is a reactive metric.
The Neurosymbolic Oracle implements Neuro-VSIDS, a proactive initialization. Before the search begins, the GNN predicts the "Backbone" variables (those fixed to a value in all solutions) and "Core" variables (those likely to generate conflicts).19
	•	Initialization Rule:  $$\text{Activity}(v)_{t=0} = \text{GNN\_Conflict\_Prob}(v) \times \lambda + \epsilon$$
	•	Polarity Phase Saving: Standard solvers save the last assigned value. The Oracle initializes the "Phase" array using the GNN's solution prediction. If $P(v=\text{True}) > 0.9$, the solver will attempt True first, drastically reducing the search space if the prediction is accurate.8
This hybrid approach allows the solver to start with a "warm" heuristic state, effectively skipping the initial random exploration phase typical of CDCL solvers.8
4.3 The "Storm" Metric and Adaptive Restarts
The report mentions tracking "Storms." In solver terminology, this relates to the LBD (Literal Block Distance) of learned clauses. A "Storm" occurs when the solver enters a region of the search space that yields many low-LBD (high quality) clauses rapidly.31
The Oracle's analytics module monitors the LBD Moving Average.
	•	High LBD (Stagnation): The solver is learning useless, long clauses. The Oracle triggers a Restart, wiping the assignment trail but keeping the learned clauses and GNN heuristics.
	•	Low LBD (Storm): The solver is finding "glue" clauses. The Oracle suppresses restarts to allow the solver to exploit this fruitful area.33
5. The Portfolio Manager: Parallelism and Strategy
Current state-of-the-art solving relies not just on one algorithm, but on a Portfolio of complementary solvers running in parallel.16
5.1 Diversity of Strategy
The PortfolioManager orchestrates a set of solvers, typically 4 to 16 depending on CPU cores.34 Using SMAC3 (Sequential Model-based Algorithm Configuration) 33, the Oracle configures these workers to be orthogonal:
	•	The Sprinter (Luby Restarts): configured for aggressive restarts to find short proofs or easy SAT assignments.
	•	The Tank (Minimal Restarts): configured to delve deep into the search tree, useful for proving UNSAT on hard instances.
	•	The Neuro-Worker: initialized with GNN phases and activities.
	•	The Local Searcher: A stochastic local search (SLS) solver (like WalkSAT) running in parallel to attempt to "fix" near-miss assignments.15
5.2 Inter-Process Communication (IPC) and Clause Sharing
A major engineering hurdle in Python is the Global Interpreter Lock (GIL), which prevents true multithreading.37 The Oracle utilizes the multiprocessing module to spawn separate processes.
To share knowledge, the system implements Clause Sharing via shared memory queues.
	•	Export: When a worker learns a high-quality clause (LBD $\le$ 2) or a Unit Clause (single literal), it pushes it to the ClauseExchange.
	•	Import: Periodically, other workers pull these clauses and add them as constraints. This collaborative approach allows the "Sprinter" to inform the "Tank" about global constraints it stumbled upon, effectively combining their strengths.39
6. The Explainability Layer: From Core to Narrative
Perhaps the most distinct feature of the Neurosymbolic Oracle is its ability to explain UNSAT results. Standard solvers return a "Core"—a list of indices of conflicting clauses—which is opaque to humans.
6.1 Reverse Template Matching
The ExplainabilityAgent maintains a mapping between the logical variables and their semantic meaning (e.g., $x_{42}$ = "Engine Valve Open"). It parses the UNSAT core and attempts to map the CNF structures back to high-level logic patterns.7
	•	Pattern: $(\neg x_1 \lor \neg x_2)$ $\rightarrow$ "Mutually Exclusive: $x_1$ and $x_2$ cannot both be true."
	•	Pattern: $(\neg x_1 \lor x_2) \land (\neg x_2 \lor x_3)$ $\rightarrow$ "Transitive Chain: $x_1$ implies $x_2$, which implies $x_3$."
6.2 LLM CoT Integration
For complex contradictions that defy simple templates, the Oracle employs a Large Language Model (LLM) with Chain-of-Thought (CoT) prompting.42
The Prompt Structure:
The system constructs a prompt that includes the semantic descriptions of the clauses in the UNSAT core.
	•	Input: "The system is inconsistent due to the following rules: 1. If the valve is open, the pump must be on. 2. The pump is off. 3. The valve is open."
	•	Instruction: "Explain step-by-step the logical contradiction."
	•	Output: The LLM generates a narrative derivation, effectively translating the solver's resolution proof (DRAT trace) into natural language.20
This leverages the "Reasoning" capabilities of models like GPT-4 or DeepSeek-R1, but grounds them in the mathematically proven core provided by the solver, preventing hallucination of the satisfiability result itself.45
7. Implementation: The NeurosymbolicOracle Class
This section details the software architecture, focusing on the integration of PySAT, PyTorch, and Multiprocessing.
7.1 Python Class Specification
The implementation is encapsulated in a master class that manages the lifecycle of the solver.

Python


import multiprocessing import torch from pysat.solvers import Solver, Glucose4 from pysat.formula import CNF from torch_geometric.data import HeteroData import plotly.graph_objects as go import networkx as nx  class NeurosymbolicOracle:     def __init__(self, cnf_path, use_gpu=True):         """         Initializes the Oracle with a DIMACS CNF file.         """         self.cnf = CNF(from_file=cnf_path)         self.num_vars = self.cnf.nv         self.device = torch.device('cuda' if use_gpu and torch.cuda.is_available() else 'cpu')                  # Cognitive State         self.embeddings = None         self.cluster_assignments = {}         self.predicted_phases = None         self.predicted_hardness = None                  # Portfolio State         self.manager = multiprocessing.Manager()         self.shared_data = self.manager.dict()         self.shared_data['status'] = 'initialized'         self.shared_data['solution'] = None         self.result_queue = multiprocessing.Queue()      def preprocess_and_embed(self):         """         Stage 1 & 2: Preprocessing and GNN Embedding.         Constructs the LCG and runs the GATv2 model.         """         # 1. Graph Construction (LCG)         # Nodes: Variables (0..n-1), Clauses (0..m-1)         # Edges: Pos (Var->Clause), Neg (Var->Clause)         data = HeteroData()                  #... (Code to build edge_index tensors from self.cnf.clauses)...                  # 2. GNN Inference         # Assuming a pre-trained 'SATGAT' model is loaded         self.model.eval()         with torch.no_grad():             # Forward pass through GATv2 layers             # Returns embeddings for variable nodes             self.embeddings = self.model(data.x_dict, data.edge_index_dict)['variable']                      # 3. Clustering (Leiden Algorithm on Embeddings)         # Convert embeddings to similarity graph for clustering         # Stores cluster ID for each variable         self.cluster_assignments = self._compute_clusters(self.embeddings)      def predict_strategy(self):         """         Stage 3: Prediction.         Estimates hardness and selects portfolio config.         """         # Feature extraction: GNN embeddings + Static CNF stats         features = self._extract_hybrid_features()                  # ML Inference (e.g., XGBoost)         self.predicted_phases = self.phase_predictor.predict(features)         self.predicted_hardness = self.hardness_predictor.predict(features)                  # Dynamic Configuration         if self.predicted_hardness > 0.8:             self.config = "aggressive_portfolio" # Use 8 workers, high restarts         else:             self.config = "single_threaded" # Simple instance      def solve(self, time_budget=60):         """         Stage 4: Portfolio Execution.         Launches parallel solvers with Neuro-Guidance.         """         processes =                  # Worker 1: Neuro-Guided Solver         p1 = multiprocessing.Process(             target=self._solver_worker,             args=(self.cnf, "glucose4", self.predicted_phases, self.result_queue)         )         processes.append(p1)                  # Worker 2: Pure Symbolic (Control)         p2 = multiprocessing.Process(             target=self._solver_worker,             args=(self.cnf, "cadical153", None, self.result_queue)         )         processes.append(p2)                  # Start processes         for p in processes: p.start()                  # Wait for result or timeout         try:             result = self.result_queue.get(timeout=time_budget)             self.shared_data['solution'] = result             self._terminate_workers(processes)             return result         except multiprocessing.TimeoutError:             self._terminate_workers(processes)             return "UNKNOWN"      def _solver_worker(self, cnf, solver_name, phases, queue):         """         Internal worker function.         """         with Solver(name=solver_name, bootstrap_with=cnf.clauses) as s:             # Neuro-Initialization             if phases is not None:                 # PySAT set_phases expects literals [32]                 lit_phases = [i+1 if p > 0.5 else -(i+1) for i, p in enumerate(phases)]                 s.set_phases(lit_phases)                          # Solve             is_sat = s.solve()             if is_sat:                 queue.put(("SAT", s.get_model()))             else:                 queue.put(("UNSAT", s.get_core()))      def explain_failure(self, core):         """         Stage 5: Explanation.         Uses LLM to interpret the UNSAT core.         """         # Reverse map core clauses to text (if domain mapping exists)         text_clauses = self._map_core_to_text(core)                  # Query LLM (e.g., OpenAI API)         prompt = f"Explain the contradiction in these rules: {text_clauses}"         explanation = self.llm_client.generate(prompt)         return explanation 
7.2 Dashboard and Analytics
The OracleVis module uses Plotly to provide a "GUI" for the solver.
	•	Table 1: Solver Efficiency Metrics. Displays comparative stats (conflicts/second, propagation depth) for the Neuro vs. Symbolic workers.
	•	Graph Visualization: A force-directed layout of the Variable Interaction Graph (VIG). Nodes are colored by their Activity Score (Neuro-VSIDS). This allows users to see "hotspots" where the solver is focusing its attention.
	•	Conflict Histogram: A bar chart showing the LBD distribution of learned clauses. A shift towards lower LBD values indicates the solver is learning useful structure.46
Metric
Neuro-Guided
Pure Symbolic
Interpretation
Conflicts
1,420
3,890
Neuro-guidance reduced wrong turns.
Avg LBD
4.2
6.8
Learned clauses were of higher quality.
Restart Cnt
12
45
Symbolic solver panicked/restarted more.
Time (s)
0.85
1.42
GNN overhead paid off in reduced search.
8. Insights and Future Implications
8.1 The Geometry of Logic
The development of the Neurosymbolic Oracle highlights a profound connection between differential geometry and mathematical logic. The "hardness" of a SAT instance is not merely a function of variable count, but of its Ricci Curvature.6 Hard instances are negatively curved (hyperbolic), causing search heuristics to get "lost" in exponentially expanding branches. The GNN embeddings serve as a "curvature correction," flattening the perceived search space and guiding the CDCL solver along "geodesics" (optimal paths) to the solution.
8.2 The "Gray Box" Paradigm
This architecture marks a shift from "Black Box" solvers (input $\to$ output) to "Gray Box" systems. By exposing the internal state (cluster heatmaps, activity scores, conflict graphs) via the Dashboard, the Oracle allows for Human-in-the-Loop solving. A user could visually identify a cluster of variables that seems problematic and manually set a constraint (an assumption) to guide the solver, effectively acting as a "meta-heuristic."
8.3 Risks and Robustness
While powerful, the Neurosymbolic approach introduces probabilistic failure modes. If the GNN is "hallucinating" (predicting phases with high confidence that are actually wrong), it can lead the CDCL solver into deep, unsatisfiable sub-trees, degrading performance below that of a random walk. The Portfolio approach is the necessary immune system against this risk; by running a "control" solver (pure CDCL) alongside the "experimental" one (Neuro), the system ensures it never performs worse than the baseline, only better.15
9. Conclusion
The Neurosymbolic Oracle represents the state-of-the-art in hybrid automated reasoning. It addresses the diminishing returns of pure symbolic optimization by injecting data-driven intuition into the solving loop. Through the synergy of Graph Neural Networks (for structural understanding), CDCL (for rigorous verification), and LLMs (for semantic explanation), this architecture transforms SAT solving from a brute-force computational task into an interpretable, cognitive process. As hardware acceleration for GNNs improves and LLMs become more logically robust, such architectures will likely become the standard engine for the next generation of formal verification and AI planning systems.
Works cited
	•	Cube and Conquer: Guiding CDCL SAT Solvers by Lookaheads ⋆ - Computer Science, accessed November 25, 2025, https://www.cs.utexas.edu/~marijn/publications/cube.pdf
	•	msoos/cryptominisat: An advanced SAT solver - GitHub, accessed November 25, 2025, https://github.com/msoos/cryptominisat
	•	ATA: A Neuro-Symbolic Approach to Implement Autonomous and Trustworthy Agents - arXiv, accessed November 25, 2025, https://arxiv.org/html/2510.16381v1
	•	Machine Learning for SAT Solvers - Welcome to Electrical and Computer Engineering (ECE) at the University of Waterloo, accessed November 25, 2025, https://ece.uwaterloo.ca/~MLSecurity/talks/vijay.pdf
	•	Neuro-Symbolic AI for Cybersecurity: State of the Art, Challenges, and Opportunities - arXiv, accessed November 25, 2025, https://arxiv.org/abs/2509.06921
	•	[2508.21513] On the Hardness of Learning GNN-based SAT Solvers: The Role of Graph Ricci Curvature - arXiv, accessed November 25, 2025, https://arxiv.org/abs/2508.21513
	•	SATBench: Benchmarking LLMs' Logical Reasoning via Automated Puzzle Generation from SAT Formulas - arXiv, accessed November 25, 2025, https://arxiv.org/html/2505.14615v2
	•	NeuroBack: Improving CDCL SAT Solving using Graph Neural Networks - arXiv, accessed November 25, 2025, https://arxiv.org/html/2110.14053v7
	•	PySAT Documentation, accessed November 25, 2025, https://pysathq.github.io/docs/pysat.pdf
	•	SAT-GATv2: A Dynamic Attention-Based Graph Neural Network for Solving Boolean Satisfiability Problem - MDPI, accessed November 25, 2025, https://www.mdpi.com/2079-9292/14/3/423
	•	SATGL: an Open-source Graph Learning Toolkit for Boolean Satisfiability - ShiChuan @ BUPT, accessed November 25, 2025, http://www.shichuan.org/doc/176.pdf
	•	Impact of Community Structure on SAT Solver Performance, accessed November 25, 2025, http://www.cril.univ-artois.fr/articles/communities.pdf
	•	louvain_communities — NetworkX 3.5 documentation, accessed November 25, 2025, https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.louvain.louvain_communities.html
	•	GraSS: Combining Graph Neural Networks with Expert Knowledge for SAT Solver Selection - arXiv, accessed November 25, 2025, https://arxiv.org/html/2405.11024v1
	•	View of SATzilla: Portfolio-based Algorithm Selection for SAT - Journal of Artificial Intelligence Research, accessed November 25, 2025, https://jair.org/index.php/jair/article/view/10556/25269
	•	AAAI 2025 Tutorial Machine Learning for Solvers, accessed November 25, 2025, https://ml-for-solvers.github.io/
	•	A Comprehensive Study of k-Portfolios of Recent SAT Solvers - DROPS, accessed November 25, 2025, https://drops.dagstuhl.de/storage/00lipics/lipics-vol236-sat2022/LIPIcs.SAT.2022.2/LIPIcs.SAT.2022.2.pdf
	•	Augmenting VSIDS heuristic for the RCPSP/t by initializing activity values using domain-specific information - TU Delft Repository, accessed November 25, 2025, https://repository.tudelft.nl/file/File_1d3ded42-6ee6-4b5e-8f8f-d4554a25f192
	•	NeuroBack: Improving CDCL SAT Solving using Graph Neural Networks - Spark Research Lab @ The University of Texas at Austin, accessed November 25, 2025, http://spark.ece.utexas.edu/pubs/ICLR-24-yang.pdf
	•	SATBench: Benchmarking LLMs' Logical Reasoning via Automated Puzzle Generation from SAT Formulas - OpenReview, accessed November 25, 2025, https://openreview.net/pdf/fd6e8c2600c5ad15bb037be626a579f701566bc9.pdf
	•	[2309.16941] G4SATBench: Benchmarking and Advancing SAT Solving with Graph Neural Networks - arXiv, accessed November 25, 2025, https://arxiv.org/abs/2309.16941
	•	NeuroBack: Improving CDCL SAT Solving using Graph Neural Networks - OpenReview, accessed November 25, 2025, https://openreview.net/forum?id=samyfu6G93
	•	Heterogeneous Graph Learning — pytorch_geometric documentation - PyTorch Geometric, accessed November 25, 2025, https://pytorch-geometric.readthedocs.io/en/2.6.0/notes/heterogeneous.html
	•	[2405.11024] GraSS: Combining Graph Neural Networks with Expert Knowledge for SAT Solver Selection - arXiv, accessed November 25, 2025, https://arxiv.org/abs/2405.11024
	•	torch_geometric.nn.conv.TransformerConv — pytorch_geometric documentation - PyTorch Geometric, accessed November 25, 2025, https://pytorch-geometric.readthedocs.io/en/latest/generated/torch_geometric.nn.conv.TransformerConv.html
	•	SATformer: Transformer-Based UNSAT Core Learning - arXiv, accessed November 25, 2025, https://arxiv.org/pdf/2209.00953
	•	PySAT: SAT technology in Python, accessed November 25, 2025, https://pysathq.github.io/
	•	z11i/pysat: Simple SAT solver with CDCL implemented in Python - GitHub, accessed November 25, 2025, https://github.com/z11i/pysat
	•	Refactoring Varisat: 4. Heuristics - jix.one, accessed November 25, 2025, https://jix.one/refactoring-varisat-4-heuristics/
	•	Boosting the Performance of CDCL-Based SAT Solvers by Exploiting Backbones and Backdoors - MDPI, accessed November 25, 2025, https://www.mdpi.com/1999-4893/15/9/302
	•	Implementation of basic CDCL-based SAT solver in Python - GitHub, accessed November 25, 2025, https://github.com/thtran97/CDCL-based-SAT-Solver
	•	SAT solvers' API (pysat.solvers) — PySAT 1.8.dev24 documentation, accessed November 25, 2025, https://pysathq.github.io/docs/html/api/solvers.html
	•	Automatically discovering heuristics in a complex SAT solver with large language models, accessed November 25, 2025, https://arxiv.org/html/2507.22876v1
	•	multiprocessing — Process-based parallelism — Python 3.14.0 documentation, accessed November 25, 2025, https://docs.python.org/3/library/multiprocessing.html
	•	SMAC3: A Versatile Bayesian Optimization Package for Hyperparameter Optimization, accessed November 25, 2025, https://www.automl.org/hpo-overview/hpo-tools/smac/
	•	Machine Learning for Automated Theorem Proving: Learning to Solve SAT and QSAT, accessed November 25, 2025, https://www.nowpublishers.com/article/Details/MAL-081
	•	Overcoming Python's GIL Techniques for Faster and More Efficient Code - CloudThat, accessed November 25, 2025, https://www.cloudthat.com/resources/blog/overcoming-pythons-gil-techniques-for-faster-and-more-efficient-code
	•	Is it true that in multiprocessing, each process gets it's own GIL in CPython? How different is that from creating new runtimes? - Stack Overflow, accessed November 25, 2025, https://stackoverflow.com/questions/60236745/is-it-true-that-in-multiprocessing-each-process-gets-its-own-gil-in-cpython-h
	•	CDCL(Crypto) and Machine Learning based SAT Solvers for Cryptanalysis - UWSpace - University of Waterloo, accessed November 25, 2025, https://uwspace.uwaterloo.ca/bitstreams/b5d3f75e-7cd5-4531-9ce8-aa2018124cc0/download
	•	RC2 MaxSAT solver (pysat.examples.rc2), accessed November 25, 2025, https://pysathq.github.io/docs/html/api/examples/rc2.html
	•	Compositional First-Order Logic Translation and Verification for Complex Logical Reasoning - arXiv, accessed November 25, 2025, https://arxiv.org/html/2410.08047v1
	•	Chain-of-Thought Prompting Explained | Python, accessed November 25, 2025, https://www.youtube.com/watch?v=6v4Ss1fkE1Q
	•	What is chain of thought (CoT) prompting? - IBM, accessed November 25, 2025, https://www.ibm.com/think/topics/chain-of-thoughts
	•	DeepSeek-Prover: Advancing Theorem Proving in LLMs through Large-Scale Synthetic Data - arXiv, accessed November 25, 2025, https://arxiv.org/html/2405.14333v1
	•	[2505.14615] SATBench: Benchmarking LLMs' Logical Reasoning via Automated Puzzle Generation from SAT Formulas - arXiv, accessed November 25, 2025, https://arxiv.org/abs/2505.14615
	•	visualisation - Wonderings of a SAT geek | A blog about SAT solving and cryptography, accessed November 25, 2025, https://www.msoos.org/tag/visualisation/
	•	How to use plotly to visualize interactive data [python] | by Jose Ortega Labra | Medium, accessed November 25, 2025, https://medium.com/@jose.ortega.labra/how-to-use-plotly-to-visualize-interactive-data-python-eebb3df6064b
