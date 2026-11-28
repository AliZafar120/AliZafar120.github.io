CONF = {
    "conf": "mlsys", "year": 2026, "name": "MLSys 2026",
    "full_name": "Ninth Annual Conference on Machine Learning and Systems",
    "dates": "May 18 to 22, 2026, Bellevue, WA",
    "url": "https://proceedings.mlsys.org/paper_files/paper/2026",
    "status": "held",
    "topics": ["GPU kernels", "MoE serving", "long-context training", "KV cache", "collective communication", "LLM serving"],
    "summary_html": """<p>MLSys 2026 was the largest edition yet, with 135 papers in Proceedings volume 8, more than double 2025, and the program reflected a field that had moved past single-GPU inference tricks. Three themes dominated. <strong>Kernels for new hardware</strong>: <strong>FlashAttention-4</strong> re-designed attention for Blackwell, where tensor cores outgrew every other unit; <strong>HipKittens</strong> brought tile-based kernel programming to AMD; <strong>ParallelKittens</strong> and <strong>TokenWeave</strong> treated inter-GPU communication as the next bottleneck to hide inside kernels.</p>
<p><strong>MoE at production scale</strong> was the second theme, now measured honestly: <strong>Demystifying the MoE Serving Tax</strong> found MoEs 2 to 3x slower than FLOP-equivalent dense models, and <strong>CRAFT</strong> showed that expert replication wastes memory unless done per layer. <strong>Long-context training and memory</strong> was the third: <strong>DistCA</strong> disaggregated core attention onto its own scheduling pool, <strong>veScale-FSDP</strong> rebuilt fully sharded data parallelism for block-quantized training and Muon-style optimizers at ten-thousand-GPU scale, and <strong>Kitty</strong> pushed KV cache quantization to 2 bits. Evaluation papers also gained prominence, with UC Berkeley's study of speculative decoding in vLLM questioning prior speedup claims. The program also had an industry track, which included veScale-FSDP and NVIDIA's study of prefill-decode disaggregation with Dynamo.</p>""",
    "papers": [
        {
            "slug": "flashattention-4",
            "title": "FlashAttention-4: Algorithm and Kernel Pipelining Co-Design for Asymmetric Hardware Scaling",
            "authors": "Ted Zadouri et al. (Princeton University, Together AI, Meta, Colfax Research, Georgia Tech)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/ae8b0b5838ba510daff1198474e7b984-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/ae8b0b5838ba510daff1198474e7b984-Paper-Conference.pdf",
            "topics": ["GPU kernels", "attention kernels"],
            "problem": "On Blackwell B200 GPUs tensor-core throughput doubled over Hopper while shared-memory bandwidth and the exponential units scaled slowly or not at all. FlashAttention-3 targeted H100, and the roofline analysis in this paper shows that on Blackwell shared-memory traffic and exponentials exceed matmul time by 25 to 60%.",
            "solution": "Re-pipeline attention around Blackwell's fully asynchronous MMAs, tensor memory and larger tiles; compute part of the exponentials with a polynomial on FMA units and skip unnecessary softmax rescaling; and in the backward pass use tensor memory and the 2-CTA MMA mode to cut shared-memory traffic and atomic adds. Write it all in the Python-embedded CuTe-DSL.",
            "key_result": "Up to 1.3x faster than cuDNN 9.13 and 2.7x faster than Triton on B200 in BF16, reaching 1613 TFLOPs/s (71% utilization), with 20 to 30x faster compile times than C++ templates (from the abstract).",
            "detail": {
                "problem_html": """<p>B200 delivers about 2.25 PFLOPS of dense BF16 tensor-core throughput versus about 1 PFLOPS on H100, but shared memory bandwidth, the MUFU exponential units and the integer and floating-point ALUs did not grow in proportion. In attention, every score passes through an exponential and every tile of K and V passes through shared memory, so these units, not the matmuls, become the bottleneck.</p>
<p>Blackwell also changes the programming model: 256 KB of tensor memory (TMEM) per SM holds MMA accumulators, MMA tiles are 128x128, and tensor-core instructions are fully asynchronous. Hopper's warpgroup MMA code does not carry over, so porting FlashAttention-3 either leaves performance unused or is not possible at all.</p>""",
                "method_html": """<p><strong>New software pipelines.</strong> Forward and backward passes are re-pipelined so that asynchronous MMAs writing to TMEM, the softmax of the previous tile, and memory loads overlap. Larger tiles raise arithmetic intensity. Because the probabilities P pass through tensor memory instead of registers, output rescaling moves to a separate correction warpgroup, off the critical path; the forward kernel uses two softmax warpgroups, one correction warpgroup and one warpgroup driving the tensor cores and TMA.</p>
<p><strong>Exponential bottleneck.</strong> A software 2<sup>x</sup> (Cody-Waite range reduction plus a polynomial for the fractional part) runs on the FMA units in parallel with the hardware MUFU unit, raising total exponential throughput. Conditional softmax rescaling skips the output rescale when the running maximum has not changed enough to matter, removing non-matmul work while keeping results exact.</p>
<p><strong>Backward pass.</strong> More intermediates are kept in TMEM instead of shared memory. With the 2-CTA MMA mode two thread blocks cooperate on one MMA and each stages half of operand B, halving shared-memory traffic; the dQ computation is restructured to halve the number of atomic reductions. A deterministic mode with small overhead supports reproducible training, for example in reinforcement learning.</p>
<p><strong>Scheduling and tooling.</strong> New CTA scheduling and register allocation fit Blackwell's resource limits. The kernels are written entirely in CuTe-DSL embedded in Python, which compiles 20 to 30x faster than C++ template code while keeping low-level control.</p>""",
                "method_diagrams": [
                    {"title": "Bottleneck shift and FA4 remedies (schematic)", "ascii": """H100 -> B200: tensor core MMA 2x faster; MUFU exp and smem bandwidth ~flat
  => per KV tile, exp + smem time exceed MMA time (paper: by 25 to 60%)
FA4 remedies:
  exp   : software 2^x on FMA units in parallel with MUFU, skip rescales
  smem  : more intermediates in TMEM; 2-CTA MMA halves B staging (bwd)
  MMA   : fully async MMAs into TMEM, 128x128 tiles, overlapped
pipeline: [load K,V] -> [async MMA S=QK -> TMEM] -> [softmax] -> [MMA O+=PV]
  warpgroups: 2x softmax, 1x correction (rescale O), 1x MMA + TMA issue"""},
                ],
                "results_html": """<p>Benchmarks run on B200 GPUs in BF16 across head dimensions, sequence lengths and causal and non-causal attention, comparing against cuDNN 9.13 and Triton attention kernels for forward and backward passes.</p>
<p>FlashAttention-4 reaches up to <strong>1613 TFLOPs/s</strong>, about 71% of peak, and is up to <strong>1.3x</strong> faster than cuDNN 9.13 and <strong>2.7x</strong> faster than Triton. Compile time with CuTe-DSL is <strong>20 to 30x</strong> shorter than for equivalent C++ template kernels.</p>""",
                "results_chart": {"title": "Peak attention speedup on B200, BF16 (abstract)", "unit": "x vs baseline", "note": "Abstract: up to 1.3x over cuDNN 9.13 and 2.7x over Triton; each baseline normalized to 1.0.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "FA4 vs cuDNN 9.13", "value": 1.3}, {"label": "FA4 vs Triton", "value": 2.7}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>When tensor cores scale faster than everything else, kernel design has to target the non-matmul units.</li>
<li>Exact algorithms can still trade work between units, such as exponentials on FMA pipes, to rebalance a kernel.</li>
<li>Python-embedded DSLs (CuTe-DSL) can match C++ template performance while compiling far faster.</li>
<li>Limitation: tuned for Blackwell-specific features (TMEM, 2-CTA MMA); other hardware needs a different design, as HipKittens shows for AMD.</li>
</ul>""",
            },
        },
        {
            "slug": "distca",
            "title": "Efficient Long-Context Language Model Training by Core Attention Disaggregation",
            "authors": "Yonghao Zhuang et al. (Carnegie Mellon University, UC San Diego, MBZUAI, StepFun, UC Berkeley)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/423b59ae02381f27862c21d1c41a5603-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/423b59ae02381f27862c21d1c41a5603-Paper-Conference.pdf",
            "topics": ["long-context training", "GPU scheduling"],
            "problem": "Long-context training packs documents of very different lengths into fixed-size chunks. Core attention cost grows quadratically with document length while the rest of the layer grows linearly, so chunks with the same token count have very different compute, creating stragglers across data-parallel and pipeline-parallel groups.",
            "solution": "Split out core attention, the parameter-free softmax(QK^T)V, as stateless token-level tasks and schedule them on a pool of attention servers, rebatching shards so every server gets equal attention work. The rest of the layer stays put with even token counts. DistCA overlaps the extra communication with a ping-pong schedule and runs attention servers in place on the same GPUs.",
            "key_result": "On up to 512 H200 GPUs and 512K context, DistCA removes DP and PP stragglers and improves end-to-end training throughput by up to 1.9x over Megatron-LM and 1.35x over existing load-balancing methods (from the abstract).",
            "detail": {
                "problem_html": """<p>Training for long context mixes many short documents with a few very long ones. Document packing concatenates them into fixed-length chunks with masks that block cross-document attention. The linear layers' cost depends on token count, which packing equalizes, but core attention's cost depends on the square of each document's length, which packing does not.</p>
<p>The result is load imbalance: data-parallel ranks wait for the rank with the longest documents, and pipeline stages stall on the slowest micro-batch. Existing fixes either rebalance documents across ranks at the cost of uneven memory and token counts, or use context parallelism, which adds communication everywhere and still balances poorly at extreme lengths.</p>""",
                "method_html": """<p><strong>Two observations.</strong> Core attention is <em>stateless</em>: it has no trainable parameters and only small transient state, so balancing it is pure compute scheduling. And it is <em>composable</em>: modern attention kernels keep high utilization on fused batches of arbitrary-length token-level shards, so work can be cut and re-glued freely.</p>
<p><strong>CA-tasks and attention servers.</strong> For each layer, DistCA partitions core attention into CA-tasks, each a query shard plus the KV of its context, and dispatches them to attention servers. A workload scheduler decides how to shard each document and where to place shards to equalize attention FLOPs across servers while limiting communication; documents can be split into many shards without communication becoming exposed, according to the paper's analysis for Llama-34B on InfiniBand.</p>
<p><strong>In-place attention servers.</strong> Instead of a dedicated GPU pool, which would leave memory unused since attention has no state, every GPU time-shares between context-independent layers (QKV projection, MLP, which hold the memory) and attention-server work.</p>
<p><strong>Ping-pong overlap.</strong> Two micro-batches alternate: while one computes its context-independent layers, the other's CA-tasks are being sent, computed and returned, so communication is hidden. Under pipeline parallelism, idle pipeline bubbles are filled with CA-tasks from other stages at no memory cost.</p>""",
                "method_diagrams": [
                    {"title": "Core attention disaggregation", "ascii": """GPU0 docs: [A: 64K tokens]        GPU1 docs: [B 8K][C 8K]...[H 8K]
equal tokens -> equal MLP work, but attention ~ len^2 -> GPU0 straggles
DistCA, per layer:
  GPU0, GPU1: QKV proj + MLP on own tokens (stateful, stays local)
          |  ship Q shards + context KV  (CA-tasks)
          v
  attention servers (same GPUs, time-shared): A split into shards,
  rebatched with B..H so each server gets equal attention FLOPs
          |  outputs back to owners
ping-pong: micro-batch 1 computes MLP while micro-batch 2's CA-tasks fly"""},
                ],
                "results_html": """<p>DistCA is evaluated on DGX H200 nodes (8x 140 GB H200 per node) with Llama-8B and Llama-34B configurations, tensor parallel degree 8 and grid-searched pipeline, data and context parallel degrees for baselines. Workloads sample batches from pretraining distributions upsampled with long documents, up to 512K context and 512 GPUs. Baselines are Megatron-LM and existing load-balancing methods.</p>
<p>DistCA achieves near-perfect compute and memory balance and removes DP and PP stragglers. End-to-end throughput improves by up to <strong>1.9x</strong> over Megatron-LM and <strong>1.35x</strong> over existing load-balancing methods, with the extra communication fully hidden.</p>""",
                "results_chart": {"title": "Training throughput (abstract, best case)", "unit": "x vs Megatron-LM", "note": "Abstract: up to 1.9x over Megatron-LM and 1.35x over existing load-balancing methods; middle bar derived as 1.9 / 1.35.",
                                  "bars": [{"label": "Megatron-LM", "value": 1.0}, {"label": "Prior load balancing", "value": 1.41}, {"label": "DistCA", "value": 1.9}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>In long-context training the imbalance lives in one stateless operator; isolate it and balance only that.</li>
<li>Statelessness makes attention cheap to move, the same property DistServe-style disaggregation exploited for inference phases.</li>
<li>Time-sharing GPUs between stateful layers and attention-server work avoids wasting the memory of a dedicated pool.</li>
<li>Limitation: relies on fast interconnects and enough overlap work; very small models or slow networks may expose the shard transfers.</li>
</ul>""",
            },
        },
        {
            "slug": "tokenweave",
            "title": "TokenWeave: Efficient Compute-Communication Overlap for Distributed LLM Inference",
            "authors": "Raja Gond et al. (Microsoft Research India)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/73ba81c7b25134a559c8a9c39ec1a4c3-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/73ba81c7b25134a559c8a9c39ec1a4c3-Paper-Conference.pdf",
            "topics": ["collective communication", "LLM serving", "GPU kernels"],
            "problem": "Tensor-parallel inference spends 9 to 23% of time in all-reduce even on NVLink-connected H100s. Overlap techniques exist, but no major serving system enables them by default: iterations process few tokens, splitting small batches makes kernels slower, and communication kernels occupy many SMs that computation needs.",
            "solution": "Fuse the all-reduce with the following RMSNorm into one kernel built on NVSHARP/Multimem that uses only 2 to 8 SMs, and split each batch into two wave-aware halves so the communication and normalization of one half overlap with the computation of the other. For very small batches, use only the fused kernel.",
            "key_result": "Up to 1.28x lower latency and up to 1.19x higher throughput across models and workloads, and in several settings faster than the same model with all communication removed (from the abstract).",
            "detail": {
                "problem_html": """<p>Each transformer layer under tensor parallelism performs two all-reduces, each followed by an RMSNorm and a residual add. On an 8x H100 DGX running vLLM, communication is 9 to 23% of end-to-end time depending on model and sequence length.</p>
<p>Prior work overlaps communication by decomposing computation, either at tile level (fused GEMM plus collective kernels) or at token level (splitting the batch). These help with large batches but hurt latency-oriented serving, where each iteration handles at most a few thousand tokens: splits create partial GPU waves and extra kernel launches. NCCL-style collectives also use 16 to 20 or more SMs, taking compute away from the overlapped work. RMSNorm, which the paper identifies as overlooked, is replicated on every GPU after the all-reduce even though each GPU could normalize only its shard.</p>""",
                "method_html": """<p><strong>Fused AllReduce-RMSNorm.</strong> An all-reduce can be written as reduce-scatter followed by all-gather. TokenWeave performs the reduce-scatter, applies the residual add and RMSNorm on the local shard only (1/TP of the work), then all-gathers the normalized result, all inside one kernel that minimizes HBM round trips. Using the Multimem / NVSHARP feature on Hopper and Blackwell, reductions happen in the NVLink switch, so the kernel needs only 2 to 8 SMs.</p>
<p><strong>Wave-aware two-way token split.</strong> Each batch, whether prefill, decode or mixed chunked-prefill, is split into two parts chosen so that the total number of GPU waves of the two parts does not exceed that of the unsplit kernel. While split 1 computes its attention and MLP, split 2 runs its fused all-reduce and norm, and vice versa.</p>
<p><strong>Selective enabling.</strong> Below a token threshold, splitting overheads remain, so TokenWeave only uses the fused kernel; above it, full split and overlap is enabled. The method is integrated into vLLM's V1 engine.</p>""",
                "method_diagrams": [
                    {"title": "One layer, baseline versus TokenWeave", "ascii": """baseline (vLLM, TP=8)
  [attn][AllReduce][RMSNorm all tokens][MLP][AllReduce][RMSNorm] ...
TokenWeave: fused kernel = ReduceScatter -> add+RMSNorm on 1/8 -> AllGather
            (Multimem in-switch reduction, 2-8 SMs)
  split 1:  [attn 1][MLP 1 ]       [attn 1'] ...
  split 2:     [fused AR+Norm 2][attn 2][fused AR+Norm 2] ...
  splits sized so total GPU waves <= unsplit kernel"""},
                ],
                "results_html": """<p>Experiments run on an 8x H100 DGX with vLLM (0.8.5, V1 engine) serving Llama-3.3-70B, Qwen2.5-72B and Mixtral-8x22B under prefill-only, decode and mixed chunked-prefill workloads. Baselines are vLLM with a Multimem-optimized all-reduce and a counterfactual vLLM with all communication removed.</p>
<p>TokenWeave improves latency by up to <strong>1.28x</strong> and throughput by up to <strong>1.19x</strong>. On Llama-3.3-70B it gives about 1.2x even at 1K tokens, and at 4K tokens and above it beats the no-communication counterfactual because the fused kernel also makes RMSNorm cheaper.</p>""",
                "results_chart": {"title": "Best-case gains over optimized vLLM (abstract)", "unit": "x", "note": "Abstract: up to 1.28x latency speedup (baseline/ours) and 1.19x throughput (ours/baseline).",
                                  "bars": [{"label": "vLLM-Multimem", "value": 1.0}, {"label": "TokenWeave throughput", "value": 1.19}, {"label": "TokenWeave latency", "value": 1.28}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The cheap-looking operations around communication (residual add, RMSNorm) are worth fusing into it.</li>
<li>In-switch reduction frees SMs, which is what makes overlap affordable for small batches.</li>
<li>Token splits must respect GPU waves, or splitting costs more than it hides.</li>
<li>Limitation: depends on Multimem/NVSHARP-capable NVLink systems; PCIe or inter-node tensor parallelism does not get the SM savings.</li>
</ul>""",
            },
        },
        {
            "slug": "hipkittens",
            "title": "HipKittens: Fast and Furious AMD Kernels",
            "authors": "William Hu et al. (Stanford University, AMD, UC San Diego)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/bc75fa9843a7905bbed9d83895a88f7f-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/bc75fa9843a7905bbed9d83895a88f7f-Paper-Conference.pdf",
            "topics": ["GPU kernels", "compilation for ML"],
            "problem": "AMD MI355X matches or beats NVIDIA B200 on paper, but peak AMD AI kernels are hand-written in assembly by a few experts, and compilers such as Triton and HIPCC fall short. For example, AITER and PyTorch Llama GQA backward reach only 30% and 24% of state-of-the-art performance on MI355X.",
            "solution": "Test whether the tile-based primitives of ThunderKittens generalize to AMD, and rebuild what does not: replace NVIDIA-style producer-consumer wave specialization with 8-wave ping-pong and 4-wave interleave schedules, give programmers explicit register control, and add shared-memory and chiplet-aware swizzling of work across the L2 and last-level caches.",
            "key_result": "HipKittens kernels compete with AMD's hand-optimized assembly for GEMMs and attention, consistently beat compiler baselines, and in some settings (d=64 attention, GQA backward, memory-bound kernels) outperform all baselines by 1.2x to 2.4x (from the abstract).",
            "detail": {
                "problem_html": """<p>Developers on NVIDIA GPUs now have tile-based DSLs (ThunderKittens, CUTLASS CuTe, Triton) that reach peak performance. On AMD CDNA3 (MI325X) and CDNA4 (MI355X), the fastest kernels in the AITER library are assembly, which does not scale to the breadth of AI workloads, and many operations have no fast kernel at all.</p>
<p>The hardware differs in ways that break NVIDIA recipes. AMD allocates registers statically per wave, so producer waves that only move memory still hold registers and shrink the output tile the consumers can compute; on MI355X wave specialization reaches just 80% of peak BF16 GEMM. Compilers restrict register scheduling, and MI355X is built from 8 chiplets, each with a private L2 and a shared last-level cache, so the order in which thread blocks are launched decides cache reuse.</p>""",
                "method_html": """<p><strong>Tiles still work.</strong> HipKittens keeps ThunderKittens' tile data structures and bulk tile operations for registers and shared memory, but re-implements layouts, swizzles and memory instructions for AMD's matrix cores and LDS.</p>
<p><strong>Scheduling patterns.</strong> Two schedules replace wave specialization. <em>8-wave ping-pong</em> places two waves on each SIMD that alternate roles: while one issues bulk memory loads, the other issues bulk matrix instructions, then they swap. <em>4-wave interleave</em> uses one wave per SIMD and finely interleaves memory and compute instructions, trading programmability for a bit more performance.</p>
<p><strong>Programmer-controlled registers.</strong> Because Triton and HIPCC constrain how developers can schedule register allocation and lifetimes, HK gives programmers explicit control over register allocation for tiles.</p>
<p><strong>Chiplet-aware grid scheduling.</strong> Work assignment to thread blocks models both cache levels: a naive row-major order gives a 36% L2 hit rate for BF16 GEMM; optimizing only for L2 hurts the last-level cache; HK's algorithm balances both and improves performance by 19% over row-major in the paper's example.</p>""",
                "method_diagrams": [
                    {"title": "8-wave ping-pong on one SIMD", "ascii": """          step 1            step 2            step 3
wave A:  [bulk MMA tile]   [bulk load tile]  [bulk MMA tile]
wave B:  [bulk load tile]  [bulk MMA tile]   [bulk load tile]
-> matrix cores and memory both busy; no register-hungry producer waves
grid order across chiplets:
  chiplet 0..7 each own an L2;  all share LLC
  schedule tiles so neighbors share L2 AND chiplets share LLC lines"""},
                ],
                "results_html": """<p>Evaluated on AMD MI325X (CDNA3) and MI355X (CDNA4) against AMD's assembly-tuned kernels (AITER, Composable Kernel) and compiler baselines (PyTorch, Triton), for BF16 and FP8 GEMM, GQA and MHA attention forward and backward, RoPE and LayerNorm.</p>
<p>On the most heavily optimized workloads (GEMM, attention forward) HK competes with or beats AMD's hand-written assembly, and it outperforms compiler baselines throughout. Where assembly kernels are missing or weak, such as head dimension 64 attention, GQA backward and memory-bound kernels, HK is <strong>1.2x to 2.4x</strong> faster than all available baselines. The kernels are in production in AMD's AITER library.</p>""",
                "results_chart": {"title": "Best gains where assembly is missing (abstract)", "unit": "x vs best baseline", "note": "Abstract: 1.2x to 2.4x over all baselines for d=64 attention, GQA backward and memory-bound kernels.",
                                  "bars": [{"label": "Best AMD baseline", "value": 1.0}, {"label": "HK (low end)", "value": 1.2}, {"label": "HK (high end)", "value": 2.4}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Tile abstractions are portable across vendors; the schedules that instantiate them are not.</li>
<li>Static register allocation makes producer-consumer specialization costly on AMD; ping-pong between symmetric waves works better.</li>
<li>With chiplet GPUs, thread-block ordering is a first-class optimization because it determines reuse in two cache levels.</li>
<li>Limitation: programmer-controlled registers and per-architecture schedules keep kernels expert-written, if far easier than assembly.</li>
</ul>""",
            },
        },
        {
            "slug": "parallelkittens",
            "title": "ParallelKittens: Systematic and Practical Simplification of Multi-GPU AI Kernels",
            "authors": "Stuart H. Sul et al. (Stanford University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/ff997469ac66cf893c4183efeb22212a-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/ff997469ac66cf893c4183efeb22212a-Paper-Conference.pdf",
            "topics": ["collective communication", "GPU kernels"],
            "problem": "From A100 to B200, BF16 tensor throughput grew 7.2x and HBM bandwidth 5.1x, but NVLink only 3x and inter-node links 2x, so communication can exceed half of LLM execution time. Existing overlap solutions are bespoke per operator, depend on complex low-level stacks, or are compiler-based and sometimes slower than not overlapping at all.",
            "solution": "Derive a few general principles for multi-GPU kernels (pick the right transfer mechanism, pick inter-SM or intra-SM overlap, minimize design overheads) and encode them in a minimal extension of ThunderKittens with eight core primitives and a single program template, so overlapped kernels take under 50 lines of device code.",
            "key_result": "Up to 2.33x speedup for data- and tensor-parallel workloads, 4.08x for sequence-parallel and 1.22x for expert-parallel workloads, validated on Hopper and Blackwell (from the abstract).",
            "detail": {
                "problem_html": """<p>Overlapping communication with GEMM, attention or MoE computation is the standard fix for communication-bound workloads, implemented in libraries such as Flux, CUTLASS-based kernels, Triton-Distributed and NVSHMEM-based systems. Each covers specific operators and usually one transfer mechanism.</p>
<p>The paper's measurements show why one mechanism is not enough. Copy engines reach the highest efficiency (81% of peak) but only for messages of hundreds of megabytes. TMA reaches 74% with 2 KB messages and needs about 15 SMs. Register-level loads and stores work at 128-byte granularity but need about 76 SMs to saturate NVLink, though they are the only option supporting in-network reduction. Systems that hard-wire the copy engine for all-gather GEMM, for instance, end up slower than the non-overlapped baseline for small matrices.</p>""",
                "method_html": """<p><strong>Principle 1: transfer mechanism.</strong> Choose among copy engine, TMA and register-level instructions by message size, need for in-network reduction, and how many SMs can be spared.</p>
<p><strong>Principle 2: scheduling.</strong> Intra-SM overlap (the same thread block computes and communicates) is best when compute and communication granularity align; it beats inter-SM overlap by 1.2x for GEMM reduce-scatter. Inter-SM overlap (dedicated communication SMs) enables patterns such as in-network reduction, giving 3.62x for GEMM all-reduce in the paper's example.</p>
<p><strong>Principle 3: design overheads.</strong> Synchronization, buffer management and setup costs must be kept off the critical path.</p>
<p><strong>Primitives and template.</strong> PK adds eight core primitives on top of ThunderKittens' tiles. The central data structure is the Parallel Global Layout (PGL), identically shaped memory regions allocated on every device, over which PK offers asynchronous point-to-point transfers, broadcasts, in-fabric multicast and reductions, and simple signal-and-wait synchronization. A unified program template expresses both inter-SM and intra-SM overlap and can search the best split of SMs between communication and compute at runtime, while hiding inter-process communication and virtual memory exchange. Overlapped kernels for fused parallel GEMMs, distributed attention variants and MoE layers take fewer than 50 lines of device code.</p>""",
                "method_diagrams": [
                    {"title": "Choosing how to overlap", "ascii": """message size / needs        mechanism          SMs used
  huge (>= 256 MB)       ->  copy engine        0 SMs, 81% of peak
  small tiles (KB)       ->  TMA                ~15 SMs, 74%
  in-network reduction   ->  register ld/st     ~76 SMs to saturate
schedule:
  intra-SM: block computes tile t, then sends tile t   (aligned granularity)
  inter-SM: blocks 0..k compute | blocks k..n communicate (+ NVLS reduce)
PK: Parallel Global Layout + P2P / multicast / reduce + signal/wait"""},
                ],
                "results_html": """<p>PK is validated on Hopper (H100) and Blackwell (B200) nodes against non-overlapped baselines and hand-tuned or compiler-generated overlap systems (Flux, CUTLASS distributed GEMMs, Triton-Distributed and others), for data-, tensor-, sequence- and expert-parallel operators.</p>
<p>Compared with the strongest baselines, PK reaches up to <strong>2.33x</strong> higher throughput on data- and tensor-parallel workloads, <strong>4.08x</strong> on sequence-parallel (distributed attention) workloads and <strong>1.22x</strong> on expert-parallel workloads, cutting non-overlapped communication time to 1%, 9% and 15% respectively.</p>""",
                "results_chart": {"title": "Best speedups by parallelism type (abstract)", "unit": "x", "note": "Abstract: up to 2.33x (DP/TP), 4.08x (SP), 1.22x (EP).",
                                  "bars": [{"label": "Expert parallel", "value": 1.22}, {"label": "Data/tensor parallel", "value": 2.33}, {"label": "Sequence parallel", "value": 4.08}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>No single transfer mechanism is best; the choice depends on message size, reduction needs and spare SMs.</li>
<li>A small set of principles plus a template replaces per-operator overlap libraries.</li>
<li>Communication-compute overlap belongs inside kernels, a theme shared with COMET (2025) and TokenWeave (same venue).</li>
<li>Limitation: scoped to NVLink-connected NVIDIA GPUs within a node or NVL domain; multi-node InfiniBand patterns are less covered.</li>
</ul>""",
            },
        },
        {
            "slug": "kitty-kv",
            "title": "Kitty: Accurate and Efficient 2-bit KV Cache Quantization with Dynamic Channel-wise Precision Boost",
            "authors": "Haojun Xia et al. (University of Sydney, Together AI, University of Illinois Urbana-Champaign, Microsoft)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/e4d8d1b5120be349d3fff8878650cf45-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/e4d8d1b5120be349d3fff8878650cf45-Paper-Conference.pdf",
            "topics": ["KV cache", "quantization"],
            "problem": "The KV cache is the main memory bottleneck for long-context and reasoning workloads. 4-bit KV quantization (for example KIVI) preserves accuracy, but 2-bit noticeably degrades it, especially on long-context reasoning, and mixed precision is hard to support without hurting memory efficiency or attention speed.",
            "solution": "Rank Key-cache channels by quantization sensitivity and keep a small, dynamically chosen fraction at 4 bits while the rest go to 2 bits. On the system side, split each mixed-precision Key page into two tensors with a uniform 2-bit format, so a page-centric layout and Triton dequantization kernels handle the boosted channels without irregular memory access.",
            "key_result": "Nearly 8x smaller KV cache with negligible accuracy loss across seven tasks on Qwen3 and LLaMA3, enabling up to 8x larger batches and 2.1x to 4.1x higher throughput under the same memory budget (from the abstract).",
            "detail": {
                "problem_html": """<p>For long contexts and reasoning traces the KV cache, not the weights, dominates GPU memory, and on data-center GPUs with 80 to 192 GB of HBM it limits batch size. Quantizing KV to low bits is the direct lever. The paper reproduces that KIVI at 4 bits keeps accuracy, while 2-bit KIVI substantially degrades reasoning models across downstream tasks.</p>
<p>The authors observe that quantization error in Keys is concentrated in a few channels: a small fraction of channels consistently produce large attention-score errors under 2-bit quantization, while the rest tolerate it. Exploiting this needs mixed precision inside a page, which breaks the regular layout that paged attention kernels rely on.</p>""",
                "method_html": """<p><strong>Dynamic Channel-wise Precision Boost.</strong> Keys are quantized per channel. Channels are ranked by sensitivity and only the top fraction is boosted to INT4; the rest are INT2. Unlike token-wise schemes that keep important tokens at high precision, this keeps important channels. Values are quantized per token. A few sink tokens (32) and a recent local window (128 tokens) stay in FP16, with group size 128.</p>
<p><strong>Uniform 2-bit decomposition.</strong> Each mixed-precision Key page is decomposed into two tensors that both use a unified 2-bit format, so storage stays regular and dequantization follows one code path regardless of how many channels are boosted.</p>
<p><strong>Page-centric layout and kernels.</strong> The KV layout is organized around pages with their quantization metadata, and Triton-compatible page dequantization kernels feed the attention computation.</p>
<p><strong>Runtime pipeline.</strong> On-the-fly quantization of new tokens is batched and amortized so the runtime overhead stays negligible relative to the memory savings.</p>""",
                "method_diagrams": [
                    {"title": "Kitty KV layout per head", "ascii": """tokens:   [sink 32: FP16][ quantized body .............. ][recent 128: FP16]
Keys (per channel):  ch0 ch1 ch2 ... ch127
                     2b  4b  2b  ...  2b     <- top sensitive channels boosted
  page stored as two 2-bit tensors (uniform format) + scales/zeros
Values (per token):  2-bit, group 128
attention: Triton page dequant -> FP16 tiles -> attention kernel"""},
                ],
                "results_html": """<p>Accuracy is evaluated on seven tasks (including long-context reasoning such as AIME with up to 32K generated tokens) for Qwen3 and LLaMA3 families, with 8B models on A100 and larger models on H100 GPUs, comparing against FP16, KIVI at 2 and 4 bits, and mixed KIVI variants (2-bit Keys with 4-bit Values and the reverse), which show Key precision matters most. Throughput is measured under a fixed GPU memory budget.</p>
<p>Kitty reduces KV memory by nearly <strong>8x</strong> with negligible accuracy loss, approaching 2-bit memory while matching 4-bit accuracy. Under the same memory budget this allows up to <strong>8x</strong> larger batches and <strong>2.1x to 4.1x</strong> higher throughput.</p>""",
                "results_chart": {"title": "Throughput under the same memory budget (abstract)", "unit": "x", "note": "Abstract: 2.1x to 4.1x higher throughput; baseline is the unquantized KV cache.",
                                  "bars": [{"label": "FP16 KV", "value": 1.0}, {"label": "Kitty (low end)", "value": 2.1}, {"label": "Kitty (high end)", "value": 4.1}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>KV quantization error is concentrated in a few Key channels; boosting only those closes most of the 2-bit gap.</li>
<li>Mixed precision is affordable if the storage format stays uniform; decomposition into equal-width tensors achieves that.</li>
<li>Reasoning models with long outputs are the hardest test for KV compression and should be part of any evaluation.</li>
<li>Limitation: FP16 sink and local windows and per-channel metadata cap compression slightly below the ideal 8x.</li>
</ul>""",
            },
        },
        {
            "slug": "vescale-fsdp",
            "title": "veScale-FSDP: Flexible and High-Performance FSDP at Scale",
            "authors": "Zezhou Wang et al. (ByteDance Seed, University of Washington)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/d5cd70b708f726737e2ebace18c3f71b-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/d5cd70b708f726737e2ebace18c3f71b-Paper-Conference.pdf",
            "topics": ["LLM training", "collective communication"],
            "problem": "FSDP (ZeRO) shards parameters element-wise or row-wise, which cuts through the blocks that block-wise quantized training (as in DeepSeek-V3) and non-element-wise optimizers such as Shampoo and Muon need intact. Existing implementations also pay tensor copies, padding or unaligned buffers that slow collectives at tens of thousands of GPUs.",
            "solution": "Introduce RaggedShard, a DTensor placement that shards at arbitrary, block-aligned granularity with uneven sizes per rank, and a structure-aware planning algorithm that lays tensors out in communication buffers so shards stay block-intact with little padding. This enables zero-copy all-gather and reduce-scatter.",
            "key_result": "5 to 66% higher throughput and 16 to 30% lower memory than existing FSDP systems, with native block-wise quantization and non-element-wise optimizers, scaling to tens of thousands of GPUs (from the abstract).",
            "detail": {
                "problem_html": """<p>FSDP is the default way to shard model and optimizer states across data-parallel ranks because it barely touches model code. Its sharding boundary is the problem: DeepSpeed ZeRO and FSDP1 flatten parameters and cut element-wise; FSDP2 and Megatron-FSDP cut by rows. Block-wise FP8 quantization needs each 128x128 block on one rank to compute its scale; Shampoo and Muon need whole matrices or blocks for their matrix operations.</p>
<p>Performance problems compound at scale. The paper cites fragmented all-gathers in ZeRO, slow reduce-scatter and memory overhead in FSDP1, tensor copy overhead in FSDP2, extra padding in Megatron-FSDP's zero-copy design, and slow collectives from unaligned buffers in FSDP1 and FSDP2.</p>""",
                "method_html": """<p><strong>RaggedShard.</strong> A new DTensor placement in which each rank holds a contiguous run of elements whose boundaries fall on multiples of a user-defined granularity (for example a quantization block), so shards can be uneven across ranks. It composes with other placements: tensor and expert parallelism (Shard on a dimension) are applied before FSDP, with a strided variant for Shard(0) and an LCM-based granularity for other dimensions so the ragged cut never splits them.</p>
<p><strong>Structure-aware planning.</strong> Given all parameters of a module and their block constraints, a planning algorithm arranges them in the flat communication buffer and chooses per-rank boundaries to keep blocks intact, balance shard sizes and minimize padding.</p>
<p><strong>Zero-copy collectives.</strong> Because shards are laid out exactly as the buffer needs, all-gather and reduce-scatter operate directly on parameter and gradient storage without staging copies, using aligned buffers.</p>
<p><strong>Ecosystem.</strong> The fully_shard API is kept PyTorch-native, and RaggedShard reuses DTensor-based distributed checkpointing for fault recovery.</p>""",
                "method_diagrams": [
                    {"title": "Row-wise versus RaggedShard on 3 ranks", "ascii": """weight with 128x128 quant blocks:  [B0][B1][B2][B3][B4][B5][B6]
row/element-wise even split:
  rank0 [B0][B1][B2|   rank1 |B2][B3][B4|   rank2 |B4][B5][B6]
                  ^ block cut: scale and Muon/Shampoo math break
RaggedShard (granularity = block, uneven sizes allowed):
  rank0 [B0][B1][B2]   rank1 [B3][B4]       rank2 [B5][B6]
planner packs all params into one aligned buffer -> zero-copy AG / RS"""},
                ],
                "results_html": """<p>End-to-end comparisons with existing FSDP systems (the paper discusses DeepSpeed ZeRO, PyTorch FSDP1 and FSDP2, and Megatron-FSDP) use Llama-3-70B, GPT-OSS-120B and an internal MoE model on 1024 GPUs under weak scaling, with AdamW by default and SGD where baselines would otherwise run out of memory. Additional experiments cover block-wise quantized training, non-element-wise optimizers, and scaling to tens of thousands of GPUs.</p>
<p>Across configurations veScale-FSDP delivers <strong>5 to 66%</strong> higher throughput and <strong>16 to 30%</strong> lower memory use than existing FSDP systems while supporting structure-aware training natively.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>New training methods (block quantization, matrix optimizers) put constraints on how state is sharded; sharding formats must express them.</li>
<li>Allowing uneven shards is the simplest way to keep blocks intact without padding.</li>
<li>Zero-copy communication requires the buffer layout to be planned, not left to flattening.</li>
<li>Limitation: an industry-track paper; most results come from ByteDance's internal models and clusters, which are hard to reproduce externally.</li>
</ul>""",
            },
        },
        {
            "slug": "craft-moe",
            "title": "CRAFT: Fine-Grained Cost-Aware Expert Replication For Efficient Mixture-of-Experts Serving",
            "authors": "Adrian Zhao et al. (Amazon, University of Toronto)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/3a7f9e485845dac27423375c934cb4db-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/3a7f9e485845dac27423375c934cb4db-Paper-Conference.pdf",
            "topics": ["MoE serving", "LLM serving"],
            "problem": "Expert parallelism suffers token-level load imbalance because a few experts are hot. Replicating hot experts (as in DeepSeek's EPLB) fixes it, but existing schemes replicate uniformly across layers and over-replicate: many replicas add little balance while consuming GPU memory that could hold KV cache.",
            "solution": "Estimate, for each layer, how much balance each additional replica buys, using expert-load statistics, then use dynamic programming to allocate a memory budget of replicas to the layers that benefit most, and place experts so per-device load and traffic are even. No training or model changes are needed.",
            "key_result": "1.14x higher end-to-end serving throughput on average (up to 1.2x) than existing replication techniques on models from hundreds of billions to a trillion parameters (from the abstract).",
            "detail": {
                "problem_html": """<p>In large MoE models (DeepSeek-R1 with 256 experts, Kimi-K2 with 384) routing is skewed: a few experts receive much more traffic. With experts partitioned across GPUs, the GPU holding hot experts becomes the straggler for every MoE layer, and all-to-all traffic is uneven.</p>
<p>Expert placement alone cannot fix layers where a few experts dominate, so serving frameworks replicate hot experts. EPLB, for example, is configured with 60 replicas per GPU for Kimi-K2 (at least one per layer per GPU). The paper shows that balance gains saturate quickly in many layers while replicas keep consuming memory, reducing KV cache capacity and therefore throughput.</p>""",
                "method_html": """<p><strong>Per-layer replication benefit.</strong> CRAFT collects expert load distributions per layer and estimates the balancedness (average load divided by max load) that each number of replicas would achieve. Layers with highly concentrated load gain a lot from a few replicas; already-balanced layers gain almost nothing.</p>
<p><strong>Budgeted allocation.</strong> Given a memory budget, set manually or chosen automatically for the best replication efficiency, a dynamic program assigns a replica count to each layer to maximize total balancedness gain.</p>
<p><strong>Placement.</strong> CRAFT reserves memory for the chosen replicas and assigns experts and replicas evenly across devices so expected tokens per device and dispatch traffic are balanced. It integrates into existing serving frameworks; the paper implements it in SGLang.</p>""",
                "method_diagrams": [
                    {"title": "Uniform versus cost-aware replication", "ascii": """layer:        L1    L2    L3    L4    L5    ...   (load skew varies)
skew:         high  low   high  low   med
EPLB-style:   R=4   R=4   R=4   R=4   R=4   -> memory spent everywhere
CRAFT:        R=9   R=1   R=7   R=1   R=2   -> same or less memory,
              ^ DP over per-layer balancedness gain curves
memory saved -> more KV cache -> larger batches -> higher throughput"""},
                ],
                "results_html": """<p>Experiments use clusters of AWS p4de.24xlarge instances (8x A100 80GB with NVLink, EFA between nodes), serving DeepSeek-R1-671B and Kimi-K2-1000B in bfloat16 with top-8 routing in SGLang, on workloads drawn from FinePDFs (German and Japanese/Chinese splits), Lambada and the RedPajama arXiv split, with 4096-token inputs and 256-token outputs.</p>
<p>CRAFT improves end-to-end throughput by <strong>1.14x</strong> on average and up to <strong>1.2x</strong> over EPLB on an 8-node cluster. On Kimi-K2 over 64 GPUs, CRAFT with the optimal replica count reaches 1.17x the throughput of EPLB while using far fewer replicas.</p>""",
                "results_chart": {"title": "Serving throughput vs EPLB (abstract)", "unit": "x", "note": "Abstract and Section 1: 1.14x average, up to 1.2x.",
                                  "bars": [{"label": "EPLB", "value": 1.0}, {"label": "CRAFT (avg)", "value": 1.14}, {"label": "CRAFT (max)", "value": 1.2}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Expert replication has strongly diminishing returns that differ per layer; spend replicas where skew is.</li>
<li>Replica memory competes with KV cache, so over-replication lowers throughput even when balance improves.</li>
<li>Works with any MoE model without retraining, since it only uses observed routing statistics.</li>
<li>Limitation: plans from historical load distributions; sudden workload shifts need re-profiling and re-placement.</li>
</ul>""",
            },
        },
        {
            "slug": "moe-serving-tax",
            "title": "Demystifying the Mixture of Experts Serving Tax",
            "authors": "Pratyush Patel et al. (University of Washington, Meta)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/42a452cbafa9dd64e9ba4aa95cc1ef21-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/42a452cbafa9dd64e9ba4aa95cc1ef21-Paper-Conference.pdf",
            "topics": ["MoE serving", "LLM serving"],
            "problem": "MoEs promise the quality of a big model at the cost of a small dense model that activates the same parameters per token, but in practice providers charge 2.5 to 10x more for MoE tokens than for FLOP-equivalent dense models. Where the overhead comes from, and how it depends on phase and parallelism, had not been measured systematically.",
            "solution": "Measure the MoE tax end to end against FLOP-equivalent dense baselines across models, prefill and decode, and TP, DP and EP configurations, then decompose it with microbenchmarks into separable components and model token distribution effects with a balls-bins-buckets framework.",
            "key_result": "MoE models perform 2 to 3x worse than FLOP-equivalent dense models; prefill and decode pay very different taxes, and load imbalance that hurts prefill can help decode by activating fewer experts (from the abstract).",
            "detail": {
                "problem_html": """<p>FLOP counts suggest an MoE that activates 32 to 37B parameters per token should cost like a 32 to 37B dense model. Public token pricing (Figure 1 of the paper, from DeepInfra) shows MoE inference priced 2.5 to 10x higher than dense models with the same active parameters.</p>
<p>The gap comes from system effects that FLOPs miss: splitting a batch across experts lowers weight reuse, expert parallelism adds all-to-all dispatch and combine, routing adds ancillary kernels, and the token distribution across experts creates padding, stragglers and uneven traffic. These effects depend on inference phase, parallelism and architecture, so a single overhead number is misleading.</p>""",
                "method_html": """<p><strong>FLOP-equivalent baselines.</strong> Each MoE is compared with a dense model of the same active parameters (DenseFA) under the same parallelism and hardware, using vLLM with tuned kernels (Triton FusedMoE for Mixtral and Qwen, DeepGEMM and DeepEP for DeepSeek-V3) and CUDA graphs.</p>
<p><strong>Tax sources.</strong> Baseline overheads under balanced routing are lower arithmetic intensity of grouped GEMMs from batch subdivision, all-to-all communication under EP, and ancillary routing and alignment kernels. Token distribution effects are expert activation (how many experts a batch touches), workload imbalance (straggler GPUs under EP), padding to kernel block sizes (TP and EP), and uneven communication volume.</p>
<p><strong>Phase dichotomy.</strong> Prefill is limited by arithmetic intensity loss and distribution effects; EP adds a straggler tax that is worse for models with few experts, while fine-grained experts pay more padding. Decode is dominated by <em>weight amplification</em>: small batches touch many experts and must load their weights, so an MoE decodes almost like a dense model with its full parameter count.</p>
<p><strong>Balls-bins-buckets model.</strong> Tokens (balls) are routed to experts (bins) grouped on devices (buckets); the framework analyzes fine-grained experts and data-parallel attention, and the paper closes with techniques to reduce each tax component and their trade-offs.</p>""",
                "method_diagrams": [
                    {"title": "Where the MoE tax comes from", "ascii": """               dense (same active params)      MoE
prefill:  one big GEMM, high reuse     -> many small GroupGEMMs (low reuse)
                                          + padding + EP stragglers + A2A
decode:   load active weights          -> load weights of EVERY expert hit
          (small batch, memory bound)     by the batch: weight amplification
skewed routing: prefill  -> worse (stragglers)
                decode   -> better (fewer distinct experts loaded)"""},
                ],
                "results_html": """<p>Measurements cover Mixtral, Qwen MoE models and DeepSeek-V3, with Mixtral and Qwen on an 8x A100 server and DeepSeek-V3 on 8x B200, both NVLink-connected, using vLLM under TP and EP.</p>
<p>Across models MoEs are <strong>2 to 3x</strong> slower than their FLOP-equivalent dense counterparts. The decomposition shows prefill and decode taxes have different dominant sources, and a counterintuitive result: skewed routing, harmful for prefill, can improve decode because fewer distinct experts must be loaded, which saves more than the imbalance costs.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Active-parameter FLOPs underestimate MoE serving cost by 2 to 3x; system overheads are the difference.</li>
<li>Optimize prefill and decode separately: one is limited by GEMM efficiency and stragglers, the other by weight loading.</li>
<li>Load balancing is not always good; in decode, concentration can help.</li>
<li>Complements CRAFT (same venue), which attacks the imbalance part of the tax with replication.</li>
<li>Limitation: measured on vLLM kernels and specific GPUs; tax magnitudes shift as kernels like DeepEP improve.</li>
</ul>""",
            },
        },
        {
            "slug": "specdecode-study",
            "title": "Speculative Decoding: Performance or Illusion?",
            "authors": "Xiaoxuan Liu et al. (UC Berkeley)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2026/hash/554e056fe2b6d9fd27ffcd3367ae1267-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2026/file/554e056fe2b6d9fd27ffcd3367ae1267-Paper-Conference.pdf",
            "topics": ["LLM serving", "speculative decoding"],
            "problem": "Speculative decoding is widely used, yet most evaluations use research prototypes and batch size 1, which says little about production serving. Practitioners had no systematic guidance on which variant (draft model, n-gram, EAGLE, multi-token prediction) to use for which model and workload.",
            "solution": "Benchmark multiple speculative decoding variants inside vLLM, a production engine, across workloads, model scales and batch sizes; break execution into propose, verify and overhead stages; analyze acceptance behavior by position, request and dataset; and derive a theoretical upper bound on speedup to compare against measurements.",
            "key_result": "Every variant beats no speculation but speedups shrink as batch size grows; verification by the target model dominates execution, acceptance varies widely, and measured speedups fall well short of the theoretical upper bound (qualitative claims; no single headline number in the abstract).",
            "detail": {
                "problem_html": """<p>Speculative decoding (SD) lets a cheap proposer guess several tokens that the target model verifies in one forward pass. Published speedups are typically measured on prototypes at batch size 1, where the GPU is idle enough that verification is almost free. In real serving, batching already uses the GPU, so the extra verification work for rejected tokens competes with useful work.</p>
<p>There are many SD families: draft-model-based, n-gram (prompt lookup), tree-based learned heads such as EAGLE and EAGLE-3, and multi-token prediction (MTP) built into newer models. Comparisons across them on the same production engine and realistic workloads were missing, and SD outputs are not always bit-identical to standard decoding because of inference nondeterminism.</p>""",
                "method_html": """<p><strong>Production setup.</strong> All variants run in vLLM with its default optimizations (paged KV cache, continuous batching, chunked prefill, CUDA graphs) on H100 80GB GPUs: Llama-3.1-8B-Instruct on one GPU, Llama-3-70B-Instruct with TP=4, and Qwen3-8B and GLM-4.5-Air-106B for reasoning workloads, with draft model, n-gram, EAGLE, EAGLE-3 and MTP variants.</p>
<p><strong>Stage breakdown.</strong> Execution is split into proposing, verifying and system overhead (scheduling, rejection sampling) across batch sizes.</p>
<p><strong>Acceptance analysis.</strong> Acceptance length is examined at three levels: across positions within a request, across requests, and across datasets, contrasting learned proposers (stable, high acceptance) with n-gram (variable, but very long accepted spans on code editing with local repetition).</p>
<p><strong>Upper bound.</strong> Using position-specific acceptance statistics, the authors compute the speedup an optimal choice of speculation length could reach without changing the proposer, and compare it with measured speedups to quantify headroom.</p>""",
                "method_diagrams": [
                    {"title": "Where speculative decoding time goes", "ascii": """one SD step (batch of B requests, k proposed tokens each)
  [propose k tokens]  small: n-gram ~0, EAGLE head, draft model
  [verify B*(k+1) tokens with target model]   <- dominant cost
  [rejection sampling + scheduling]           small overhead
speedup ~ accepted tokens per step / step cost
  batch 1:  verify nearly free -> big speedup
  batch 64: GPU busy -> rejected tokens cost real compute -> speedup shrinks"""},
                ],
                "results_html": """<p>Across all workloads every SD variant outperforms the no-SD baseline, but the speedup decreases with batch size, consistent with less spare compute in compute-bound regimes. Reasoning workloads with long chains of thought show speedups comparable to standard tasks.</p>
<p>Proposing is a small fraction of time; verification on the target model dominates, so low acceptance is expensive under load. Acceptance varies across token positions, requests and datasets, and different methods behave differently: EAGLE-style proposers are consistently high, n-gram is erratic but excels on repetitive code edits. Comparing measured speedups with the computed upper bound reveals substantial gaps, which the authors frame as research opportunities, such as adapting speculation length per position and request.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Speculative decoding speedups measured at batch size 1 do not transfer to batched production serving.</li>
<li>Verification, not proposing, is where SD spends its time; acceptance rate is what makes or breaks it.</li>
<li>No variant dominates: learned proposers are stable, n-gram wins on repetitive text, MTP depends on model support.</li>
<li>Limitation: results are for vLLM on H100 at the time of the study; engine improvements can shift the trade-offs.</li>
</ul>""",
            },
        },
    ],
}
