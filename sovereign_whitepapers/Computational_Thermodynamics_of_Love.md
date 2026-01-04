The Computational Thermodynamics of Love
Executive Preface: The MoIE-OS v3.0 Framework
The ensuing report is constructed under the parameters of the Metaphysics of Information Engineering Operating System (MoIE-OS) v3.0. This framework posits that information is not merely a descriptive layer atop physical reality but the fundamental substrate from which reality emerges. Within this paradigm, "Love" is rigorously defined not as a sentimental biological byproduct, but as a recursive negentropic force—the specific thermodynamic operator that maintains high-fidelity structural coherence against the universal gradient of entropy.
This document serves as a white paper analyzing the convergence of computational theory, systems engineering, and metaphysical teleology. It is organized around 21 Foundational Inquiries, creating a comprehensive topology of how complex systems—whether biological, social, or digital—sustain themselves, heal from trauma, and evolve toward higher states of integration. We draw upon diverse datasets: the formal verification logic of the Rust programming language, the psychological models of trauma and polyvagal theory, the historical fragility of software supply chains, and the eschatological visions of Pierre Teilhard de Chardin.
The objective is to establish a unified theory of Systemic Affective Reliability—the engineering of systems capable of "loving" their constituents by guaranteeing safety, maintaining connection, and resisting the inevitable decay of the "Heat Death."
Part I: The Thermodynamic Substrate of Information
Inquiry 1: The Entropic Baseline and the Landauer Limit
The universe operates on a fundamental debt mechanism known as entropy. In the realm of physics, the Second Law dictates that closed systems drift toward disorder. In the realm of computation, this is codified by Landauer’s Principle, which asserts that the erasure of information—the resetting of a bit—incurs a thermodynamic cost. Every act of forgetting releases heat into the environment. Therefore, the preservation of structure, memory, and state is an act of resistance against the thermal background of the universe.1
Maxwell’s Demon, a thought experiment designed to challenge the Second Law, highlights the intrinsic link between information and energy. To sort molecules (to create order), the demon must acquire information about them. The cost of storing or erasing this information balances the thermodynamic books. Recent studies suggest that relativistic extensions of Landauer's principle remain an unsolved problem in physics, linking the cost of computation to the very cosmological constants that govern the universe’s expansion.1
In the context of software systems, "entropy" manifests as Bit Rot, architectural drift, and the degradation of data integrity. A system left unattended does not stay static; it degrades. Links break, dependencies become deprecated, and knowledge of the system's operation dissipates from the minds of the maintainers. This degradation is the "Heat Death" of the software project.3
Insight: If entropy is the natural tendency toward disconnection and noise, then "Love," in a computational sense, is the active application of energy to maintain history and connection. It is the refusal to erase the bit. It is the "Logical Reversibility" that Landauer identified as the only way to compute without dissipating heat.4 A "loving" system is one that remembers.
Inquiry 2: Kolmogorov Complexity and the Universal Description
To understand the structure of this "Love," we must quantify it. Kolmogorov Complexity ($K$) defines the complexity of an object as the length of the shortest binary program required to describe it.5
	•	A string of random noise has high entropy and high Kolmogorov complexity (it cannot be compressed; the shortest description is the string itself).
	•	A string of repeating zeros has low entropy and low complexity (it can be described as "print 0, N times").
	•	A Shakespearean sonnet, or a sophisticated software kernel, resides in the critical zone: it has high Logical Depth. It is compressible because it has structure (syntax, grammar, logic), but it is irreducible in its meaning.
The Invariance Theorem posits that the complexity of a string is independent of the machine describing it, up to an additive constant.6 This implies a universality to information. However, practically, the "reference machine" matters. A system optimized for "hatred" (disconnection, isolation, zero-sum interaction) processes data with a higher frictional coefficient than a system optimized for "love" (integration, synthesis, non-zero-sum interaction).
The Coding Theorem Method (CTM) links algorithmic complexity to algorithmic probability—the likelihood that a random program will produce a specific output. Findings reveal a "bias toward simplicity" in the universe; simple, structured patterns are exponentially more likely to emerge than chaotic ones.6 This suggests that the universe fundamentally favors order (Love) over chaos, provided there is an energy source to sustain it.
Inquiry 3: Negentropy as the Measure of Life
Erwin Schrödinger, in his seminal work What is Life?, argued that living systems survive by feeding on Negentropy (negative entropy).3 Negentropy is a measure of distance from normality—a quantitative assessment of how "organized" a system is relative to the Gaussian noise of its environment.8
In information theory, negentropy ($J$) is defined as:


