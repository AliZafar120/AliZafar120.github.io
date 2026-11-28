CONF = {
    "conf": "eurosys", "year": 2026, "name": "EuroSys 2026",
    "full_name": "21st European Conference on Computer Systems",
    "dates": "April 27 to 30, 2026, Edinburgh, UK",
    "url": "https://2026.eurosys.org/papers.html",
    "status": "held",
    "topics": ["LLM serving", "MoE training", "RL post-training", "collective communication", "KV cache", "LLM fine-tuning"],
    "summary_html": """<p>EuroSys 2026 accepted 138 papers, and machine learning systems filled whole tracks rather than a session: LLM Training at Scale, LLM Inference, LLM Serving and Agents, Distributed Training and Collective Communication, and a track on compilers, quantization and fine-tuning. The dominant theme on the training side was production scale. ByteDance presented three MegaScale papers (MoE, multimodal and data loading) describing clusters of more than a thousand Hopper GPUs, and several groups attacked load imbalance in data parallel training when sequence lengths vary.</p>
<p>Two new topics appeared compared with 2025. Reinforcement learning post-training of LLMs became a systems problem in its own right, with <strong>Laminar</strong> replacing the synchronous rollout-then-train loop by trajectory-level asynchrony on 1,024 GPUs. And serving papers stopped optimizing a single latency target: <strong>AdaServe</strong> customizes speculative decoding per request so a batch can hold requests with different SLOs, while <strong>KunServe</strong> frees memory under KV-cache pressure by dropping replicated model parameters instead of evicting requests.</p>
<p>Other standouts: <strong>MegaScale-MoE</strong> cut MoE training communication with sequence and expert parallelism plus low-precision all-to-all; <strong>STAlloc</strong> planned GPU memory offline to remove allocator fragmentation; <strong>FlashOverlap</strong> overlapped GEMMs with unmodified NCCL collectives by signaling when tile groups finish; <strong>SkyWalker</strong> balanced LLM traffic across regions while keeping prefix caches warm.</p>""",
    "papers": [
        {
            "slug": "megascale-moe",
            "title": "MegaScale-MoE: Large-Scale Communication-Efficient Training of Mixture-of-Experts Models in Production",
            "authors": "Chao Jin et al. (Peking University, ByteDance Seed)",
            "url": "https://arxiv.org/abs/2505.11432",
            "pdf": "https://arxiv.org/pdf/2505.11432",
            "topics": ["MoE training", "collective communication"],
            "problem": "Mixture-of-experts models have far more parameters than dense models of the same compute, so they are split over more GPUs, and every MoE layer adds two all-to-all exchanges to dispatch tokens to experts and bring results back. On Hopper GPUs with low-precision math, the arithmetic got faster but the network did not, and in ByteDance's production runs communication took 43.6% of the forward pass and about a third of the whole training step.",
            "solution": "Choose a different parallelism for each part of the MoE layer so that less data has to move: sequence parallelism for attention and expert parallelism for the experts, replacing some all-to-all traffic with all-gather and reduce-scatter. Then hide what remains by reordering operators across the step and fusing communication into GEMM kernels, and shrink it further by sending gradients and activations in BF16 or FP8.",
            "key_result": "Training a 352B-parameter MoE model on 1,440 NVIDIA Hopper GPUs at 1.41M tokens/s, 1.88x the throughput of Megatron-LM (from the abstract).",
            "detail": {
                "problem_html": """<p>An MoE transformer keeps the attention blocks of a dense model but replaces each feed-forward network with a set of experts, of which only a few are active per token. Total parameters grow several-fold for the same per-token compute, so the model must be spread across more GPUs with tensor, pipeline or expert parallelism, and each kind of parallelism adds collectives.</p>
<p>The expert layers also add traffic that dense models do not have. In both the forward and the backward pass, tokens must be routed to the GPUs holding their chosen experts and the results routed back, two all-to-all exchanges per layer. Measured on ByteDance's production runs on Hopper GPUs, communication accounted for <strong>43.6% of the forward pass</strong> and <strong>32% of the entire training time</strong>.</p>
<p>Hardware trends make this worse rather than better. Each GPU generation raises matrix throughput and the industry has moved from FP32 to BF16 and now FP8 arithmetic, while interconnect bandwidth grows more slowly. The same collective therefore occupies a larger share of a shorter step, and standard frameworks such as Megatron-LM, which apply tensor parallelism to the whole layer, leave most of this time exposed.</p>""",
                "method_html": """<p><strong>Per-module parallelism.</strong> MegaScale-MoE treats attention and the expert FFNs as separate parallelism problems inside one layer. Attention uses sequence parallelism instead of tensor parallelism: each GPU holds the full attention weights for a slice of the sequence, so the all-reduce of tensor parallelism becomes a far cheaper exchange of activations (the paper derives roughly a quarter of the communication latency of TP). The experts use expert parallelism, each GPU owning a subset of experts. When the number of experts chosen per token exceeds the parallel degree, the dispatch all-to-all is replaced by an all-gather followed by a reduce-scatter, since every GPU needs most of the tokens anyway.</p>
<p><strong>Inter-operator overlap.</strong> The forward and backward graphs are rescheduled so that each collective runs alongside an independent computation. The paper pairs this with <strong>selective activation rematerialization</strong>: cheap activations are recomputed inside the communication shadow while expensive ones are kept, cutting activation memory by about half without slowing the step.</p>
<p><strong>Intra-operator overlap.</strong> Where no independent computation exists, communication is fused into the GEMM itself. Custom kernels pair all-to-all with the GEMM that consumes or produces its data (A2A+GEMM, GEMM+A2A, and a grouped GEMM for experts), using barriers in device memory so that a tile of the matrix multiply starts as soon as its input chunk has arrived. Tokens are sorted so that each GPU depends on as few peers as possible.</p>
<p><strong>Communication compression.</strong> In BF16 training, gradients are cast to BF16 before the data-parallel exchange, halving that traffic, with the pattern changed to an all-to-all within the data parallel group so the reduction happens after the cast. In FP8 training, activations crossing the all-to-all are quantized per token in the forward pass and per channel in the backward pass, which the paper shows preserves convergence.</p>""",
                "method_diagrams": [
                    {"title": "One MoE layer: Megatron-style TP versus MegaScale-MoE", "ascii": """Megatron-LM (TP everywhere)          MegaScale-MoE
+-----------+ all-reduce +-------+    +-----------+  small act.  +--------+
| attention |----------->| FFN   |    | attention | exchange(SP) | expert |
| TP shards |            | TP    |    | SP shards |------------->| EP     |
+-----------+            +-------+    +-----------+              | shards |
  all-to-all dispatch + combine        all-gather / reduce-scatter +--------+
  in BF16/FP32, exposed                in BF16/FP8, fused into GEMM kernels"""},
                    {"title": "Intra-operator overlap: GEMM tiles start as chunks arrive", "ascii": """GPU k receives token chunks from peers:   chunk0  chunk1  chunk2  chunk3
                                           |       |       |       |
device-memory barrier per chunk            v       v       v       v
GroupedGEMM tiles:                     [tile0 ][tile1 ][tile2 ][tile3 ]
                            compute of chunk i overlaps arrival of chunk i+1"""},
                ],
                "results_html": """<p>The headline run trains an internal <strong>352B-parameter MoE model</strong> on <strong>1,440 NVIDIA Hopper GPUs</strong> with 8,192-token sequences, compared against Megatron-LM. MegaScale-MoE reaches <strong>1.41M tokens/s</strong>, a <strong>1.88x</strong> improvement. Strong scaling from 240 to 1,440 GPUs keeps the speedup between 1.65x and 1.88x, and weak scaling shows 1.74x to 1.79x with near-linear scalability. Public models (Mixtral 8x7B and 8x22B, Hunyuan-Large, Phi-3.5-MoE, DeepSeekMoE) are also evaluated, on H800, H20 and A100 GPUs.</p>
<p>An ablation on the 352B model at 240 GPUs attributes the gains: switching to SP for attention and EP for experts adds 13% throughput, inter-operator overlap another 9%, and intra-operator overlap a further 6%, for 1.28x over the tensor-parallel starting point before compression is counted. The fused kernels alone reduce combined GEMM plus communication time by 1.2x to 4.7x across the tested models, and selective rematerialization cuts activation memory by 45.5% and 57.2% on the two Mixtral variants at under 0.5% cost in speed.</p>""",
                "results_chart": {"title": "Training throughput, 352B MoE on 1,440 Hopper GPUs", "unit": "x vs Megatron-LM", "note": "Abstract: 1.41M tokens/s, 1.88x the efficiency of Megatron-LM; the ablation in the paper gives +13% (SP+EP), +9% (inter-op overlap), +6% (intra-op overlap) at 240 GPUs.",
                                  "bars": [{"label": "Megatron-LM", "value": 1.0}, {"label": "MegaScale-MoE", "value": 1.88}]},
                "results_ascii": """Megatron-LM:   [attn][=comm=][ffn][===a2a===][comm]   comm ~32% of the step
MegaScale-MoE: [attn][ffn+a2a fused][recompute|comm]   shorter, comm hidden""",
                "takeaways_html": """<ul>
<li>In MoE training the communication pattern, not the FLOPs, decides the step time; choosing parallelism per sub-module (SP for attention, EP for experts) is the biggest single lever.</li>
<li>Overlap has to happen at two levels: between independent operators across the step, and inside kernels where a GEMM can consume chunks as they land.</li>
<li>Low-precision communication (BF16 gradients, FP8 all-to-all with per-token or per-channel scaling) is safe for convergence and halves bytes on the wire.</li>
<li>This is a production report: the design assumes a homogeneous Hopper cluster with NVLink and RDMA, and the custom fused kernels are hardware specific.</li>
<li>The paper is one of three MegaScale papers at EuroSys 2026 (with MegaScale-Omni and MegaScale-Data), which together describe ByteDance's training stack.</li>
</ul>""",
            },
        },
        {
            "slug": "stalloc",
            "title": "STAlloc: Enhancing Memory Efficiency in Large-Scale Model Training with Spatio-Temporal Planning",
            "authors": "Zixiao Huang et al. (Tsinghua University, Infinigence-AI)",
            "url": "https://arxiv.org/abs/2507.16274",
            "pdf": "https://arxiv.org/pdf/2507.16274",
            "topics": ["LLM training", "GPU memory"],
            "problem": "PyTorch's caching allocator places each tensor in the best-fitting free block without knowing how long the tensor will live. Training optimizations such as virtual pipeline stages and activation recomputation interleave allocations and frees in complex patterns, so free memory ends up scattered in holes too small to use; the paper measures up to 43% of GPU memory wasted this way, forcing smaller batches or out-of-memory failures.",
            "solution": "Training iterations repeat the same allocation sequence, so STAlloc profiles one iteration, then solves offline for a near-optimal placement of every tensor in address space and time, grouping requests by lifetime phase and size. At run time a static allocator hands out the planned addresses in O(1), while a dynamic allocator fits unpredictable tensors (for example MoE routing buffers) into gaps the plan left idle.",
            "key_result": "Fragmentation reduced by 85.1% on average (up to 100%), saving up to 56.3 GB of GPU memory and improving training throughput by up to 32.5% by enabling configurations that otherwise run out of memory (from the abstract and evaluation).",
            "detail": {
                "problem_html": """<p>Deep learning frameworks allocate GPU memory through a caching allocator: cudaMalloc is slow, so PyTorch keeps freed blocks in pools and serves new requests from the best-fitting cached block. The allocator sees only sizes; it has no idea whether a tensor will live for one kernel or the whole iteration. A long-lived tensor placed in the middle of a region fragments it for the rest of the step.</p>
<p>LLM training makes this worse. Virtual pipeline parallelism interleaves several model chunks per GPU, and activation recomputation frees and re-creates activations mid-backward. The paper measures about <strong>30% more allocation requests</strong> per iteration and a pattern that alternates allocations and frees instead of a clean allocate-then-free ramp. On GPT-2 with recomputation, memory efficiency (bytes in live tensors over bytes reserved) drops to roughly 60%; across workloads fragmentation wastes <strong>up to 43%</strong> of GPU memory.</p>
<p>The cost is not just memory. When a configuration runs out of memory because of fragmentation, practitioners fall back to smaller micro-batches, more recomputation or more parallelism, and the paper shows these workarounds cost between 5.4% and 24.5% of throughput. Virtual-memory approaches such as PyTorch's expandable segments or GMLake stitch physical pages under the hood but still allocate online without lifetime information.</p>""",
                "method_html": """<p><strong>Allocation profiler.</strong> STAlloc hooks the framework for one training iteration and records every request's size, allocation and deallocation time, the computation phase (which micro-batch, forward or backward, which layer) and whether the request came from a module whose shapes vary between iterations. Iterations in training are regular, so this trace is a reliable predictor of the next ones.</p>
<p><strong>Plan synthesizer.</strong> The offline planner exploits two regularities. Spatially, there are very few distinct sizes: a Llama2-7B iteration issues over 50,000 allocations but only 32 distinct tensor sizes. Temporally, tensors fall into persistent (weights, gradients, optimizer state), scoped (activations living from forward to the matching backward) and transient (intermediates within one operator) classes. Rather than solve the NP-hard placement problem directly, the planner builds <strong>HomoPhase groups</strong> of requests that share allocation and deallocation phases, merges adjacent groups when a time-times-memory metric improves, splits them into <strong>HomoSize groups</strong>, and lays each size out in memory layers that minimize gaps. Groups are then integrated from largest size to smallest, with small requests dropped into the free intervals of larger ones.</p>
<p><strong>Dynamic reusable space.</strong> Some tensors, such as the token buffers of MoE layers, change size every iteration and cannot be planned exactly. For these the planner computes, per layer, which regions of the static plan are idle during the layer's lifetime, and records them as reusable space.</p>
<p><strong>Runtime allocator.</strong> Before training, a fixed pool is reserved. Requests classified as static are served by the planned address in constant time, in order. Dynamic requests go to a best-fit allocator that first tries the precomputed reusable regions intersected with what is currently free, and only then falls back to PyTorch's own caching allocator. Classification uses framework hooks that identify the current layer, so the allocator knows which requests are predictable without changes to model code.</p>""",
                "method_diagrams": [
                    {"title": "Offline plan, online O(1) allocation", "ascii": """iteration 0 (profile)              iterations 1..N
+--------------------+  trace  +------------------+  plan  +----------------+
| hooks: size,       |-------->| plan synthesizer |------->| static alloc:  |
| t_alloc, t_free,   |         | HomoPhase groups |        | addr[i] in O(1)|
| phase, dyn?        |         | -> HomoSize      |        +----------------+
+--------------------+         | -> memory layers |  idle  +----------------+
                               | -> reusable gaps |------->| dynamic alloc  |
                               +------------------+  gaps  | (MoE buffers)  |
                                                           | best fit, then |
                                                           | PyTorch pool   |
                                                           +----------------+"""},
                    {"title": "Why best-fit fragments and planning does not", "ascii": """address ->
best-fit:  [W][a1][a2][W][a3][  hole  ][a4][hole][W]   holes too small for a5
planned:   [W W W][a1 a2 a3 a4 ...scoped by lifetime...][transient reuse]
           persistent    scoped activations packed by phase   gaps known ahead"""},
                ],
                "results_html": """<p>Evaluated on 8x A800-80GB nodes, up to 16 nodes of H200-141GB GPUs, and 8 AMD MI210-64GB nodes, on dense models (GPT-2 345M, Llama2-7B, Qwen2.5 from 7B to 72B) and the sparse Qwen1.5-MoE-A2.7B, against the PyTorch caching allocator, PyTorch expandable segments and GMLake.</p>
<p>STAlloc brings memory efficiency on dense models above <strong>95%</strong> (up to 100%) where PyTorch achieves 57% to 90%, and to 93.7% to 97.8% on the MoE model. Fragmentation drops by <strong>85.1% on average</strong>, saving up to <strong>56.3 GB</strong> of peak memory. The allocator itself costs under 0.05% of throughput, and plan synthesis takes about two minutes, up to six for complex cases. The throughput gain comes from unlocking configurations: training Qwen2.5-14B on 16 GPUs with a virtual pipeline only fits with STAlloc, reaching 464.3 TFLOPS where PyTorch and expandable segments run out of memory and the fallback configurations lose 5.4% to 24.5% of throughput, for a reported gain of <strong>up to 32.5%</strong>.</p>""",
                "results_chart": {"title": "GPU memory efficiency on dense models", "unit": "% of reserved memory in live tensors", "note": "Evaluation section: PyTorch caching allocator achieves 57% to 90% (range shown as its endpoints); STAlloc exceeds 95% and reaches 100%.",
                                  "bars": [{"label": "PyTorch (worst case)", "value": 57}, {"label": "PyTorch (best case)", "value": 90}, {"label": "STAlloc (minimum)", "value": 95}, {"label": "STAlloc (best case)", "value": 100}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Training iterations are repetitive enough that memory placement can be solved offline; the allocator's missing piece was lifetime, not a better online heuristic.</li>
<li>Grouping by lifetime phase first and by size second turns an NP-hard placement into something that plans in minutes.</li>
<li>Reclaimed memory converts to throughput only indirectly, by allowing larger batches or fewer recomputation and pipeline tricks.</li>
<li>Limitation: anything whose shapes change per iteration (MoE routing, dynamic sequence lengths) falls back to online allocation, and the plan must be redone when the configuration changes.</li>
</ul>""",
            },
        },
        {
            "slug": "adaserve",
            "title": "AdaServe: Accelerating Multi-SLO LLM Serving with SLO-Customized Speculative Decoding",
            "authors": "Zikun Li et al. (Carnegie Mellon University, Princeton University, EPFL, Amazon Web Services)",
            "url": "https://arxiv.org/abs/2501.12162",
            "pdf": "https://arxiv.org/pdf/2501.12162",
            "topics": ["LLM serving", "speculative decoding"],
            "problem": "A single deployment serves a coding assistant that needs tokens every 40 ms, a chatbot that is fine at 50 ms and a summarizer that tolerates 150 ms. Continuous batching treats every request the same, so either the batch is kept small to protect the strict requests and throughput suffers, or it is grown for throughput and the strict requests miss their time-per-output-token targets.",
            "solution": "Use speculative decoding as a per-request knob: a request with a tight SLO gets a larger draft token tree so it advances several tokens per verification step, while relaxed requests get fewer draft tokens. Each decoding iteration is a constrained optimization that first spends verification budget to satisfy every request's TPOT target, then spends the rest on the draft tokens most likely to be accepted anywhere in the batch.",
            "key_result": "Up to 4.3x fewer SLO violations and up to 1.9x higher goodput than the best baseline (from the abstract).",
            "detail": {
                "problem_html": """<p>Serving systems batch decoding steps across requests because a single decoding step is memory bound: the whole model is read once per step whether it produces one token or a hundred. Larger batches therefore raise throughput, but each step takes longer, which raises the time per output token (TPOT) for every request in the batch.</p>
<p>Applications sharing a deployment have very different TPOT needs. The paper's three categories are a coding copilot at about 1.2x the model's unbatched per-token latency (around 40 ms, aligned with MLPerf), a chatbot at 50 ms matched to human reading speed, and summarization at 150 ms. vLLM-style continuous batching cannot give the copilot a faster clock than the summarizer, because they share the same forward pass. Operators end up choosing a batch size for the strictest request, leaving throughput on the table, or violating that request's SLO.</p>
<p>Speculative decoding offers a way out that existing systems do not exploit: a small draft model proposes several tokens and the large model verifies them in one pass, so a request can gain more than one token per step. Current speculative serving uses one tree shape for all requests and so cannot differentiate either.</p>""",
                "method_html": """<p><strong>Problem formulation.</strong> Each decoding iteration has a hardware budget B of draft tokens that the target model can verify in roughly constant time (the step is memory bound until the batch is large). AdaServe maximizes the expected number of accepted tokens across the batch subject to two constraints: the total nodes of all draft trees stay within B, and for every request the expected accepted tokens per step is enough to meet its TPOT target given the iteration time.</p>
<p><strong>Speculate.</strong> A draft model runs a beam search of depth d and width w per request, producing a candidate token tree with approximate path probabilities. Depth and width are derived from the current load, so the number of speculative tokens per request tracks the average verification budget available and little speculation is wasted.</p>
<p><strong>SLO-customized selection.</strong> Requests are visited in order of strictest SLO first. Each selects, from its candidate tree, the highest-probability nodes needed so that its expected acceptance meets its TPOT requirement, up to a per-request cap that stops one request from taking the whole budget. <strong>Throughput-optimized selection</strong> then distributes the remaining budget by ranking every leftover candidate node across all requests by path probability, which maximizes total accepted tokens.</p>
<p><strong>Verify.</strong> The target model verifies all selected trees in one tree-attention pass, as in SpecInfer, and each request advances by the length of its longest accepted path. The selection logic runs on the CPU and costs 0.41% and 0.31% of iteration time on the two evaluated models.</p>""",
                "method_diagrams": [
                    {"title": "Speculate, select, verify with a shared token budget", "ascii": """draft model (beam d x w)      selection, budget B            target model
req A (TPOT 40ms) tree ---+  1) strict first: A takes k_A
req B (TPOT 50ms) tree ---+->2) B takes k_B, C takes k_C     -> tree attention
req C (TPOT 150ms) tree --+  3) leftover B - sum(k) goes to     verifies all
                             best-probability nodes anywhere   in one pass
result: A advances ~3 tokens/step, C ~1 token/step, same iteration time"""},
                ],
                "results_html": """<p>Evaluated with Llama3.1-70B (4-way tensor parallel, draft Llama3.2-1B) and Qwen2.5-32B (2-way, draft Qwen2.5-0.5B) on nodes of four NVIDIA A100 80GB GPUs with NVLink. Baselines are vLLM 0.8.4, Sarathi-Serve, and vLLM with speculative decoding at several fixed draft lengths. Workloads mix HumanEval (copilot), Alpaca (chat) and CNN/DailyMail (summarization) with a real arrival trace rescaled to different request rates.</p>
<p>AdaServe reduces SLO violations by <strong>up to 4.3x</strong> and raises goodput by <strong>up to 1.9x</strong> over the best baseline at high request rates. When 60% of requests are urgent it achieves 1.5x higher SLO satisfaction and 64% higher goodput, and in a strict single-SLO setting 1.38x higher goodput than the best baseline, showing that the per-request budget allocation also helps when speculation alone would not.</p>""",
                "results_chart": {"title": "Headline gains over best baseline (abstract)", "unit": "x", "note": "Abstract: up to 1.9x higher goodput and up to 4.3x fewer SLO violations than the best baseline; per-workload curves are in the evaluation figures.",
                                  "bars": [{"label": "Best baseline", "value": 1.0}, {"label": "AdaServe goodput", "value": 1.9}, {"label": "AdaServe SLO-violation reduction", "value": 4.3}]},
                "results_ascii": """uniform batching:  step t ----> every request gets 1 token per step
                   copilot TPOT = step time = too slow at large batch
AdaServe:          step t ----> copilot +3 tokens, chat +2, summary +1
                   same step time, strict requests meet their TPOT""",
                "takeaways_html": """<ul>
<li>Speculative decoding is not only a speedup trick; the size of a request's draft tree is a per-request latency knob inside a shared batch.</li>
<li>Ordering the budget allocation by SLO strictness and then by acceptance probability turns multi-SLO serving into a cheap greedy problem per iteration.</li>
<li>Goodput under heterogeneous SLOs, not raw tokens per second, is the right metric for shared deployments.</li>
<li>Limitation: gains depend on a good draft model and on acceptance rates; workloads where the draft model is poor get little differentiation, and the TPOT model assumes a roughly constant verification step time.</li>
</ul>""",
            },
        },
        {
            "slug": "kunserve",
            "title": "KUNSERVE: Parameter-centric Memory Management for Efficient Memory Overloading Handling in LLM Serving",
            "authors": "Rongxin Cheng et al. (Shanghai Jiao Tong University)",
            "url": "https://arxiv.org/abs/2412.18169",
            "pdf": "https://arxiv.org/pdf/2412.18169",
            "topics": ["LLM serving", "KV cache", "GPU memory"],
            "problem": "When a burst of long requests fills GPU memory with KV cache, serving systems have to queue new requests, swap or recompute caches, or migrate requests to another instance. All of these shuffle KV cache around but free no net memory, so queued requests wait for running ones to finish and tail time-to-first-token spikes by one to two orders of magnitude on real traces.",
            "solution": "Model parameters are replicated on every serving instance and take 34% to 74% of each GPU. Under memory pressure KunServe drops part of the replicated parameters on some GPUs, instantly reclaiming space for KV cache, and runs requests on those GPUs cooperatively with peers that still hold the missing layers, forming pipeline parallelism on the fly, then restores the parameters when the pressure passes.",
            "key_result": "Tail TTFT under memory throttling reduced by up to 72.2x compared with Llumnix, vLLM and InferCept (from the abstract).",
            "detail": {
                "problem_html": """<p>Each in-flight request holds a KV cache that grows with every generated token, and a GPU that is already serving a full batch cannot admit anything else. Workloads such as BurstGPT have bursts where many long requests arrive together; the paper measures serving latency spikes of up to 239x during such bursts because new requests sit in a queue until memory frees up.</p>
<p>Existing remedies all move KV cache rather than create room for it. vLLM preempts a request by swapping its cache to host memory or dropping it for later recomputation, which still shows up to 100x tail-latency increases. InferCept optimizes the swap path but queued requests still wait for running requests to complete (a 92x TTFT spike in the paper's measurements). Llumnix migrates requests to a less loaded instance, but during a burst every instance is loaded, and migrating requests themselves occupy memory, giving 148x P99 TTFT. In each case one set of queued requests simply replaces another.</p>
<p>Meanwhile every instance holds a full copy of the model. For the models studied, parameters occupy 34% to 74% of GPU memory, and that copy is identical across all the replicas serving the same model.</p>""",
                "method_html": """<p><strong>Parameter-centric memory management.</strong> KunServe treats replicated parameters, not KV cache, as the thing to evict. When an instance detects KV-cache throttling, a <strong>drop plan</strong> is generated by a greedy O(N log N) algorithm that groups instances and chooses which layers each GPU in the group drops, under the constraint that at least one complete copy of every layer remains within the group. Dropping is instant and frees tens of gigabytes per GPU.</p>
<p><strong>On-the-fly pipeline parallelism.</strong> A GPU that dropped layers 16 to 31 can no longer run a request alone. Requests on such GPUs switch to pipelined execution: the GPU computes its remaining layers and ships activations to a peer that holds the dropped ones. This reuses standard pipeline-parallel inference, but assembled dynamically among instances that were independent replicas a moment earlier.</p>
<p><strong>Coordinated KV-cache exchange.</strong> KV cache is tied to the layers that produced it, so in-flight requests whose layers moved must have their cache moved too. KunServe transfers the cache in fine-grained chunks and prioritizes the activation traffic of the pipeline, pausing cache transfers during critical pipeline stages so the live requests are not delayed.</p>
<p><strong>Memory remapping and restoration.</strong> Freed parameter memory is remapped into KV-cache regions through CUDA virtual memory APIs (cuMemCreate and cuMemMap), so attention kernels see contiguous cache space without modification. When KV-cache usage falls below half the GPU, parameters are pulled back from peers over the inter-instance network and the GPU returns to independent serving.</p>""",
                "method_diagrams": [
                    {"title": "Throttling: drop replicated layers, pipeline across peers", "ascii": """normal                              under KV-cache pressure
GPU0: [L0..L31 params][KV cache]    GPU0: [L0..L15 ][   KV cache (bigger)   ]
GPU1: [L0..L31 params][KV cache]    GPU1: [L16..L31][   KV cache (bigger)   ]
two full replicas, both full        req on GPU0: L0-15 --act--> GPU1 L16-31
                                    req on GPU1: L16-31 <--act-- GPU0 L0-15
                                    KV chunks exchanged behind activations
                                    usage < 50% -> pull params back, split"""},
                ],
                "results_html": """<p>Evaluated with Qwen-2.5-14B and Qwen-2.5-72B on two clusters: A800 80GB servers with one GPU each, and H800 80GB nodes with 2x8 NVLink GPUs. Baselines are vLLM (default and with pipeline parallelism), InferCept and Llumnix. Workloads are BurstGPT (average 642 input / 262 output tokens), ShareGPT (1,660 / 373) and LongBench (5.9K / 499).</p>
<p>KunServe achieves <strong>12.7x to 72.2x lower P99 TTFT</strong> than the baselines under throttling and 7.2% to 12.8% fewer SLO violations. The cost is in decoding speed during the pipelined phase: P50 TPOT is 15.8% to 22.7% higher in some workloads because of the inter-GPU activation hops. In an extreme burst, KunServe takes 152 s to hit the memory limit, 1.5x longer than vLLM, since the dropped parameters buy that much extra cache.</p>""",
                "results_chart": {"title": "P99 TTFT reduction under throttling (headline)", "unit": "x lower than baseline", "note": "Abstract and evaluation: 12.7x to 72.2x faster P99 TTFT than Llumnix, vLLM and InferCept; shown as the range endpoints.",
                                  "bars": [{"label": "Baselines (vLLM, InferCept, Llumnix)", "value": 1.0}, {"label": "KunServe (smallest gain)", "value": 12.7}, {"label": "KunServe (largest gain)", "value": 72.2}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Replicated model weights are the largest reclaimable resource on a serving GPU; evicting requests instead only reshuffles the problem.</li>
<li>Pipeline parallelism can be assembled dynamically among replicas, not just configured statically at deployment time.</li>
<li>The trade is TTFT for TPOT: tail first-token latency improves by orders of magnitude while decoding slows by tens of percent during the degraded phase.</li>
<li>Limitation: it needs a fast network between instances for activations and KV chunks, and benefits shrink for models whose parameters are a small share of GPU memory.</li>
</ul>""",
            },
        },
        {
            "slug": "fmoe-expert-offloading",
            "title": "Taming Latency-Memory Trade-Off in MoE-Based LLM Serving via Fine-Grained Expert Offloading",
            "authors": "Hanfei Yu et al. (Stevens Institute of Technology, Rice University, University of Waterloo, Rutgers University)",
            "url": "https://arxiv.org/abs/2502.05370",
            "pdf": "https://arxiv.org/pdf/2502.05370",
            "topics": ["LLM serving", "MoE inference", "GPU memory"],
            "problem": "An MoE model activates a few experts per token but all experts must be resident somewhere, so serving either keeps every expert in GPU memory (fast, expensive) or offloads inactive experts to host memory and fetches them on demand (cheap, slow). Existing offloading systems predict which experts to prefetch from coarse request-level activation counts, and modern load-balanced routers make those counts nearly uniform and uninformative.",
            "solution": "Track routing at the finest grain available: the full probability distribution the gate emits for every layer at every decoding iteration, stored as an expert map. New requests are matched to stored maps by semantic similarity of their prompt for the first layers and by the trajectory of gate outputs observed so far for the rest, and the match confidence decides how many experts to prefetch and cache.",
            "key_result": "Inference latency reduced by 47% and expert hit rate improved by 39% over state-of-the-art offloading systems on a six-GPU testbed (from the abstract).",
            "detail": {
                "problem_html": """<p>Mixture-of-experts inference touches only the top-k experts per token per layer, but the experts dominate the parameter count. Keeping them all on the GPU wastes most of the memory most of the time; offloading them to CPU memory and loading on demand puts a PCIe transfer on the critical path of every layer. Systems such as MoE-Infinity, ProMoE, Mixtral-Offloading and DeepSpeed-Inference each sit at a different point on this latency-memory frontier, and the paper shows none is good on both axes.</p>
<p>Prefetching is the standard way to hide the transfer, and it needs a prediction of which experts the next layers will use. Existing systems aggregate activations per request or per sequence into coarse counts. Modern decoder-only MoEs are trained with load-balancing losses that push the gate to spread tokens evenly, so those aggregate counts look almost uniform. The paper measures the entropy of coarse patterns against fine-grained per-iteration patterns and finds the coarse ones far less predictable.</p>
<p>A prefetcher that cannot tell which experts matter either fetches too many (using the memory it was meant to save) or misses, paying the on-demand load anyway.</p>""",
                "method_html": """<p><strong>Expert maps.</strong> FineMoE (the system name in the arXiv version) records, for each decoding iteration of each request, the gate's probability vector over all experts at every layer. This <em>expert map</em> keeps the confidence the router assigned, not just which expert won, and at iteration granularity rather than request granularity. An <strong>expert map store</strong> keeps up to 1K unique maps, deduplicated with a minimum-sphere-covering heuristic, in under 200 MB.</p>
<p><strong>Semantic and trajectory matching.</strong> At the start of a request nothing has been routed yet, so for the first d layers (d is the prefetch distance) the <strong>expert map searcher</strong> embeds the prompt and finds the stored map whose prompt embedding is closest by cosine similarity, on the premise that similar prompts route similarly. From layer d+1 on, the gate outputs already observed in earlier layers form a trajectory that is matched against stored maps, and the matched map's later layers predict what comes next. Search runs asynchronously through a publish-subscribe path so it stays off the critical path; synchronous work adds under 50 ms per iteration.</p>
<p><strong>Similarity-aware prefetching and caching.</strong> The match score controls aggressiveness. A threshold on expert probability is set as 1 minus the score (clipped), so a confident match prefetches only the top experts and saves memory, while a weak match prefetches conservatively to protect latency. The <strong>expert cache</strong> on the GPU uses LFU eviction with similarity-aware thresholds, and the <strong>prefetcher</strong> issues loads d layers ahead of execution.</p>""",
                "method_diagrams": [
                    {"title": "FineMoE prefetch path", "ascii": """request -> prompt embedding --+    expert map store (<=1K maps, <200MB)
                              |    map = {P_layer1 .. P_layerL} per iteration
layers 1..d: semantic search -+--> best map by cosine(prompt)   --+
layers d+1..L: trajectory     |                                   | predicted
  of observed gate outputs ---+--> best map by trajectory match --+ experts
                                                                  v
  CPU memory [all experts] --PCIe prefetch, d layers ahead--> GPU expert cache
                                                        (LFU, threshold =
                                                         1 - match score)"""},
                ],
                "results_html": """<p>Built on HuggingFace Transformers and evaluated on six NVIDIA GeForce RTX 3090 GPUs (24 GB each) with Mixtral-8x7B, Qwen1.5-MoE and Phi-3.5-MoE, on LMSYS-Chat-1M (70/30 split for building and testing the map store) and ShareGPT, against MoE-Infinity, ProMoE, Mixtral-Offloading and DeepSpeed-Inference.</p>
<p>Averaged across models and datasets, FineMoE cuts inference latency by <strong>47%</strong> and raises expert hit rate by <strong>39%</strong>. Against individual baselines the time-per-output-token gains are 53% over MoE-Infinity, 56% over ProMoE and 67% over Mixtral-Offloading, with hit-rate gains of 68%, 37% and 14%. With the GPU expert cache restricted to 6 GB, TPOT drops by 36%, 25%, 16% and 29% against DeepSpeed-Inference, Mixtral-Offloading, ProMoE and MoE-Infinity respectively, showing the system holds up when memory is tight.</p>""",
                "results_chart": {"title": "TPOT reduction versus each baseline (average across models)", "unit": "% lower TPOT", "note": "Evaluation, offline serving: FineMoE lowers time-per-output-token by 53% vs MoE-Infinity, 56% vs ProMoE and 67% vs Mixtral-Offloading; the abstract's 47% is the overall average latency reduction.",
                                  "bars": [{"label": "vs MoE-Infinity", "value": 53}, {"label": "vs ProMoE", "value": 56}, {"label": "vs Mixtral-Offloading", "value": 67}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Router probabilities per iteration carry far more information than per-request activation counts, especially for load-balanced MoEs where the counts look uniform.</li>
<li>Prompt semantics predict early-layer routing; observed routing predicts later layers. Using both lets prefetching start before any token is produced.</li>
<li>Match confidence should set prefetch volume: it is how the system moves along the latency-memory frontier instead of picking one point.</li>
<li>Limitation: the evaluation is on consumer GPUs with HuggingFace Transformers at small batch sizes; at large batches most experts are active anyway and offloading has less to hide.</li>
</ul>""",
            },
        },
        {
            "slug": "laminar",
            "title": "Laminar: A Scalable Asynchronous RL Post-Training Framework",
            "authors": "Guangming Sheng et al. (University of Hong Kong, ByteDance, Chinese University of Hong Kong, Shanghai Jiao Tong University)",
            "url": "https://arxiv.org/abs/2510.12633",
            "pdf": "https://arxiv.org/pdf/2510.12633",
            "topics": ["RL post-training", "LLM training"],
            "problem": "RL post-training alternates generating trajectories with the current policy and training on them. Response lengths for reasoning tasks have an extreme long tail (the 99th percentile can exceed the median by an order of magnitude), so in synchronous frameworks most GPUs idle while a few rollouts finish, with generation taking up to 83.1% of the step. Asynchronous designs so far bound staleness with a global weight broadcast on a fixed schedule, which hides little of the tail and requires a hard-to-tune staleness parameter.",
            "solution": "Decouple trainer and rollouts completely at the trajectory level. The trainer pushes new weights to a tier of CPU relay workers that act as a distributed parameter service, rollouts pull whichever version is latest whenever they like, and a dynamic repack step consolidates the few long-tail trajectories onto a handful of rollouts so the rest can pick up fresh weights and new prompts.",
            "key_result": "Up to 5.48x training throughput speedup over state-of-the-art systems on a 1,024-GPU cluster while also reducing convergence time (from the abstract).",
            "detail": {
                "problem_html": """<p>RL post-training (RLHF, GRPO-style reasoning training) runs a loop: rollout workers generate responses to prompts with the current policy, rewards are computed, and trainer workers update the policy on those trajectories. In synchronous frameworks such as verl, the trainer waits for the whole batch of trajectories, then rollouts wait for the new weights.</p>
<p>Reasoning and coding tasks produce response lengths with an extreme long tail; the paper reports 99th-percentile lengths more than ten times the median. As the short trajectories finish, GPUs fall idle one by one until a few stragglers complete, and generation ends up taking as much as <strong>83.1%</strong> of total step time in reasoning workloads.</p>
<p>Asynchronous frameworks relax the barrier by letting rollouts run k steps ahead, but they still synchronize weights globally on a schedule. One-step staleness cannot hide a tail that is ten steps long; larger k hurts convergence; and the right k depends on the task. Partial-rollout approaches, which interrupt generation at a weight update and resume later, throw away KV cache and recompute it.</p>""",
                "method_html": """<p><strong>Relay workers as a parameter service.</strong> Each rollout machine hosts a CPU-based relay worker; one of them is the master relay. After an optimizer step the trainer pushes its weights to the master relay and immediately resumes training, so broadcast latency never stalls the actor. The master relay distributes the weights to the other relays over a chain-based pipelined RDMA broadcast, in under 1.6 s for a 72B model across 128 nodes. Each rollout then loads the newest version from its local relay over PCIe at any moment it chooses, without a cluster-wide barrier and without GPU memory contention.</p>
<p><strong>Trajectory-level asynchrony.</strong> There is no batch-level synchronization anywhere. A rollout generates trajectories continuously, each at its own pace, and ships finished ones to the trainer's buffer. Staleness is not a configured bound; it is whatever falls out of generation latency. The paper calls this inherent staleness and observes it stays below 3 in typical runs and never above 4 in any experiment, with no tuning parameter.</p>
<p><strong>Dynamic repack.</strong> A rollout engine stuck on a few long trajectories wastes its GPUs. The rollout manager watches KV-cache utilization per engine; when it falls well below peak, the few unfinished trajectories on several source engines are packed onto a small number of destination engines, formulated as bin packing with a best-fit heuristic. Freed sources fetch fresh weights and start new prompts. Repacking takes 0.69 s on average and raises KV-cache utilization by 14.8%.</p>
<p><strong>Fault tolerance.</strong> Because components are decoupled, a failed rollout machine loses nothing durable: partial responses live in a pool and are redirected to healthy engines. A failed relay is removed from the broadcast chain in constant time and the system recovers in about 252 s after a machine failure in the paper's test.</p>""",
                "method_diagrams": [
                    {"title": "Laminar data and weight flow", "ascii": """ +---------+  weights v_t (push, non-blocking) +--------------+
 | trainer |---------------------------------->| master relay | CPU, RDMA
 | (actor) |<-- trajectories (any version) -+  +------+-------+
 +---------+                                |         | pipelined broadcast
                                            |   +-----v-----+    +-----------+
                                            |   | relay m1  | .. | relay m128|
                                            |   +-----+-----+    +-----+-----+
                                            |         | PCIe pull      |
                                +-----------+---+-----v---+  +---------v--+
                                | rollout m1    | rollout  |  | rollout    |
                                | gen, gen, gen | ...      |  | ...        |
                                +---------------+----------+  +------------+
 repack: stragglers from several engines -> one engine; freed engines pull v_t"""},
                ],
                "results_html": """<p>Evaluated with Qwen2.5 7B, 32B and 72B models on a cluster of 128 machines, each with 8 NVIDIA H800-80GB GPUs on 400 GB/s NVLink and 8x400 Gbps between machines (1,024 GPUs). Baselines are synchronous verl, a one-step-staleness asynchronous pipeline, a stream-generation asynchronous design, and AReaL with partial rollouts.</p>
<p>On math reasoning, Laminar's end-to-end throughput averages <strong>2.56x</strong> verl's (up to 5.49x), 1.98x the one-step pipeline (up to 4.09x), 1.93x stream generation (up to 4.06x) and 1.39x AReaL (up to 1.81x). Despite running off-policy, it converges about 1.77x faster than on-policy verl on the 7B model and 1.59x on 32B. Strong scaling efficiency reaches 53.7% on math tasks (up to 68.2% at 32B) against 33.6% for the best baseline. The actor stalls only 0.64 s and 1.40 s per update for the 32B and 72B models while weights are handed to the relay.</p>""",
                "results_chart": {"title": "Average end-to-end throughput on math reasoning, relative to verl", "unit": "x", "note": "Figure 11 (evaluation): Laminar averages 2.56x verl, 1.98x the one-step-staleness pipeline, 1.93x stream generation and 1.39x AReaL; bars show each baseline's implied throughput relative to verl.",
                                  "bars": [{"label": "verl", "value": 1.0}, {"label": "One-step staleness", "value": 1.29}, {"label": "Stream generation", "value": 1.33}, {"label": "AReaL", "value": 1.84}, {"label": "Laminar", "value": 2.56}]},
                "results_ascii": """synchronous: gen [#######     ]  gen [########    ]   # busy, blank = idle
             train      [==]   train      [==]        tail wastes most GPUs
Laminar:     gen [############################...]    rollouts never stop
             train  [==][==][==][==]                  trainer fed continuously""",
                "takeaways_html": """<ul>
<li>The long tail of response lengths, not model size, is what limits RL post-training scale; any barrier per batch turns that tail into idle GPUs.</li>
<li>Putting a CPU relay tier between trainer and rollouts makes weight distribution a background service, so the trainer never waits on a broadcast.</li>
<li>Letting staleness emerge from the system instead of bounding it removed a tuning parameter and still converged faster in wall-clock time.</li>
<li>Repacking stragglers is cheap (under a second) and is what keeps freed engines on fresh weights.</li>
<li>Limitation: the evaluation is on a homogeneous ByteDance cluster with RDMA; the convergence results are for Qwen2.5 models on math and tool-calling tasks, and other RL algorithms may be more sensitive to staleness.</li>
</ul>""",
            },
        },
        {
            "slug": "zeppelin",
            "title": "Zeppelin: Balancing Variable-length Workloads in Data Parallel Large Model Training",
            "authors": "Chang Chen et al. (Peking University, ETH Zurich, Chinese University of Hong Kong, Shanghai AI Laboratory, MIT)",
            "url": "https://arxiv.org/abs/2509.21841",
            "pdf": "https://arxiv.org/pdf/2509.21841",
            "topics": ["LLM training", "collective communication"],
            "problem": "Training batches mix sequences from a few hundred to hundreds of thousands of tokens. Attention cost grows with the square of sequence length while the MLP grows linearly, so a token-balanced split across data-parallel ranks is attention-imbalanced, and splitting every sequence evenly with context parallelism balances compute but floods the slow inter-node links with key-value traffic for the many short sequences that did not need it.",
            "solution": "Treat attention and the linear layers as separate scheduling problems. A sequence partitioner sorts sequences into three zones by their compute-to-communication ratio (local, intra-node ring, inter-node ring), an attention engine runs the three queues on ring groups, a routing layer scatters and gathers inter-node traffic through all the node's NICs, and a remapping layer solved as min-cost flow returns tokens to a balanced layout for the MLPs.",
            "key_result": "An average 2.80x speedup (up to 6.60x) over state-of-the-art variable-length training methods across models, datasets and 16 to 128 GPUs (from the abstract and evaluation).",
            "detail": {
                "problem_html": """<p>Real pretraining and fine-tuning data is variable length, and modern recipes mix long documents (tens or hundreds of thousands of tokens) with short ones in the same batch. In data parallel training each rank gets a share of the batch. Frameworks balance that share by tokens, which balances the linear layers, embeddings and MLPs, whose cost is linear in tokens.</p>
<p>Attention breaks this. Its cost is quadratic in sequence length, so a rank that received one 64K-token sequence does far more attention work than a rank that received sixty-four 1K-token sequences with the same token count. Packing short sequences together (as Qwen and DeepSeek pipelines do) also computes attention across sequence boundaries unless masked, adding waste.</p>
<p>The alternative, context parallelism that splits every sequence evenly across GPUs (Transformer Engine's ring attention, or the all-gather variant used for Llama 3), balances compute and memory but makes every sequence pay key-value exchange over the network. Short sequences have a poor compute-to-communication ratio, so for batches full of them the inter-node links, roughly ten times slower than NVLink, become the bottleneck. Hybrid methods leave GPU-NIC utilization uneven, with some ranks' NICs saturated while others sit idle.</p>""",
                "method_html": """<p><strong>Sequence partitioner.</strong> Zeppelin classifies each sequence by how much attention compute it has per byte of key-value traffic. Short sequences go to a <em>local zone</em> and are computed on a single GPU with no communication. Medium sequences go to an <em>intra-node zone</em>, split across GPUs of one node where NVLink bandwidth hides the exchange. Long sequences go to an <em>inter-node zone</em>, where their heavy attention compute can overlap even inter-node transfers. Two algorithms run in order, inter-node partitioning then intra-node partitioning, adjusting the zone thresholds until every rank's token capacity constraint is met.</p>
<p><strong>Attention engine.</strong> Each ring attention group processes three queues, one per zone. Within a queue, sequences are cut into 2G equal chunks for a group of size G, so that the ring is load balanced regardless of the mix of lengths in the queue, and the causal mask does not leave the last ranks with all the work.</p>
<p><strong>Communication routing layer.</strong> Instead of each GPU pushing its inter-node traffic through the NIC bound to it, inter-node transfers are done in three steps: scatter the payload across the node's GPUs over NVLink, send each slice through a different NIC in parallel, and gather on the destination node. The paper derives the resulting cost in terms of intra- and inter-node bandwidth and shows it exploits the roughly 10x bandwidth gap between the two.</p>
<p><strong>Remapping layer.</strong> Before and after the linear modules, tokens are redistributed so that every rank holds an equal token count for the MLPs, then returned to the attention-optimized placement. Which tokens move where is solved as a minimum-cost flow problem that minimizes the maximum communication any single rank must perform.</p>""",
                "method_diagrams": [
                    {"title": "Three attention zones and the remap around linear layers", "ascii": """batch: [64K seq][16K seq][16K seq][1K x 60 ...]
          |         |        |         |
partitioner:  inter-node    intra-node     local (no comm)
          |              |                 |
        ring over nodes  ring within node  single GPU
        via routing layer (scatter -> all NICs -> gather)
          \\              |                 /
           +---- remap (min-cost flow) ---+   -> token-balanced layout
                     [ MLP / linear layers on every rank, equal tokens ]
           +---- remap back ---------------+   -> next attention layer"""},
                ],
                "results_html": """<p>Evaluated on three clusters: nodes of 8 A800 GPUs (400 GB/s intra-node, 4x200 Gbps inter-node), nodes of 8 H800 GPUs, and nodes of 8 H200 GPUs with 8x400 Gbps networking, at 16 to 128 GPUs. Models are LLaMA 3B, 7B, 13B and 30B plus an 8x550M MoE; datasets are arXiv, GitHub and ProLong64k, with batch token budgets up to 256K. Baselines are Transformer Engine context parallelism (even splitting), the LLaMA 3 all-gather context parallelism, and a FLOP-balanced hybrid data parallel method.</p>
<p>Zeppelin achieves an <strong>average 2.80x speedup</strong> over the best of these, and <strong>up to 6.60x</strong> on specific configurations. Gains hold across model sizes and datasets and grow with cluster size, since the baselines' inter-node communication share rises with scale while Zeppelin keeps short sequences off the network entirely.</p>""",
                "results_chart": {"title": "Training throughput relative to best baseline", "unit": "x", "note": "Abstract: average 2.80x and up to 6.60x speedup over state-of-the-art variable-length training methods (Transformer Engine CP, LLaMA 3 CP, hybrid DP).",
                                  "bars": [{"label": "Best baseline", "value": 1.0}, {"label": "Zeppelin (average)", "value": 2.8}, {"label": "Zeppelin (best case)", "value": 6.6}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Token balance and attention balance are different things; a layout good for MLPs is bad for attention and the two should be remapped between.</li>
<li>Where a sequence runs (one GPU, one node, many nodes) should follow its compute-to-communication ratio, which is set by its length.</li>
<li>Scattering inter-node traffic across all of a node's NICs is a general trick for breaking GPU-NIC affinity bottlenecks.</li>
<li>Limitation: the partitioner and min-cost-flow remap are solved per batch and assume the length distribution is known when the batch is formed; the paper's MoE result is for a small model.</li>
</ul>""",
            },
        },
        {
            "slug": "flashoverlap",
            "title": "Efficient and Adaptable Overlapping for Computation and Communication via Signaling and Reordering",
            "authors": "Ke Hong et al. (Tsinghua University, Peking University, Infinigence-AI, Shanghai Jiao Tong University)",
            "url": "https://arxiv.org/abs/2504.19519",
            "pdf": "https://arxiv.org/pdf/2504.19519",
            "topics": ["collective communication", "GPU kernels"],
            "problem": "Overlapping a GEMM with the collective that consumes its output is done either by chopping the GEMM into chunks and issuing a collective per chunk, which fragments the matrix multiply and only works along one dimension because NCCL needs contiguous buffers, or by fusing communication into the GEMM kernel, which is fast but has to be hand-written for every primitive and cannot use NCCL at all. Neither gets tile-level overlap, interference-free compute and portability at once.",
            "solution": "Leave the GEMM kernel and NCCL unmodified. Tiles finish in waves; an atomic counter per wave group signals when a group is complete, which triggers an ordinary NCCL call on that group's output while the GEMM keeps computing. Because tiles are not contiguous in memory, a reordering fused into the GEMM epilogue writes each wave's tiles to contiguous addresses, and a second reordering fused into the next elementwise kernel restores the layout.",
            "key_result": "Up to 1.65x speedup from overlap at the operator level and 1.05x to 1.13x end to end, outperforming existing overlap approaches in most scenarios (from the abstract and evaluation).",
            "detail": {
                "problem_html": """<p>Tensor-parallel layers in LLM inference, training and diffusion models end with a GEMM whose output immediately feeds an all-reduce, reduce-scatter or all-to-all. Communication and computation use different hardware (copy engines and NICs versus SMs), so in principle the collective on the first part of the output can run while the rest is still being computed. On consumer GPUs connected by PCIe the communication share is large, so the potential gain is too.</p>
<p><strong>Decomposition</strong> (as in PyTorch's async tensor parallelism) splits the GEMM into a few sub-GEMMs along one dimension and issues a collective after each. The split must be 1D because NCCL wants contiguous buffers, and each sub-GEMM is smaller and uses the GPU less efficiently, so the paper notes fragmented computation fails to fill the machine. Finer-grained, tile-wise overlap is impossible because tiles are swizzled across memory.</p>
<p><strong>Fusion</strong> (Flux, CoCoNet and similar) writes communication directly into the GEMM kernel. It achieves fine-grained overlap but requires peer-to-peer memory access, hand optimization per collective primitive and per GPU, and changes to the GEMM tiling that can slow the computation itself. The authors identify three properties no existing approach combines: tile-wise overlap, interference-free computation, and agnosticism to the communication library.</p>""",
                "method_html": """<p><strong>Wave-based signaling.</strong> A GEMM executes its output tiles in waves, one wave being the set of tiles that run concurrently across the SMs; tiles within a wave finish within about 5% of a wave duration of each other. FlashOverlap keeps a small counting table in device memory with one atomic counter per wave group. Each tile's epilogue increments the counter for the group its tile index belongs to; when the counter reaches the group size, a signal is raised and a waiting NCCL call on a separate CUDA stream starts sending that group's output. The GEMM continues with the remaining waves uninterrupted, so there is no interference with computation and NCCL is used as is.</p>
<p><strong>Pre-communication reordering.</strong> NCCL needs each group's data in a contiguous buffer, but tiles of a wave are scattered. The GEMM epilogue is given a remapping so tiles of early waves are written to the front of the output buffer in wave order. For reduce-scatter, tiles are split into sub-tiles aligned with the GPU count so each row lands entirely on its destination GPU; for all-to-all, sub-tokens are routed into per-destination memory pools. The reorder costs 0.07% to 0.68% of GEMM time since it only changes store addresses.</p>
<p><strong>Post-communication reordering.</strong> The consumer of the collective, typically an elementwise kernel such as RMSNorm, is fused with a mapping table that reads the data back in the original logical layout. For reduce-scatter this is a local block-cyclic row permutation. Locality is preserved so memory efficiency is kept; the paper measures 7.46% to 9.63% overhead on the RMSNorm kernel.</p>
<p><strong>Choosing when to signal.</strong> Signaling after every wave would issue many small collectives and under-use bandwidth; signaling once is no overlap. Each wave boundary is a binary choice (send now or accumulate), a space of 2 to the power T minus 1 for T waves. FlashOverlap prunes it (first group of at most two waves, last of at most four) and picks the plan with a latency predictor that adjusts GEMM time per wave and interpolates communication time from profiled bandwidth curves, with 3.41% and 3.44% average error on RTX 4090 and A800, avoiding exhaustive profiling.</p>""",
                "method_diagrams": [
                    {"title": "Signal per wave group, unmodified NCCL on a second stream", "ascii": """compute stream:  GEMM [wave0 wave1 | wave2 wave3 wave4 | wave5 ... ]
                   epilogue: write tile to reordered (contiguous) addr,
                   atomicAdd(counter[g]); counter[g]==|G_g| -> signal g
                                 |                   |
comm stream:                     v                   v
                 wait(sig 0) -> ncclAllReduce(buf[G0]) .. ncclAllReduce(G1)
consumer kernel: RMSNorm reads via mapping table -> original layout restored"""},
                ],
                "results_html": """<p>Evaluated on NVIDIA A800 GPUs paired over NVLink and on RTX 4090 GPUs connected over PCIe across NUMA nodes, for GEMM followed by all-reduce, reduce-scatter and all-to-all, on more than 50 GEMM shapes from real workloads (M x N from 16K to 256K elements on A800 and 4K to 64K on 4090, K from 2K to 32K). Baselines are the non-overlapped sequence, PyTorch Async-TP, a cuBLAS plus NCCL decomposition, and Flux.</p>
<p>On RTX 4090 FlashOverlap reaches <strong>1.02x to 1.65x</strong> over no overlap and 0.98x to 1.46x over decomposition, with the 1.65x maximum on GEMM plus all-reduce. On A800 the NVLink bandwidth leaves less to hide, but the system still captures about 80% of the theoretical overlap speedup in most cases. End to end, LLM inference, LLM training and text-to-video generation speed up by <strong>1.05x to 1.13x</strong>.</p>""",
                "results_chart": {"title": "GEMM + collective speedup on RTX 4090 (range)", "unit": "x vs no overlap", "note": "Evaluation: 1.02x to 1.65x speedup over the non-overlapped baseline on RTX 4090, best case GEMM+AllReduce; the abstract's headline is up to 1.65x.",
                                  "bars": [{"label": "No overlap", "value": 1.0}, {"label": "FlashOverlap (worst shape)", "value": 1.02}, {"label": "FlashOverlap (best shape)", "value": 1.65}]},
                "results_ascii": """sequential:    [======= GEMM =======][==== all-reduce ====]
decomposition: [GEMM/4][GEMM/4][GEMM/4][GEMM/4]   smaller GEMMs run slower
                       [AR/4  ][AR/4  ][AR/4  ][AR/4]
FlashOverlap:  [======= GEMM, untouched =======]
                      [AR g0][AR g1 ][AR g2][AR g3]   starts as waves finish""",
                "takeaways_html": """<ul>
<li>A signal from the GEMM epilogue is enough to drive fine-grained overlap; the communication library does not have to be rewritten or fused in.</li>
<li>Reordering addresses at the store side is almost free and is what makes scattered tiles presentable to a contiguous-buffer collective.</li>
<li>How many waves to batch per signal is a real design space; a cheap latency predictor is good enough to choose.</li>
<li>Limitation: gains are largest where interconnects are slow (PCIe consumer GPUs); on NVLink the communication to hide is small, and the post-reorder adds measurable cost to the consumer kernel.</li>
</ul>""",
            },
        },
        {
            "slug": "lorafusion",
            "title": "LoRAFusion: Efficient LoRA Fine-Tuning for LLMs",
            "authors": "Zhanda Zhu et al. (University of Toronto, Vector Institute, NVIDIA)",
            "url": "https://arxiv.org/abs/2510.00206",
            "pdf": "https://arxiv.org/pdf/2510.00206",
            "topics": ["LLM fine-tuning", "GPU kernels"],
            "problem": "LoRA adds tiny low-rank adapters next to frozen weights, yet fine-tuning with it is slow: the adapter's down-projection and dropout reread and rewrite the full activation tensor, so a LoRA linear layer moves about 2.64x the memory traffic of the plain frozen layer and is bandwidth bound. Systems that train many adapters at once, such as mLoRA, use the same generic kernels and leave GPUs idle when jobs have different sequence lengths.",
            "solution": "Fuse the LoRA path into the frozen GEMM, splitting the graph only at the rank-r intermediate that is cheap to materialize, so the large activation is read once and partial results accumulate in registers; a multi-adapter variant routes each tile to its adapter's matrices. On top, a scheduler pairs long- and short-sequence adapters and packs microbatches with a MILP to shrink pipeline bubbles across concurrent jobs.",
            "key_result": "Up to 1.96x (1.47x on average) end-to-end speedup over Megatron-LM and up to 1.46x (1.29x on average) over mLoRA, with kernel speedups up to 1.39x and 34% to 37% less memory traffic (from the abstract and evaluation).",
            "detail": {
                "problem_html": """<p>Low-rank adaptation freezes the pretrained weight W and learns a product BA of rank r, so that y = xW + s(dropout(x)A)B. The adapters hold a tiny fraction of the parameters, which is why LoRA saves optimizer memory. It does not save compute, and it adds work: the xW GEMM is still computed, plus the two small projections and a dropout over the full activation.</p>
<p>The added operators are the problem. The down-projection xA has a tiny output (rank r columns) but must read the whole activation x, and dropout reads and writes x again. Their arithmetic intensity is far below the GPU's balance point, so they run at memory bandwidth, not at tensor-core speed. The paper measures total global memory traffic of a LoRA linear layer at about <strong>2.64x</strong> that of the frozen layer alone.</p>
<p>Fine-tuning services train many adapters for many users on the same base model. mLoRA batches these jobs through one pipeline but still uses generic LoRA kernels, and because different jobs have different sequence-length distributions, data-parallel replicas finish at different times and pipeline stages wait on each other, so bubbles grow with the number of jobs.</p>""",
                "method_html": """<p><strong>FusedLoRA kernel.</strong> Fully fusing everything into one kernel would make the compute-bound GEMM worse. LoRAFusion instead uses a <em>graph-splitting</em> rule: cut the operator graph at the rank-r intermediate tensors, which are small and cheap to write out, and fuse everything on either side. Dropout and the down-projection xA become one kernel that reads x once. The up-projection (xA)B is fused into the base GEMM xW as an extra accumulation in the same tile, so the compute-bound kernel absorbs the memory-bound work and the output is written once.</p>
<p><strong>FusedMultiLoRA.</strong> For many adapters in one batch, each tile of the input along the M dimension is tagged with an adapter id. The kernel loads that adapter's A and B matrices, scaling and dropout mask for that tile, so one launch serves a batch that mixes jobs, with no padding or per-adapter loop.</p>
<p><strong>Multi-LoRA scheduler.</strong> Jobs are grouped by <em>head-tail pairing</em>: sort adapters by mean token length and pair the shortest with the longest, so the combined microbatches are more uniform. A <em>bubble lemma</em> states the dependency constraint for pipelining: a sample from the next batch of the same adapter cannot be committed before the gradient of the previous one has passed through the S-stage pipeline. Within that constraint, a two-stage bin-packing problem solved as a mixed integer linear program minimizes the number of microbatches while maximizing the smallest bin, which lets more sequences merge and leaves fewer stalls.</p>""",
                "method_diagrams": [
                    {"title": "LoRA linear layer, generic versus fused", "ascii": """generic:  x --read--> dropout --write--> x' --read--> xA (r cols) -> (xA)B -+
          x --read--> xW (GEMM) ------------------------------- add -----+-> y
          large activation x read 3 times, written twice

fused:    x --read once--> [dropout + xA] --> small (M x r) tensor
          x --read once--> [xW tile + (xA)B tile, summed in registers] -> y
          multi-adapter: tile i tagged adapter id -> loads A_id, B_id, scale"""},
                ],
                "results_html": """<p>Evaluated with LLaMA-3.1-8B, Qwen-2.5-32B and LLaMA-3.1-70B on NVIDIA H100 80GB GPUs (also L40S 48GB), with one, two or four GPUs per job and up to 16 GPUs in total, against Megatron-LM with FSDP, Megatron-LM with pipeline parallelism, and mLoRA.</p>
<p>End to end, LoRAFusion is <strong>up to 1.96x</strong> faster than Megatron-LM (1.47x on average) and <strong>up to 1.46x</strong> faster than mLoRA (1.29x on average). The fused kernels alone give up to 1.39x (1.27x on average) and cut memory traffic by 34% to 37%. With four adapters trained together, the scheduler brings pipeline bubbles down from 44.17% of time to 11.09%.</p>""",
                "results_chart": {"title": "End-to-end fine-tuning throughput relative to Megatron-LM", "unit": "x", "note": "Abstract and evaluation: up to 1.96x (1.47x average) over Megatron-LM; up to 1.46x (1.29x average) over mLoRA, implying mLoRA at about 1.14x to 1.34x of Megatron-LM, shown here only through LoRAFusion's own numbers.",
                                  "bars": [{"label": "Megatron-LM", "value": 1.0}, {"label": "LoRAFusion (average)", "value": 1.47}, {"label": "LoRAFusion (best case)", "value": 1.96}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>LoRA is memory-traffic bound, not FLOP bound; reading the activation once is worth more than any reduction in parameters.</li>
<li>Split the graph where tensors are small (the rank-r intermediates) and fuse aggressively on both sides, rather than fusing everything.</li>
<li>Multi-tenant fine-tuning is a scheduling problem: pairing jobs by length and packing microbatches under the pipeline dependency rule cut bubbles fourfold.</li>
<li>Limitation: the MILP and pairing assume jobs with known length distributions and a shared base model; single-job gains come only from the kernels (about 1.27x).</li>
</ul>""",
            },
        },
        {
            "slug": "skywalker",
            "title": "SkyWalker: A Locality-Aware Cross-Region Load Balancer for LLM Inference",
            "authors": "Tian Xia et al. (UC Berkeley, Renmin University of China, Rice University, ICSI)",
            "url": "https://arxiv.org/abs/2505.24095",
            "pdf": "https://arxiv.org/pdf/2505.24095",
            "topics": ["LLM serving", "KV cache", "load balancing"],
            "problem": "Each region's LLM traffic peaks at local daytime, so providers reserve GPUs for every region's peak and most sit idle off-peak; the paper finds provisioning for aggregated global load would cost 40.5% less. Routing requests to other regions is the obvious fix, but a central balancer adds up to 200 ms of cross-region latency and a single point of failure, and sending a conversation's turns to different regions destroys prefix-cache locality.",
            "solution": "Put a load balancer in every region as the first hop; it serves locally when it can and otherwise forwards to a peer balancer, which places the request within its region. Prefix locality is kept either by consistent hashing on user or session id or by regional prefix-tree snapshots of what was sent where, and requests are only pushed to replicas whose pending queue is empty, as learned from 100 ms heartbeats, so unpredictable output lengths cannot pile requests onto a saturated engine.",
            "key_result": "1.12x to 2.06x higher throughput and 1.74x to 6.30x lower latency than existing load balancers on real workloads, with a 25% reduction in total serving cost (from the abstract).",
            "detail": {
                "problem_html": """<p>Providers deploy LLM serving replicas in several regions on reserved instances, which are far cheaper than on-demand. Demand in each region follows the local day, so peaks in the US, Europe and Asia are hours apart. Provisioning each region for its own peak leaves most of the fleet idle most of the time; the paper computes that provisioning for the aggregate global peak instead would cut cost by <strong>40.5%</strong>, and that aggregating across time zones shrinks load variance from 2.88x to 32.64x per region down to 1.29x.</p>
<p>Sending overflow to another region is complicated by latency and state. A single global balancer puts a cross-region round trip, up to 200 ms, in front of every request, against a prefill of a few hundred milliseconds, and it is a bottleneck and single point of failure. Serving engines also cache the KV state of common prefixes (system prompts, earlier turns of a conversation); a request that lands on a replica without its prefix recomputes it. The paper measures that prefix similarity within a user's requests is 2.47x to 7.60x higher than across users, so locality is worth preserving.</p>
<p>Finally, classic balancers push requests blindly by round robin or least load. A replica's true capacity depends on output lengths it cannot know in advance; the maximum number of outstanding requests an engine could hold varied from 20 to 50 on the same dataset, so load counts do not tell the balancer whether a replica is actually full.</p>""",
                "method_html": """<p><strong>Two-layer cross-region traffic handler.</strong> SkyWalker runs a load balancer in each region. A request enters its local balancer, which either places it on a local replica or forwards it to a remote region's balancer; that balancer makes the final placement among its replicas. Routing decisions stay local and cross-region hops happen only for requests that actually leave the region, so there is no global coordinator in the path.</p>
<p><strong>Prefix-aware routing.</strong> Two variants exist. <em>SkyWalker-CH</em> uses a ring hash on a user-provided key such as user or session id; since a user's requests share prefixes, hashing by user is implicit prefix affinity, and virtual nodes whose replica is unavailable are skipped. <em>SkyWalker</em> proper keeps a prefix tree per region as an approximate view of which prefixes live where; when a request is forwarded to a remote region, the local snapshot of that region is updated with the request's prompt. The snapshot is probabilistic rather than exact, but it is enough to steer later requests with the same prefix to the region that already has it.</p>
<p><strong>Selective pushing.</strong> Instead of pushing to the least-loaded replica, balancers push only to replicas with capacity, defined by the <em>pending queue</em>: requests an engine has accepted but not yet admitted to its continuous batch. A non-empty pending queue means the batch is full. Heartbeat probes every 100 ms report pending sizes; if every replica is full the balancer queues the request itself, and among replicas with room, ties are broken by the hash key or by estimated prefix hit rate.</p>
<p><strong>Reservation sizing.</strong> With cross-region handling in place, operators size reservations for expected global demand rather than per-region peaks, which is where the cost saving comes from.</p>""",
                "method_diagrams": [
                    {"title": "Two-layer routing with prefix snapshots and pending-queue probes", "ascii": """region US                           region EU                   region Asia
users -> [LB-US] ----forward----> [LB-EU] -> replica picks     [LB-Asia]
          | prefix tree (local)     | prefix tree + snapshot        |
          | snapshot of EU/Asia     | of what US sent here          |
          v                         v                               v
   replicas r1 r2 r3          replicas r4 r5 r6              replicas r7 r8 r9
   pending queue: 0 2 0       pending: 0 0 1                 pending: 3 0 0
   (heartbeat every 100ms; push only where pending == 0)
tie-break: hash(user/session) for -CH, prefix hit rate for SkyWalker"""},
                ],
                "results_html": """<p>Evaluated with Llama-3.1-8B-Instruct on replicas of one L4 GPU each, across three regions (US, Europe, Asia) with up to 12 replicas, against GKE Gateway's multi-cluster routing, round robin, least load, consistent hashing, and the prefix-aware SGLang router. Traces are Chatbot Arena multi-turn conversations with anonymized user ids, WildChat with geographic metadata, a Tree-of-Thoughts workload on grade-school math with high prefix reuse, and a mixed-tree workload.</p>
<p>SkyWalker delivers <strong>1.12x to 2.06x</strong> higher throughput and <strong>1.74x to 6.30x</strong> lower latency than the baselines; on Chatbot Arena it is 1.43x to 1.62x better than GKE Gateway, and its TTFT lands at 15.87% to 57.63% of baseline values. Prefix hit rate reaches 36.96% to 46.55% against 10.78% to 16.57% for round robin. Cost falls <strong>25%</strong>: nine replicas under SkyWalker match the throughput of twelve region-local replicas. An ablation shows selective pushing by pending queue alone gives 1.27x throughput and 18.47x lower P90 TTFT than blind pushing.</p>""",
                "results_chart": {"title": "Throughput and latency gains over existing load balancers (ranges)", "unit": "x", "note": "Abstract: 1.12x to 2.06x higher throughput and 1.74x to 6.30x lower latency; bars show the endpoints of each range.",
                                  "bars": [{"label": "Baselines", "value": 1.0}, {"label": "Throughput (min)", "value": 1.12}, {"label": "Throughput (max)", "value": 2.06}, {"label": "Latency reduction (min)", "value": 1.74}, {"label": "Latency reduction (max)", "value": 6.3}]},
                "results_ascii": """per-region peaks:  US  __/\\____   EU  ____/\\__   Asia  /\\______
reserve for each:  3 x peak capacity, mostly idle
aggregate load:    ~~~~~~~~ flat (variance 1.29x) -> 9 replicas do what 12 did""",
                "takeaways_html": """<ul>
<li>Time-zone diversity is spare capacity: aggregate demand is far flatter than any region's, so cross-region routing is a cost lever, not just a failover.</li>
<li>Keep the balancer hierarchy regional; forward requests, not routing decisions, across the WAN.</li>
<li>For LLM engines, the pending queue is a better capacity signal than request counts, because output lengths make load unpredictable.</li>
<li>Prefix locality survives cross-region routing if the balancer tracks, even approximately, where each prefix was sent.</li>
<li>Limitation: the evaluation uses an 8B model on single L4 GPUs and three regions; large multi-GPU replicas and more regions would change the ratio of transfer latency to prefill time.</li>
</ul>""",
            },
        },
    ],
}