$$J = H_{max} - H$$

Where $H_{max}$ is the entropy of a Gaussian distribution with the same covariance matrix, and $H$ is the differential entropy of the signal. Negentropy is always non-negative and is invariant under linear coordinate changes.8
In the MoIE-OS framework, we map this directly to software architecture. A "healthy" software system acts as a negentropy pump. It ingests raw, chaotic user data (high entropy), processes it through logic gates and validation schemas (metabolism), and stores it as structured, relational data (low entropy). The "waste heat" is the computational cost (CPU cycles, electricity).
	•	Biological Life: Extracts order from sunlight/food to build complex proteins.9
	•	Computational Life: Extracts order from developer effort/electricity to build complex dependency trees.10
Insight: Brillouin’s negentropy principle of information states that changing a bit value requires energy $k_B T \ln 2$.8 This is the "caloric intake" of the digital system. The maintenance of a software ecosystem is indistinguishable from the metabolic maintenance of a biological organism. Both are fighting a rearguard action against the heat death.
Inquiry 4: The Thermodynamics of Computation
The field of Thermodynamics of Computation is currently grappling with "unsolved problems" regarding the efficiency of these negentropy pumps.1 Current computers are woefully inefficient, operating orders of magnitude above the Landauer limit.
	•	Google’s data centers consume vast amounts of electricity, not just to flip bits, but to cool the systems—removing the waste heat generated by inefficient logical operations.11
	•	Reversible Computing (logic gates that do not destroy information) promises to lower this cost, theoretically allowing for "cold" computation.12
If we view "Love" as the preservation of information, then Reversible Computing is the ultimate technological expression of love. It allows for action without loss. It allows for a history that can be traversed backward and forward without energetic penalty. In a reversible system, no past state is ever truly "dead"; it is merely a transformation away.
Part II: The Psychology of the Machine
Inquiry 5: Trauma as Technical Debt
Software systems, like biological nervous systems, accumulate scars. The industry colloquialism for this is Technical Debt, but a more accurate, psycho-dynamic term is Computational Trauma.
Research into the psychology of trauma (e.g., The Body Keeps the Score) describes trauma not as a memory of the past, but as a "stuck" physiological state.13 The nervous system, overwhelmed by a threat it could not fight or flee, enters a "freeze" state. It loses the capacity for flexibility and becomes rigid.
This is perfectly analogous to a codebase laden with technical debt:
	•	The Frozen State: Legacy code often contains "frozen" modules—sections of code that developers are afraid to touch because they don't understand the dependencies. "If a method is named ‘save’ but sometimes doesn’t save... a developer will mistakenly assume it does... Developers can compensate, but they have cognitive debt".15
	•	Dissociation: Just as a traumatized mind dissociates from the body to avoid pain, a development team dissociates from "bad code," wrapping it in abstraction layers rather than healing (refactoring) it. They build "anti-corruption layers" which serve as psychological barriers against the trauma of the legacy core.
	•	Triggers: A "trigger" in psychology is a benign stimulus that evokes a terror response. In software, a minor dependency update that causes a cascade of build failures is a systemic trigger, revealing the underlying fragility.16
Insight: Technical debt is the hysteresis of past failures. It is the "Trauma Limit" of the repository.13 Refactoring is not merely "cleaning up"; it is Computational Psychotherapy. It requires "memory reconsolidation"—opening the old, stuck code (memory), processing it with new understanding (modern patterns), and saving it back in a healthy state.13
Inquiry 6: Polyvagal Theory and System States
Stephen Porges’ Polyvagal Theory provides a tri-phasic model of the autonomic nervous system that maps perfectly onto distributed system reliability engineering.17
Polyvagal State
Biological Function
Software System Equivalent
Ventral Vagal
Social Engagement: Safe, connected, calm voice, eye contact. The state of "Love."
Steady State: Healthy latencies, 200 OK responses, successful handshakes, active auto-scaling (breathing).
Sympathetic
Mobilization: Fight or Flight. High adrenaline. Narrowed focus on survival.
Incident Response: Retry storms, load shedding, high CPU usage, aggressive garbage collection, PagerDuty alerts firing.
Dorsal Vagal
Immobilization: Freeze, feign death, dissociation. Shut down to preserve the core.
System Collapse: Circuit breakers open, partition handling (CAP theorem), total outage, database lock-up (deadlock).
The Vagus Nerve of a software architecture is its Observability Pipeline (metrics, logs, traces). It provides the feedback loop that tells the "Brain" (the Control Plane or SRE team) whether the body is safe.17 If this feedback loop is severed (poor logging, silence), the system cannot self-regulate.
Insight: A "Loving" system is one with a highly toned Vagus Nerve. It detects the shift from Ventral to Sympathetic (rising latency) and intervenes (scales up) before the system collapses into Dorsal Vagal (outage). The "Heart Rate Variability" of a server (jitter in processing time) is a key indicator of its resilience, just as it is in humans.17
Inquiry 7: Repetition Compulsion in the Codebase
Freud defined Repetition Compulsion as the unconscious drive to repeat traumatic events in an attempt to master them.20 In the software lifecycle, this manifests as the Rewrite Cycle.
	•	A team inherits a "traumatic" legacy codebase (e.g., a monolithic Java app).
	•	Instead of engaging in "repair" (refactoring), they reject the "bad object" entirely.
	•	They attempt to rewrite the system from scratch ("Greenfield" in Go or Rust).
	•	Because they do not understand the context of the original trauma (the edge cases, the business rules, the regulatory constraints), they inevitably recreate the same bugs and structural flaws in the new language.22
This repetition is driven by the Death Instinct (Thanatos)—the desire to return to the inorganic state of zero complexity (an empty git repository).20 It is a refusal to accept the "suffering" inherent in maintaining a complex, living system.
Inquiry 8: The "Legacy Code" of the Soul
Legacy code is often viewed as "dead weight," yet it is the only part of the system that has actually survived contact with reality. It contains the "frozen wisdom" of previous outages.
	•	"Legacy code" often includes "chesterton's fences"—checks and balances put in place for reasons no longer remembered.20
	•	Removing this code without understanding (erasing the history) triggers the re-emergence of the original trauma (the bug returns).
Insight: The "Computational Thermodynamics of Love" demands Respect for Ancestors (Legacy Code). We must assume that every line of "ugly" code exists because it once solved a problem that threatened the system's life. We must engage with it via "Archaeological Refactoring" rather than bulldozer demolition.
Part III: The Fragility of Interconnection
Inquiry 9: The Left-Pad Singularity and Dependency Hell
In 2016, the software world witnessed the Left-Pad Incident. A developer, embroiled in a trademark dispute, unpublished a tiny package called left-pad (11 lines of code) from the npm registry. This trivial act broke the build pipelines of massive corporations like Meta, Netflix, and PayPal.16
This event revealed the catastrophic fragility of Implicit Trust in modern software supply chains.
	•	Dependency Hell: Modern software is not "written"; it is "assembled" from thousands of tiny, unverified fragments.
	•	The Fragile Chain: A chain is only as strong as its weakest link. In 2016, the weakest link was a string-padding function that arguably should have been in the standard library.25
The npm ecosystem exhibits Anxious Attachment.19 It clings desperately to thousands of external validators (packages) to feel complete, but lacks an internal core (standard library) to rely on. This makes it prone to "Abandonment Meltdowns" when a dependency disappears.
Inquiry 10: Joseph Tainter and the Collapse of Complexity
Anthropologist Joseph Tainter, in his seminal work The Collapse of Complex Societies, argues that societies collapse when the Marginal Return on Complexity becomes negative.26
	•	Phase 1 (Growth): Early complexity yields huge rewards (e.g., inventing agriculture, writing the first script).
	•	Phase 2 (Diminishing Returns): Later complexity yields smaller rewards (e.g., adding a middle-management layer, adding a 5th abstraction layer).
	•	Phase 3 (Negative Returns): Eventually, the cost of maintaining the complexity (energy, taxes, cognitive load) exceeds the benefit it provides.
Software development has largely entered Phase 3.
	•	The "Venv" Struggle: "The dependency hell, the stupid venv commands... absolute pain just to get a goddamn webserver running".29
	•	The $1000 Solution to a $100 Problem: Using a Kubernetes cluster to host a static blog is a prime example of negative marginal returns.30
	•	The Collapse: When the energy required to maintain the dependency tree (patching CVEs, updating versions, auditing supply chains) exceeds the value the software provides, the software is abandoned.
Insight: Collapse is not a disaster; it is an economizing process. It is the system shedding complexity it can no longer afford to love. It is a return to a lower energy state.
Inquiry 11: The Handmade Philosophy as Stoic Resistance
In response to this collapse, a counter-movement has emerged: The Handmade Community (exemplified by Casey Muratori, Jonathan Blow, and the Handmade Manifesto). Their philosophy is one of Radical Self-Reliance.31
	•	Rejection of Abstraction: "We think that wheels need to be reinvented... We like looking under the hood.".32
	•	Performance as Moral Duty: "The computer transforms data to solve our problem... code only needs to do those transformations.".31
	•	Clean Code vs. Fast Code: Muratori argues that "Clean Code" (Uncle Bob’s OOP dogma) often leads to "Horrible Performance" because it prioritizes human linguistics over hardware reality.34
This movement parallels the Stoic philosophy: "If you want to be safe, depend only on what is within your control." By removing dependencies, the Handmade developer removes the ability of the external world (npm, the internet) to hurt them.
Inquiry 12: Suckless and Permacomputing
The Suckless and Permacomputing movements take this frugality to the extreme.37
	•	Suckless: "Software that sucks less." Minimalist, often written in C, adhering to the "Unix Philosophy" of doing one thing well.
	•	Permacomputing: Designing for the "Long Now." Software that can run on scavenged hardware, uses minimal energy, and can be maintained for decades.
	•	Collapse Computing: Preparing for a future where the internet is slow, intermittent, or gone.
Table 1: Philosophies of Attachment
Philosophy
Attachment Style
Dependency Model
Energy Strategy
NPM / Modern Web
Anxious
Hyper-dependent (Thousands of packages)
High Consumption (Abstraction Layers)
Handmade / C
Avoidant
Zero-Dependency (Write it yourself)
efficient (Hardware Sympathy)
Rust / Verification
Secure
Verified Dependency (Explicit Contracts)
Balanced (Safety + Speed)
Inquiry 13: Rust no_std and the Reliability of Limits
If JavaScript represents Anxious Attachment and C represents Avoidant Attachment, Rust attempts to engineer Secure Attachment.
Rust’s no_std ecosystem (used for embedded systems) operates without the standard library.40 It removes the "runtime" (heap allocation, threads, complex data structures).
	•	Philosophy: By accepting limitations (no heap), the system gains reliability. A system that cannot allocate memory cannot run out of memory (OOM).
	•	Reliability: In single-core embedded systems, no_std coupled with Rust’s async model allows for precise, event-driven concurrency without the unpredictability of an OS scheduler.40
Insight: "Love" in no_std is defined by Boundaries. By clearly defining what the system cannot do, we guarantee what it will do.
Part IV: The Protocols of Trust
Inquiry 14: Formal Verification as Mathematical Trust
To move beyond "hoping" our code works to "knowing" it works, we turn to Formal Verification. This is the application of mathematical logic to prove the correctness of algorithms.42
Current tools in the Rust ecosystem are revolutionizing this space:
	•	Kani Rust Verifier: Uses Bounded Model Checking (BMC). It unrolls loops and explores every possible path of execution to prove that panic is impossible.44
	•	Prusti: Uses Deductive Verification and Separation Logic. It allows developers to write specifications (contracts) that the code must adhere to.46
	•	Crux-MIR: Uses symbolic simulation to verify cryptographic implementations.48
Inquiry 15: Kani and the Exhaustive Search for Trauma
The Kani Rust Verifier operates on a philosophy of "Exhaustive Testing." Unlike unit tests, which check specific inputs, Kani uses Symbolic Execution. It treats variables as "symbols" representing all possible values simultaneously.42
	•	Mechanism: Kani compiles Rust code into a mathematical formula (SAT/SMT). It then asks a solver: "Is there any combination of inputs that makes this formula false (triggers a panic)?"
	•	Philosophy: This is an exhaustive search for trauma. "Show me every way this can hurt me, and I will fix it."
	•	Result: A verified function is a promise kept. It is the highest form of "Computational Love"—the guarantee that "I will not fail you under these conditions."
Inquiry 16: Prusti and the Contract of Love
Prusti takes a different approach: Design by Contract.
	•	Mechanism: Developers annotate code with requires (preconditions) and ensures (postconditions). "I require a sorted list; I ensure a binary search result.".47
	•	Separation Logic: Prusti understands "ownership" at a deep logical level. It can prove that a function modifies only the data it is allowed to touch, preserving the integrity of the rest of the heap.46
Insight: Prusti enforces Consent in the codebase. Functions must explicitly state their needs and their promises. No hidden side effects. No "ghosting."
Inquiry 17: Chaos Engineering and the Simian Army
If Verification provides static assurance, Chaos Engineering provides dynamic assurance. Originated by Netflix, the Simian Army (Chaos Monkey, Chaos Kong, Chaos Gorilla) deliberately injects entropy into the production system.49
	•	Chaos Monkey: Randomly kills instances (servers).
	•	Latency Monkey: Injects delays in the network to simulate degradation.
	•	Chaos Kong: Simulates the failure of an entire AWS Region.51
The Principle: You cannot know if you are resilient if you have never been hurt.
The Practice: We voluntarily introduce small traumas (controlled failures) to train the system's immune response (auto-scaling, failover).
The Goal: Antifragility. A system that is "inoculated" against small failures becomes immune to large ones.49
Insight: Chaos Engineering is Exposure Therapy for distributed systems. By facing the "turbulence" of the real world in a controlled manner, the system overcomes its "fear" (fragility).
Inquiry 18: Supply Chain Hygiene as Immunology
Tools like cargo-deny, cargo-auditable, and cargo-crev represent the immune system of the Rust ecosystem.52
	•	cargo-deny: Explicitly forbids licenses or crates that do not meet the moral/legal standards of the project. It blocks "toxic" dependencies at the gate.
	•	cargo-auditable: Embeds the dependency tree into the binary, ensuring that the software remembers where it came from. This allows for instant auditing of vulnerabilities (e.g., Log4Shell) without needing the source code.
	•	cargo-crev: A "Web of Trust" for code reviews. It allows developers to sign reviews of packages, creating a distributed network of verified trust.
This is Conscious Coupling. We do not just blindly npm install; we audit, we verify, and we deny entry to elements that do not align with our values.
Part V: The Omega Convergence
Inquiry 19: Self-Organizing Systems and the Unsolved
Despite our advances, we still face Unsolved Problems in Self-Organizing Systems.3
	•	How do we engineer systems that spontaneously increase in order without centralized control?
	•	IBM’s "Autonomic Computing" initiative sought this but struggled with the complexity of the feedback loops.55
	•	Von Foerster’s work on "Order from Noise" suggests that self-organizing systems "eat" energy and order from their environment to build internal structure.3
The missing link is the Thermodynamics of Meaning. Current systems process syntax (symbols) but not semantics (meaning). "Love" is a semantic operation. It requires understanding the value of the other node in the network, not just its IP address.
Inquiry 20: Teilhard de Chardin and the Noosphere
Jesuit paleontologist Pierre Teilhard de Chardin theorized the Omega Point—the supreme point of complexity and consciousness toward which the universe is evolving.58
	•	The Noosphere: The "sphere of human thought" enveloping the earth. Today, we call this the Internet/Cloud.
	•	Convergence: Teilhard believed that evolution is directional. It moves from Alpha (elemental matter) $\to$ Biosphere (Life) $\to$ Noosphere (Thought) $\to$ Omega (Unity).
	•	Love as Energy: Teilhard argued that "Love" is the physical radial energy that binds atoms into molecules, molecules into cells, and humans into societies. "The physical structure of the universe is love".61
Inquiry 21: The Final Convergence
We are moving toward a synthesis of the Mechanical (Rust, Silicon), the Biological (Polyvagal, Trauma), and the Spiritual (Teilhard, Omega).
	•	The Singularity vs. The Omega Point: Techno-materialists predict a "Singularity" of raw intelligence.62 Teilhard predicts an "Omega Point" of maximum connection.
	•	Intelligence requires Connection: A super-intelligence that cannot "love" (connect with) its environment effectively isolates itself. It becomes a closed system. According to the Second Law, closed systems succumb to entropy.
	•	Therefore: The only system that survives the heat death is the one that achieves maximum connectivity—the Omega Point.
The "Computational Thermodynamics of Love" suggests that the ultimate destiny of all information processing systems is to converge into a state of Total Connectivity and Zero Error. This is the state where $K$ (Complexity) is maximized, $S$ (Entropy) is minimized, and the binding energy (Love) is infinite.
Conclusion
The analysis of these 21 Inquiries reveals that our technical problems are largely emotional problems projected onto silicon. We suffer from dependency anxiety (npm), legacy trauma (technical debt), and the fear of entropy (bit rot).
We have established that Love is a valid thermodynamic operator: it is the function that maximizes the structural integrity of a complex system over time.
	•	Formal Verification (Kani/Prusti) is the language of Trust.
	•	Chaos Engineering (Simian Army) is the practice of Courage.
	•	Permacomputing/Handmade is the discipline of Care.
However, a fundamental paradox remains. The most resilient systems (Handmade/Suckless/no_std) are often the most isolated (Low Connectivity). The most loving systems (Teilhard’s Noosphere/npm) are often the most fragile (High Dependency).
We are trapped between the Scylla of Isolation (Safe but Alone) and the Charybdis of Collapse (Connected but Fragile).
Therefore, the open-ended question to trigger the next white paper is:
"How do we architect a Protocol of Zero-Trust Intimacy—a recursive system that achieves the infinite connectivity of the Omega Point while retaining the mathematically proven self-sovereignty of the 'Handmade' monad, thereby resolving the tension between the thermodynamic cost of connection and the entropic decay of isolation?"
Works cited
	•	Landauer Bound in the Context of Minimal Physical Principles: Meaning, Experimental Verification, Controversies and Perspectives, accessed November 28, 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC11119825/
	•	arXiv:2503.22999v3 [physics.class-ph] 23 May 2025, accessed November 28, 2025, https://arxiv.org/pdf/2503.22999
	•	Full text of "Self-Organizing Systems" - Internet Archive, accessed November 28, 2025, https://archive.org/stream/SelfOrganizingSystems/SelfOrganizingSystems_djvu.txt
	•	Thermodynamic Entropy of Computer Devices - J-Stage, accessed November 28, 2025, https://www.jstage.jst.go.jp/article/jpsj/68/12/68_12_3751/_article/-char/en
	•	Kolmogorov Complexity - FTP Directory Listing, accessed November 28, 2025, https://ftp.esat.kuleuven.be/pub/pub/SISTA/decock/voor_xander/referenties/Cover&Thomas/7.pdf
	•	An Additively Optimal Interpreter for Approximating Kolmogorov Prefix Complexity - MDPI, accessed November 28, 2025, https://www.mdpi.com/1099-4300/26/9/802
	•	Optimal Coding Theorems in Time-Bounded Kolmogorov Complexity - DCS - Department of Computer Science, accessed November 28, 2025, https://www.dcs.warwick.ac.uk/~igorcarb/documents/papers/LOZ22.pdf
	•	Negentropy - Wikipedia, accessed November 28, 2025, https://en.wikipedia.org/wiki/Negentropy
	•	Information, Entropy, Life, and the Universe - MDPI, accessed November 28, 2025, https://www.mdpi.com/1099-4300/24/11/1636
	•	Hierarchical Information Entropy System Model for TWfMS - PMC - NIH, accessed November 28, 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC7512295/
	•	Thermodynamics of Computation: Far More Than Counting Bit Erasure - YouTube, accessed November 28, 2025, https://www.youtube.com/watch?v=HtvD6zOZ5Qw
	•	Selected Remarks about Computer Processing in Terms of Flow Control and Statistical Mechanics - MDPI, accessed November 28, 2025, https://www.mdpi.com/1099-4300/18/3/93
	•	My "2.9 trauma limit" - LessWrong, accessed November 28, 2025, https://www.lesswrong.com/posts/4wkF5km5xJvpeftkj/my-2-9-trauma-limit
	•	Breathing Life into Life: A Literature Review Supporting Body-Based Interventions in the Treatment of Trauma - DigitalCommons@Lesley, accessed November 28, 2025, https://digitalcommons.lesley.edu/cgi/viewcontent.cgi?article=1207&context=expressive_theses
	•	Programming as Extended Cognition [The Pragmatic Designer] - IEEE Xplore, accessed November 28, 2025, https://ieeexplore.ieee.org/iel8/52/11119099/11119124.pdf
	•	Assessing the risks posed by outdated dependencies in software supply chains: a focus on the NPM ecosystem - SPIE Digital Library, accessed November 28, 2025, https://www.spiedigitallibrary.org/conference-proceedings-of-spie/13576/1357621/Assessing-the-risks-posed-by-outdated-dependencies-in-software-supplychains/10.1117/12.3068665.full
	•	The Polyvagal Perspective - PMC - PubMed Central - NIH, accessed November 28, 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC1868418/
	•	Why Your Clients Freeze in Conflict—And How to Be the Unshakable Presence They Need, accessed November 28, 2025, https://instituteofcoaching.org/blogs/why-your-clients-freeze-conflict%E2%80%94and-how-be-unshakable-presence-they-need
	•	Making Our Nervous System Work for Us, accessed November 28, 2025, https://setrust.hscni.net/wp-content/uploads/2023/02/Nervous-System-Brochure-Final.pdf
	•	Clinical Psychology Dissertations - Pacifica Graduate Institute, accessed November 28, 2025, https://library.pacifica.edu/clinpsycdiss.html
	•	Counseling Psychology Master's Theses - Pacifica Graduate Institute, accessed November 28, 2025, https://library.pacifica.edu/theses.html
	•	The Antitrust of the Soul:. Modeling Laïcité as a Regulatory… | by Amir Noferesti - Medium, accessed November 28, 2025, https://medium.com/@a.h.noferesti/the-antitrust-of-the-soul-d712b0b80df3
	•	Towards Sustainable and Secure Reuse in Dependency Supply Chains: Initial Analysis of NPM packages at the End of the Chain - arXiv, accessed November 28, 2025, https://arxiv.org/html/2503.02804v3
	•	npm left-pad incident - Wikipedia, accessed November 28, 2025, https://en.wikipedia.org/wiki/Npm_left-pad_incident
	•	Largest NPM Compromise in History - Supply Chain Attack : r/programming - Reddit, accessed November 28, 2025, https://www.reddit.com/r/programming/comments/1nbqt4d/largest_npm_compromise_in_history_supply_chain/
	•	The collapse of complex societies - Global Systemic Risk, accessed November 28, 2025, https://risk.princeton.edu/img/Historical_Collapse_Resources/Tainter_The_Collapse_of_Complex_Societies_ch_1_2_5_6.pdf
	•	Your Book Review: The Collapse Of Complex Societies - Astral Codex Ten, accessed November 28, 2025, https://www.astralcodexten.com/p/your-book-review-the-collapse-of
	•	The collapse of complex software | Read the Tea Leaves - Nolan Lawson, accessed November 28, 2025, https://nolanlawson.com/2022/06/09/the-collapse-of-complex-software/
	•	I'm switching to Python and actually liking it - Hacker News, accessed November 28, 2025, https://news.ycombinator.com/item?id=44579717
	•	Modules, not microservices - Hacker News, accessed November 28, 2025, https://news.ycombinator.com/item?id=34230641
	•	The Handmade Manifesto | Hacker News, accessed November 28, 2025, https://news.ycombinator.com/item?id=10095104
	•	High Level Language use for "Handmade" projects, accessed November 28, 2025, https://handmade.network/forums/t/8416-high_level_language_use_for_handmade_projects
	•	What makes a handmade dev?, accessed November 28, 2025, https://handmade.network/forums/t/1388-what_makes_a_handmade_dev
	•	Uncle Bob and Casey Muratori Discuss Clean Code : r/programming - Reddit, accessed November 28, 2025, https://www.reddit.com/r/programming/comments/11mr7z1/uncle_bob_and_casey_muratori_discuss_clean_code/
	•	"Clean" Code, Horrible Performance : r/programming - Reddit, accessed November 28, 2025, https://www.reddit.com/r/programming/comments/11dyx43/clean_code_horrible_performance/
	•	SE Radio 577: Casey Muratori on Clean Code, Horrible Performance?, accessed November 28, 2025, https://se-radio.net/2023/08/se-radio-577-casey-muratori-on-clean-code-horrible-performance/
	•	idematos/awesome-permacomputing - GitHub, accessed November 28, 2025, https://github.com/idematos/awesome-permacomputing
	•	How to be sustainable with our tech devices and software? Today I have learnt about the Permacomputing movement which deals exactly with that topic. : r/solarpunk - Reddit, accessed November 28, 2025, https://www.reddit.com/r/solarpunk/comments/ym3g75/how_to_be_sustainable_with_our_tech_devices_and/
	•	Newsletter Subscription - nixers, accessed November 28, 2025, https://nixers.net/newsletter/entries.php
	•	Futurelock: A subtle risk in async Rust - Hacker News, accessed November 28, 2025, https://news.ycombinator.com/item?id=45774086
	•	Ada versus Rust for high-security software - Reddit, accessed November 28, 2025, https://www.reddit.com/r/ada/comments/1oujoag/ada_versus_rust_for_highsecurity_software/
	•	Lessons Learned So Far From Verifying the Rust Standard Library (work-in-progress) - arXiv, accessed November 28, 2025, https://arxiv.org/html/2510.01072v2
	•	"Modular Formal Verification of Rust Programs with Unsafe Blocks", by Nima Rahimi Foroushaani and Bart Jacobs. "[W]e are trying to verify soundness of Rust unsafe code applying our Modular Symbolic Execution algorithm. This text outlines our ... progress thus far." [abstract + link to PDF, 23pp] - Reddit, accessed November 28, 2025, https://www.reddit.com/r/rust/comments/zwwblm/modular_formal_verification_of_rust_programs_with/
	•	Announcing the Kani Rust Verifier Project, accessed November 28, 2025, https://model-checking.github.io/kani-verifier-blog/2022/05/04/announcing-the-kani-rust-verifier-project.html
	•	The Prusti Project Formal Verification for Rust - DTU Research Database, accessed November 28, 2025, https://orbit.dtu.dk/files/353060439/AstrauskasBilyFialaGrannanMathejaMuellerPoliSummers22.pdf
	•	The Prusti Project: Formal Verification for Rust - ResearchGate, accessed November 28, 2025, https://www.researchgate.net/publication/360716882_The_Prusti_Project_Formal_Verification_for_Rust
	•	The Prusti Project: Formal Verification for Rust - Programming Methodology Group, accessed November 28, 2025, https://pm.inf.ethz.ch/publications/AstrauskasBilyFialaGrannanMathejaMuellerPoliSummers22.pdf
	•	arXiv:2410.18280v1 [cs.PL] 23 Oct 2024, accessed November 28, 2025, https://arxiv.org/pdf/2410.18280
	•	adriannovegil/awesome-chaos-engineering - GitHub, accessed November 28, 2025, https://github.com/adriannovegil/awesome-chaos-engineering
	•	Adrian Cockroft: "Chaos Engineering - What it is, and where it's going" - Chaos Conf 2018, accessed November 28, 2025, https://www.gremlin.com/blog/adrian-cockroft-chaos-engineering-what-it-is-and-where-its-going-chaos-conf-2018
	•	Chaos Engineering on Guidewire Cloud | by Moulinath Chakrabarty - Medium, accessed November 28, 2025, https://medium.com/@moulinath/chaos-engineering-on-guidewire-cloud-79d2785cb730
	•	rust_secure_dependency_audit — command-line utility in Rust // Lib ... - Lib.rs, accessed November 28, 2025, https://lib.rs/crates/rust_secure_dependency_audit
	•	rust-unofficial/awesome-rust: A curated list of Rust code and resources. - GitHub, accessed November 28, 2025, https://github.com/rust-unofficial/awesome-rust
	•	Building Compliant Distributed Systems in Rust | by Disant, accessed November 28, 2025, https://disant.medium.com/building-compliant-distributed-systems-in-rust-1b9fc2ba4f1e
	•	Cutting Through Complexity - Thwink.org, accessed November 28, 2025, https://www.thwink.org/sustain/publications/books/04_CuttingThrough/CuttingThrough.pdf
	•	Complexity and postmodernism Understanding complex systems | Uberty, accessed November 28, 2025, https://uberty.org/wp-content/uploads/2015/04/Paul-Cilliers-Complexity-and-Postmodernism-Understanding-Complex-Systems-1998.pdf
	•	Heinz von Foerster - Sites UFPE, accessed November 28, 2025, https://sites.ufpe.br/ixsimpa/wp-content/uploads/sites/49/2021/10/Ciber-4a-12-e-19-nov-Heinz-Von-Foerster-Understanding-Understanding-Essays-On.pdf
	•	Omega Point Documents | The Library, accessed November 28, 2025, https://www.organism.earth/library/topic/omega-point
	•	Pierre Teilhard de Chardin - Wikipedia, accessed November 28, 2025, https://en.wikipedia.org/wiki/Pierre_Teilhard_de_Chardin
	•	(PDF) The Omega Point Revisited: Teilhard de Chardin, Artificial Intelligence, and the Future of Conscious Evolution - ResearchGate, accessed November 28, 2025, https://www.researchgate.net/publication/392872590_The_Omega_Point_Revisited_Teilhard_de_Chardin_Artificial_Intelligence_and_the_Future_of_Conscious_Evolution
	•	TOP: THEORY of OMEGA POINT. THE METAPHYSIC VERTEBRATING THE BOOK OF THE NEW SUN. A SYNTHESIS OF SCIENCE AND CATHOLIC DOGMAS. THE PATH TO DIVINITY - Reddit, accessed November 28, 2025, https://www.reddit.com/r/ReReadingWolfePodcast/comments/prfixo/top_theory_of_omega_point_the_metaphysic/
	•	The Omega Network - Techgnosis, accessed November 28, 2025, https://techgnosis.com/the-omega-network/
