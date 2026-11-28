CONF = {
    "conf": "mlsys", "year": 2025, "name": "MLSys 2025",
    "full_name": "Eighth Annual Conference on Machine Learning and Systems",
    "dates": "May 12 to 15, 2025, Santa Clara, CA",
    "url": "https://proceedings.mlsys.org/paper_files/paper/2025",
    "status": "held",
    "topics": ["LLM serving", "attention kernels", "KV cache", "quantization", "MoE communication", "long context"],
    "summary_html": """<p>MLSys 2025 (61 papers, Proceedings volume 7) consolidated LLM inference as the conference's core topic and shifted attention from individual tricks to reusable infrastructure. The most influential papers were engines and programming models that other systems now build on: <strong>FlashInfer</strong>, the attention library behind SGLang and vLLM; <strong>FlexAttention</strong>, the PyTorch API that compiles attention variants into fused kernels; and <strong>XGrammar</strong>, the constrained-decoding engine adopted by major serving frameworks.</p>
<p>Two other threads stood out. <strong>Long context</strong> moved to the foreground: <strong>LServe</strong> unified static and dynamic sparse attention, Meta's <strong>Context Parallelism</strong> paper served one million tokens of Llama 3 405B context across 128 H100s, and <strong>Marconi</strong> rethought prefix caching for hybrid attention and state-space models. <strong>Communication overlap</strong> moved inside kernels, with ByteDance's <strong>COMET</strong> for MoE layers deployed on ten-thousand-GPU clusters. Quantization continued with MIT's <strong>QServe</strong> (W4A8KV4), while <strong>NEO</strong> and <strong>Seesaw</strong> squeezed more throughput out of limited GPU memory and slow interconnects. Compared with 2024, the program showed less work on squeezing single models and more on what a production serving stack needs.</p>""",
    "papers": [
        {
            "slug": "flashinfer",
            "title": "FlashInfer: Efficient and Customizable Attention Engine for LLM Inference Serving",
            "authors": "Zihao Ye et al. (University of Washington, NVIDIA, Perplexity AI, Carnegie Mellon University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/dbf02b21d77409a2db30e56866a8ab3a-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/dbf02b21d77409a2db30e56866a8ab3a-Paper-Conference.pdf",
            "topics": ["attention kernels", "LLM serving", "KV cache"],
            "problem": "Serving engines store KV caches in many layouts (paged, radix trees for prefix sharing, sparse or compressed caches) and use many attention variants, while batches change shape every step. Fixed attention kernels such as FlashAttention cover a few layouts and variants, and dynamic load balancing conflicts with CUDA Graphs, which require static launch configurations.",
            "solution": "Represent every KV cache layout as a block-sparse matrix, with composable formats for shared prefixes, and generate attention kernels from a customizable template via JIT compilation. A plan-then-run scheduler balances work across SMs for each batch on the CPU while keeping the GPU launch configuration fixed, so it stays compatible with CUDA Graphs.",
            "key_result": "29 to 69% lower inter-token latency than compiler backends on an LLM serving benchmark, 28 to 30% lower latency for long-context inference, and 13 to 17% speedup for parallel generation (from the abstract).",
            "detail": {
                "problem_html": """<p>Attention is the operator whose shape changes most during serving: each request in a batch has its own KV length, requests may share prefixes, and the cache may be paged, quantized or sparse. Libraries tuned for training assume dense, uniform sequences.</p>
<p>Two challenges follow. <strong>Storage heterogeneity</strong>: PagedAttention, RadixAttention, prefix sharing and token-level sparsity each imply a different memory layout, and every new layout has traditionally needed a new kernel. <strong>Workload dynamism</strong>: the right split of work across thread blocks depends on the current batch, but CUDA Graphs, which serving engines use to remove CPU launch overhead, freeze grid sizes and arguments at capture time.</p>""",
                "method_html": """<p><strong>Block-sparse KV cache.</strong> FlashInfer treats the KV cache as a block-sparse row (BSR) matrix: rows are query positions, columns are KV entries, and nonzero blocks mark which KV pages a query attends to. Page tables, radix-tree layouts, and sparse attention masks all map onto this format with different block sizes, down to a block column width of 1 for vector-sparse layouts. Kernels gather sparse blocks into shared memory and compute on dense tiles with tensor cores.</p>
<p><strong>Composable formats.</strong> When many requests share a prefix, the shared part is stored once with a large block size and each request's unique suffix with a small one. Attention over the two parts is computed separately and merged with the softmax-state merge operator, which keeps the result exact while reading shared KV only once.</p>
<p><strong>Customizable template with JIT.</strong> Users specify variants (logits soft-capping, ALiBi, sliding window, custom masks, RoPE fusion) as functors plugged into a CUDA/CUTLASS template. FlashInfer JIT-compiles the specialized kernel, selecting tile sizes for prefill and decode and supporting FlashAttention-2 and FlashAttention-3 style pipelines.</p>
<p><strong>Load-balanced, CUDA-Graph-compatible scheduling.</strong> A <code>plan</code> step on the CPU splits each request's KV into chunks and assigns chunks to a fixed number of persistent CTAs so that each does similar work; a <code>run</code> step launches the same grid every time, reading the plan from a buffer. Partial results are merged by a contraction kernel. Because the grid shape never changes, captured CUDA Graphs replay correctly.</p>""",
                "method_diagrams": [
                    {"title": "Layouts as block-sparse matrices", "ascii": """          KV pages ->   p0 p1 p2 p3 p4 p5 p6
query of req A      [  #  #  #  .  .  .  . ]   paged cache = BSR rows
query of req B      [  #  #  .  #  #  .  . ]   shared prefix p0,p1
query of req C      [  #  #  .  .  .  #  # ]
composable: shared prefix (p0,p1) as one big block, suffixes as small ones
  attn(prefix) and attn(suffix) computed separately -> merge(softmax states)"""},
                    {"title": "Plan and run with a fixed grid", "ascii": """CPU  plan(batch):  split long KVs into chunks, balance across N CTAs
                   write work list -> device buffer
GPU  run():        launch N persistent CTAs (same N every step)
                   each CTA: read its chunks -> partial attention
                   merge kernel -> final output
same grid every step -> CUDA Graph capture stays valid"""},
                ],
                "results_html": """<p>Kernel benchmarks cover prefill, decode and append attention with uniform and skewed sequence lengths on NVIDIA GPUs. End to end, FlashInfer v0.2 is integrated into SGLang v0.3.4 and compared against SGLang with Triton attention kernels and against TensorRT-LLM on ShareGPT and a synthetic variable-length workload, with request rates set so P99 time-to-first-token stays below 200 ms.</p>
<p>The abstract summarizes: <strong>29 to 69%</strong> inter-token latency reduction compared with compiler backends on the serving benchmark, <strong>28 to 30%</strong> latency reduction for long-context inference (StreamingLLM with a FlashInfer kernel that fuses RoPE into attention, versus FlashAttention's unfused path), and <strong>13 to 17%</strong> speedup for parallel generation with shared prefixes using composable formats.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>One sparse abstraction can cover paged, radix-tree, prefix-shared and sparse KV caches, so new layouts do not need new kernels.</li>
<li>Separating planning (CPU, dynamic) from execution (GPU, static grid) reconciles load balancing with CUDA Graphs.</li>
<li>FlashInfer became the attention backend of SGLang, vLLM and MLC-Engine, which makes it one of the most widely deployed results of the year.</li>
<li>Limitation: plan overhead is paid on the CPU every step, and JIT compilation adds warm-up time for new variants.</li>
</ul>""",
            },
        },
        {
            "slug": "flexattention",
            "title": "FlexAttention: A Programming Model for Generating Fused Attention Variants",
            "authors": "Juechu Dong et al. (Meta, University of Michigan)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/61a9278dfef5f871b5e472389f8d6fa1-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/61a9278dfef5f871b5e472389f8d6fa1-Paper-Conference.pdf",
            "topics": ["attention kernels", "compilation for ML"],
            "problem": "FlashAttention made attention fast but is monolithic: only the variants its authors hand-coded run fast, and researchers trying new ones (soft-capping, document masks, sliding windows combined with ALiBi) fall back to slow, memory-hungry unfused code. General ML compilers fail to generate fused attention because of online softmax and block sparsity.",
            "solution": "Express almost any attention variant as two small PyTorch callables, a score_mod that rewrites each attention score and a mask_mod that marks masked positions. torch.compile lowers them into a FlashAttention-style Triton template, and a precomputed BlockMask lets the kernel skip fully masked tiles.",
            "key_result": "Competitive with hand-written kernels: forward pass 1.00x to 1.22x and backward 0.86x to 1.05x of FlashAttention-2 for causal attention, and 5.49x to 8.00x faster than PyTorch SDPA with dense masks for variants FlashAttention does not support (Section 6.2).",
            "detail": {
                "problem_html": """<p>Since 2022 most attention variants that matter in practice have been small modifications of the score matrix: relative position biases, soft-capping (Gemma 2), sliding windows (Mistral), ALiBi (MPT), document masking for packed sequences, prefix-LM masks. FlashAttention supports some of these natively and not others, and every combination needs a new kernel, a combinatorial explosion the paper calls a <em>software lottery</em>.</p>
<p>Compilers have not solved it. Attention fuses two matrix multiplies around an online softmax with rescaling, its backward pass needs recomputation, and masking introduces block sparsity; standard fusion passes and systems such as Mirage do not cover the full set (safe softmax, backward pass, sparsity).</p>""",
                "method_html": """<p><strong>Programming model.</strong> The paper observes that most variants equal softmax(mod(QK<sup>T</sup>/sqrt(d)))V. FlexAttention exposes this as <code>score_mod(score, b, h, q_idx, kv_idx)</code>, which returns a modified score, and <code>mask_mod(b, h, q_idx, kv_idx)</code>, which returns whether a position is kept. ALiBi, soft-capping, relative bias, causal, sliding window, prefix-LM and document masks are each a few lines, and mods compose with ordinary Python.</p>
<p><strong>Lowering through torch.compile.</strong> TorchDynamo captures the callables; TorchInductor generates code blocks for them and inlines these into a handwritten FlashAttention-style Triton template for forward and backward. Gradients of the score_mod come from torch.autograd automatically, and buffers for inputs, outputs and saved statistics are preallocated.</p>
<p><strong>BlockMask.</strong> A <code>create_block_mask</code> utility evaluates mask_mod at tile granularity (via torch.vmap) and records, for every query tile, how many KV tiles are non-empty, which are fully unmasked, and their indices. The kernel iterates only over non-empty tiles and applies the elementwise mask only on partial tiles, so sparsity turns into proportional speedup without materializing a dense mask.</p>
<p><strong>Paged attention for free.</strong> Since BlockMask is an index vector, it can also serve as the page-table mapping for PagedAttention, letting FlexAttention implement a paged KV cache for inference without a new kernel.</p>""",
                "method_diagrams": [
                    {"title": "From mods to a fused kernel", "ascii": """def score_mod(s, b, h, q, kv): return s + slope[h] * (kv - q)   # ALiBi
def mask_mod(b, h, q, kv):     return (q >= kv) & (doc[q] == doc[kv])
           |                                  |
     torch.compile                     create_block_mask (vmap)
           |                                  |
   inline into Triton                 per q-tile: [n_blocks, kv_idx...]
   FlashAttention template                    |
           +----------> fused fwd + bwd kernel <+
                        skips empty tiles, masks partial tiles only"""},
                ],
                "results_html": """<p>Kernel benchmarks run on H100 (power capped at 650 W, 2.4 TB/s), A100 and A6000 GPUs for seven variants (noop, causal, ALiBi, sliding window, prefix-LM, soft-cap, document mask) in MHA and GQA form, against FlashAttention-2, FlashAttention-3, FlashDecoding and PyTorch SDPA backends.</p>
<p>For causal attention, FlexAttention runs at <strong>1.00x to 1.22x</strong> of FlashAttention-2 in the forward pass and <strong>0.86x to 1.05x</strong> in the backward pass; across variants FlashAttention-2 supports it is 0.68x to 1.43x. For variants without native support it is <strong>5.49x to 8.00x</strong> faster than SDPA with dense masks. BlockMask alone gives 1.3x to 1.8x on causal attention. Decoding is 0.93x to 1.45x of FlashDecoding, and 5.37x faster in the GQA plus ALiBi case FlashDecoding lacks a tuned path for. End-to-end training in torchtune and inference in gpt-fast on Llama 3 also benefit.</p>""",
                "results_chart": {"title": "Unsupported variants: speedup over SDPA with dense mask", "unit": "x", "note": "Section 6.2: 5.49x to 8.00x range across variants FlashAttention lacks.",
                                  "bars": [{"label": "SDPA (dense mask)", "value": 1.0}, {"label": "FlexAttention (low end)", "value": 5.49}, {"label": "FlexAttention (high end)", "value": 8.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Most attention research fits in a score modification plus a mask; exposing exactly that surface ends the software lottery.</li>
<li>Template plus inlined user code beats trying to fuse attention from scratch in a general compiler.</li>
<li>Block-level mask metadata is the key to turning masks into speed rather than overhead.</li>
<li>FlexAttention shipped in PyTorch and is widely used for research on new attention patterns.</li>
<li>Limitation: some backward cases are slower than FlashAttention-2, and variants outside softmax(mod(QK))V, such as linear attention, do not fit the model.</li>
</ul>""",
            },
        },
        {
            "slug": "xgrammar",
            "title": "XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models",
            "authors": "Yixin Dong et al. (Carnegie Mellon University, NVIDIA, Shanghai Jiao Tong University, UC Berkeley)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/5c20ca4b0b20b0bd2f1d839dc605e70f-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/5c20ca4b0b20b0bd2f1d839dc605e70f-Paper-Conference.pdf",
            "topics": ["LLM serving", "constrained decoding"],
            "problem": "Agents and tool calls need outputs that parse as JSON, code or a domain-specific language. Constrained decoding with a context-free grammar must check every vocabulary token against a pushdown automaton at every step, which costs milliseconds per token for 100K-plus vocabularies and can exceed the GPU step time.",
            "solution": "Split the vocabulary into context-independent tokens, whose validity depends only on the current automaton position and can be precomputed into an adaptive token mask cache, and context-dependent tokens, checked at runtime with a persistent stack. Grammar transformations shrink the context-dependent set, and mask computation is overlapped with GPU execution.",
            "key_result": "More than 10x faster than existing structured generation solutions (the PDF reports up to 100x), and near-zero overhead end-to-end structured generation when combined with an LLM inference engine on H100 GPUs (from the abstract).",
            "detail": {
                "problem_html": """<p>Context-free grammars (CFGs) are flexible enough for JSON with arbitrary nesting, XML or Python-like DSLs, unlike regular expressions. Executing a CFG means maintaining a stack of automaton states; for each decoding step the engine must decide which of the vocabulary's tokens could legally come next, producing a mask applied to the logits.</p>
<p>Naively, each token is matched byte by byte through the pushdown automaton from the current stack, for all tokens, at every step. Libraries such as Outlines, llama.cpp grammars and lm-format-enforcer spent from hundreds of microseconds to tens of milliseconds per token in the paper's measurements, comparable to or larger than a decoding step on a modern GPU.</p>""",
                "method_html": """<p><strong>Byte-level pushdown automaton.</strong> XGrammar compiles the grammar into a byte-level PDA, which handles tokens that cross grammar boundaries or contain partial UTF-8 characters uniformly.</p>
<p><strong>Context-independent versus context-dependent tokens.</strong> For a given automaton node (stack top), many tokens can be accepted or rejected by looking only at that node, without inspecting the rest of the stack. These are context-independent; their accept/reject bits are precomputed for every node during grammar preprocessing. Only the few tokens whose validity depends on deeper stack contents are checked at runtime. The precomputed results, split into known-accepted, known-rejected and context-dependent tokens per node, form the <em>adaptive token mask cache</em>.</p>
<p><strong>Context expansion.</strong> Grammar transformations inline rules and expand each node's context with what can follow it, converting many context-dependent tokens into context-independent ones before runtime.</p>
<p><strong>Persistent stack.</strong> Checking context-dependent tokens means exploring several stack states and undoing them; a persistent execution stack makes state branching and rollback cheap, which speeds up both runtime checks and cache preprocessing, and also supports jump-forward decoding.</p>
<p><strong>Co-design with the engine.</strong> Mask generation on the CPU is overlapped with the GPU forward pass, so in the common case it is hidden. The paper integrates XGrammar into MLC-LLM and SGLang.</p>""",
                "method_diagrams": [
                    {"title": "Per-step mask generation", "ascii": """grammar --compile--> byte-level PDA --preprocess--> for each node:
                                       CI tokens: accept/reject bits
                                       CD tokens: list to check
decode step t:
  GPU: [ forward pass for step t ..................... ] -> logits
  CPU: [ stack top -> cached CI mask | check CD tokens w/ stack ] -> mask
        (overlapped with the GPU step, ready in time)
  logits + mask -> sample -> advance PDA"""},
                ],
                "results_html": """<p>Per-token mask generation is compared with Outlines, llama.cpp grammar and lm-format-enforcer on JSON schema and CFG workloads (JSON, XML and a Python DSL); XGrammar is fastest in all cases. End to end, XGrammar inside SGLang and MLC-LLM serving Llama 3.1 on H100 is compared with vLLM v0.6.3 using Outlines and with llama.cpp's built-in grammar engine, measuring time per output token; the PDF reports up to 80x end-to-end speedup for structured output.</p>
<p>The proceedings abstract states more than <strong>10x</strong> speedup over existing solutions (the camera-ready PDF says up to <strong>100x</strong>) and near-zero overhead structured generation in low-latency serving, because mask computation hides behind the GPU step. The paper also demonstrates in-browser deployment through WebAssembly.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Most of the vocabulary's grammar validity can be decided offline per automaton state; only a small remainder needs the full stack.</li>
<li>Structured output becomes almost free when mask generation runs on the CPU in parallel with the GPU forward pass.</li>
<li>XGrammar was later adopted as a structured-generation backend by major open-source serving frameworks, including SGLang and vLLM.</li>
<li>Limitation: grammars whose tokens are mostly context-dependent (deeply ambiguous grammars) benefit less, and preprocessing adds compile time per new grammar.</li>
</ul>""",
            },
        },
        {
            "slug": "qserve",
            "title": "QServe: W4A8KV4 Quantization and System Co-design for Efficient LLM Serving",
            "authors": "Yujun Lin et al. (MIT, UMass Amherst, MIT-IBM Watson AI Lab, NVIDIA)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/fbe2b2f74a2ece8070d8fb073717bda6-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/fbe2b2f74a2ece8070d8fb073717bda6-Paper-Conference.pdf",
            "topics": ["quantization", "LLM serving"],
            "problem": "INT4 quantization sped up small-batch edge inference but not large-batch cloud serving. Existing W4A4 and W4A16 methods spend 20 to 90% of runtime dequantizing weights or partial sums on slow CUDA cores, wiping out the tensor-core gains.",
            "solution": "Use 4-bit weights, 8-bit activations and a 4-bit KV cache (QoQ), with progressive group quantization so all GEMMs run on INT8 tensor cores and the INT4-to-INT8 step is cheap. SmoothAttention moves outliers from keys to queries so the KV cache survives 4 bits, and the QServe kernels reorder weights and use register-level parallelism to minimize CUDA-core work.",
            "key_result": "Maximum serving throughput over TensorRT-LLM improves 1.2x (A100) and 1.4x (L40S) for Llama-3-8B, and 2.4x (A100) and 3.5x (L40S) for Qwen1.5-72B; QServe on L40S even beats TensorRT-LLM on A100 (from the abstract).",
            "detail": {
                "problem_html": """<p>On A100 and similar GPUs, tensor cores are fast but the CUDA cores used for scalar work (dequantization, scaling, type conversion) are an order of magnitude slower. A W4A16 kernel must convert every weight to FP16 on CUDA cores before the multiply; a W4A4 kernel like Atom's must dequantize partial sums with per-group scales inside the main loop. The paper measures 20 to 90% runtime overhead from this, which is why INT4 helped batch-1 edge inference but not large-batch serving.</p>
<p>The KV cache matters too: at large batch sizes attention is memory bound and the KV cache limits batch size, but 4-bit keys lose accuracy because key activations have outlier channels.</p>""",
                "method_html": """<p><strong>Progressive group quantization.</strong> Weights are first quantized per output channel to INT8 with FP16 scales, using a protective range of [-119, 119], and the INT8 values are then quantized per group (size 128) to INT4 with integer scales. At runtime the INT4 weights are dequantized to INT8 (not FP16), so the main GEMM runs on INT8 tensor cores and the only floating-point scaling happens once in the epilogue.</p>
<p><strong>Cheap INT4-to-INT8 dequantization.</strong> The protective range guarantees the dequantized intermediate never overflows INT8, which allows a multiply-then-subtract computation order that operates on several packed values per 32-bit register at once (register-level parallelism) instead of unpacking each value.</p>
<p><strong>Compute-aware weight reordering.</strong> Weights are laid out offline in the order each thread consumes them in the W4A8 GEMM, which minimizes pointer arithmetic and other CUDA-core overhead in the main loop.</p>
<p><strong>SmoothAttention for KV4.</strong> Key outliers are smoothed by dividing key channels by a per-channel factor and multiplying the matching query channels by the same factor; queries are not quantized, so attention scores are unchanged while keys become easy to quantize to 4 bits. The factor is folded into the projection weights, so it adds no runtime cost.</p>
<p><strong>KV4 attention kernel.</strong> Dequantization in attention is kept cheap enough that the reduced memory traffic of 4-bit KV turns into real speedup at large batch sizes.</p>""",
                "method_diagrams": [
                    {"title": "Where dequantization happens", "ascii": """W4A16 (AWQ-style):   INT4 W --CUDA cores--> FP16 W --FP16 TC--> out
W4A4 (Atom-style):   INT4 GEMM tiles --> per-group partial sums dequant
                     on CUDA cores inside main loop (expensive)
QServe W4A8:         INT4 W --(mul, sub; 4 per reg)--> INT8 W
                     INT8 A x INT8 W on INT8 tensor cores
                     one FP16 per-channel scale in epilogue (cheap)
KV cache: K' = K / s, Q' = Q * s  (SmoothAttention)  -> K' stored in INT4"""},
                ],
                "results_html": """<p>QServe is evaluated on A100 and L40S GPUs with Llama, Llama-2, Llama-3, Mistral, Yi-34B and Qwen1.5-72B models, against TensorRT-LLM in its best precision per model (FP16, W8A8, W4A16). On accuracy, QoQ is compared with other W4A4 and W8A8 schemes and stays close to them while using a 4-bit KV cache.</p>
<p>Maximum achievable throughput under the same memory constraint improves over TensorRT-LLM by <strong>1.2x</strong> (A100) and <strong>1.4x</strong> (L40S) on Llama-3-8B and by <strong>2.4x</strong> (A100) and <strong>3.5x</strong> (L40S) on Qwen1.5-72B. Throughput of QServe on the cheaper L40S exceeds TensorRT-LLM on A100, which the paper equates to about a 3x lower dollar cost of serving.</p>""",
                "results_chart": {"title": "Qwen1.5-72B max throughput vs TensorRT-LLM (abstract)", "unit": "x", "note": "Abstract: 2.4x on A100 and 3.5x on L40S for Qwen1.5-72B; TensorRT-LLM normalized to 1.0 on each GPU.",
                                  "bars": [{"label": "TensorRT-LLM", "value": 1.0}, {"label": "QServe A100", "value": 2.4}, {"label": "QServe L40S", "value": 3.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>On GPUs, the bottleneck of low-bit inference is the CUDA-core work around the tensor cores, not the tensor cores themselves.</li>
<li>W4A8KV4 is a sweet spot: INT4 weights for memory, INT8 compute for cheap dequantization, INT4 KV for batch size.</li>
<li>Algorithm and kernel must be designed together; the protective range exists only to make the kernel fast.</li>
<li>Limitation: gains are largest on memory-limited GPUs and big models; the INT8 path assumes INT8 tensor cores, which FP8-first hardware de-emphasizes.</li>
</ul>""",
            },
        },
        {
            "slug": "lserve",
            "title": "LServe: Efficient Long-sequence LLM Serving with Unified Sparse Attention",
            "authors": "Shang Yang et al. (MIT, Shanghai Jiao Tong University, NVIDIA)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/cc8c6b9d89f7a898a29f58869b238e46-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/cc8c6b9d89f7a898a29f58869b238e46-Paper-Conference.pdf",
            "topics": ["long context", "KV cache", "attention kernels"],
            "problem": "Long-context serving is slow in both phases: prefill attention grows quadratically with length and decoding must read an ever-larger KV cache. Prior sparse attention methods accelerate either prefill or decode, use incompatible sparsity patterns, and are hard to combine.",
            "solution": "Unify static and dynamic sparsity as block-sparse attention in one framework. Half the heads become streaming heads that only see sink and recent tokens in both phases, and for the remaining heads a hierarchical page selector keeps a constant number of KV pages chosen by query-key similarity, reusing selections across consecutive tokens.",
            "key_result": "Prefill accelerated by 2.4x on average and decoding by up to 3.3x over TensorRT-LLM for Llama-3-8B while maintaining long-context accuracy (proceedings abstract; the camera-ready PDF reports up to 2.9x prefill and 1.3x to 2.1x decode speedups over vLLM).",
            "detail": {
                "problem_html": """<p>At hundreds of thousands of tokens, prefill is dominated by quadratic attention and decode by streaming the KV cache from memory. Two families of sparsity exist: <strong>static</strong> (DuoAttention: some heads only need local and sink tokens) and <strong>dynamic</strong> (MInference for prefill, Quest for decode: select relevant blocks per query). Each was implemented as its own kernel and system, so speedups did not stack.</p>
<p>Dynamic page selection for decode also has its own costs: estimating page importance requires scanning metadata for every page at every step, which grows with context, and page granularity must match the serving system's paged memory layout.</p>""",
                "method_html": """<p><strong>Unified block-sparse attention.</strong> Both phases execute attention as block-sparse computation in which whole tiles are skipped; static and dynamic patterns just produce different block masks, so their savings multiply. KV cache quantization adds memory savings on top of the sparsity.</p>
<p><strong>Streaming heads.</strong> Following DuoAttention, each head gets an optimized gate value; with 50% sparsity, half the heads become streaming heads (attention sinks plus a recent window, constant cost) in both prefill and decode, and the rest are retrieval heads.</p>
<p><strong>Constant page budget for retrieval heads.</strong> The paper finds a fixed number of KV pages per retrieval head suffices to keep long-context and reasoning accuracy regardless of context length, so decode cost stops growing with context.</p>
<p><strong>Hierarchical paging.</strong> Importance is estimated on small logical pages using stored per-channel key max and min vectors (score = max of q times kmax and q times kmin), and a physical page, the unit of memory management and loading, takes the maximum score of its logical pages. This keeps selection accurate even with large physical pages.</p>
<p><strong>Reusable page selector.</strong> Consecutive queries are similar, so the selector runs only at the start of each chunk of decode steps and the selection is reused within the chunk, cutting selector overhead.</p>""",
                "method_diagrams": [
                    {"title": "LServe decode step for one layer", "ascii": """heads ----+---- streaming heads (50%) --> [sink pages][recent pages]
          |                                (constant cost)
          +---- retrieval heads ---------> page selector (every k steps)
                                            | score logical pages:
                                            |   max(q*kmax, q*kmin)
                                            | physical page = max of its
                                            |   logical pages
                                            v
                                  top-N physical pages (N constant)
both paths -> one block-sparse attention kernel over selected pages"""},
                ],
                "results_html": """<p>The camera-ready evaluates Llama-3-8B, Minitron-4B and Llama-2-7B at context lengths up to 512K tokens, comparing against vLLM, QServe, MInference and DuoAttention, and checks accuracy on long-context benchmarks and on the reasoning model DeepSeek-R1-Distill-Llama-8B.</p>
<p>The proceedings abstract reports average <strong>2.4x</strong> prefill and up to <strong>3.3x</strong> decode speedups over TensorRT-LLM for Llama-3-8B; the PDF reports up to <strong>2.9x</strong> prefill and <strong>1.3x to 2.1x</strong> average decode speedups over vLLM. In both versions long-context accuracy matches the dense, floating-point model.</p>""",
                "results_chart": {"title": "Llama-3-8B speedup over TensorRT-LLM (proceedings abstract)", "unit": "x", "note": "Proceedings abstract: 2.4x average prefill, up to 3.3x decode; baseline normalized to 1.0.",
                                  "bars": [{"label": "TensorRT-LLM", "value": 1.0}, {"label": "LServe prefill (avg)", "value": 2.4}, {"label": "LServe decode (max)", "value": 3.3}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Static head-level sparsity and dynamic token-level sparsity are complementary, and expressing both as block sparsity makes the gains multiply.</li>
<li>A constant KV page budget per retrieval head removes the linear growth of decode cost with context length.</li>
<li>Selection metadata should live at a finer granularity than memory pages; hierarchical paging separates the two.</li>
<li>Limitation: streaming-head classification is model specific and must be learned offline per model.</li>
</ul>""",
            },
        },
        {
            "slug": "context-parallelism-inference",
            "title": "Context Parallelism for Scalable Million-Token Inference",
            "authors": "Amy Yang et al. (Meta)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/78834433edc3291f4c6cbbd2759324db-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/78834433edc3291f4c6cbbd2759324db-Paper-Conference.pdf",
            "topics": ["long context", "LLM serving", "collective communication"],
            "problem": "Prefilling very long contexts on a huge model is slow even on a full GPU host: the paper cites about 60 seconds for 128K tokens and 1200 seconds for 1M tokens of Llama 3 405B on one 8-GPU H100 host. Tensor parallelism across hosts needs too much inter-node bandwidth, and ring attention had been designed for training, not for multi-turn inference with persistent KV caches.",
            "solution": "Shard the sequence across hosts (context parallelism) and compute exact attention with two ring attention variants: pass-KV, which circulates key-value shards, and pass-Q, which circulates query shards and merges partial outputs. A heuristic picks the variant from context length and KV cache hit rate, and load-balanced sharding keeps compute and KV memory even across ranks.",
            "key_result": "Near-linear prefill scaling to 128 H100 GPUs across 16 nodes: 1M-token prefill for Llama 3 405B in 77 s (93% parallelization efficiency, 63% FLOPS utilization) and 128K-token prefill in 3.8 s (from the abstract).",
            "detail": {
                "problem_html": """<p>Long-context prefill cost is dominated by quadratic attention. Within a host, tensor parallelism over NVLink works; across hosts, TP must all-reduce activations every layer, which saturates RDMA or TCP links. Context parallelism communicates less: each rank exchanges KV or Q shards whose size is orders of magnitude smaller than TP's activations for inter-node traffic, and it also spreads KV cache storage across ranks.</p>
<p>Inference adds requirements that training-oriented ring attention ignored: requests in a batch have different lengths, multi-turn chats arrive with a partially cached history (persistent KV) plus a few new tokens, and decode needs attention over a sharded cache.</p>""",
                "method_html": """<p><strong>Load-balanced sharding.</strong> With causal attention, later tokens do more work. Each sequence is split into 2N chunks for N ranks and rank i gets a chunk from the front and its mirror from the back, so compute and KV memory are even; this is done for fused variable-length batches and for persistent KV across turns.</p>
<p><strong>Pass-KV ring attention.</strong> Each rank keeps its query shard and passes its KV shard around the ring; each step overlaps the send of the next KV shard with attention on the current one. This suits full prefill, where the new tokens are many and KV is produced on the fly.</p>
<p><strong>Pass-Q ring attention.</strong> When most of the context is already cached (high KV hit rate, few new tokens), the query shard is much smaller than the KV, so queries travel the ring instead and each rank computes partial attention against its local KV; partial outputs and softmax statistics are returned and merged exactly. Decode over the sharded KV cache follows the same pattern with one query token per request.</p>
<p><strong>Adaptive selection.</strong> An analytical model of communication volume versus attention compute, tuned with measured bandwidth, gives thresholds on new-token length and hit rate to choose pass-KV or pass-Q per request batch.</p>""",
                "method_diagrams": [
                    {"title": "Pass-KV versus pass-Q on a 4-rank ring", "ascii": """pass-KV (full prefill, many new tokens)
  rank0: Q0 x [KV0, KV3, KV2, KV1]   KV shards rotate --> --> -->
  rank1: Q1 x [KV1, KV0, KV3, KV2]   send next KV while computing current
pass-Q (persistent KV, few new tokens: |Q| << |KV|)
  rank0: KV0 fixed, sees [Q0, Q3, Q2, Q1]  -> partial (out, lse)
  rank1: KV1 fixed, sees [Q1, Q0, Q3, Q2]  -> partial (out, lse)
  partial results sent back to owner -> exact softmax merge
choose by: new tokens, cached tokens, link bandwidth"""},
                ],
                "results_html": """<p>Experiments run Llama 3 405B (row-wise FP8 quantized feed-forward weights) on Meta's Grand Teton platform, up to 16 hosts of 8 H100 GPUs (128 GPUs), with both RDMA and TCP inter-host networks.</p>
<p>Prefill latency scales near-linearly with the number of CP ranks: <strong>1M tokens in 77 seconds</strong> at 93% parallelization efficiency and 63% FLOPS utilization, and <strong>128K tokens in 3.8 seconds</strong>. Scalability is similar over RDMA and TCP, showing that commodity data-center bandwidth suffices. Experiments on persistent-KV prefill confirm that pass-Q wins at high KV hit rates and pass-KV at low ones.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>For inter-host scaling of long-context prefill, shard the sequence, not the weights.</li>
<li>Which tensor to move around the ring depends on whether new tokens or cached tokens dominate; supporting both covers multi-turn chat.</li>
<li>Load balancing by mirrored chunks is necessary for causal attention with variable lengths.</li>
<li>Limitation: decode benefits less, since a single query offers little compute to overlap with communication.</li>
</ul>""",
            },
        },
        {
            "slug": "marconi",
            "title": "Marconi: Prefix Caching for the Era of Hybrid LLMs",
            "authors": "Rui Pan et al. (Princeton University, AWS)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/7c180af017258d239bac6248d1eb26ac-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/7c180af017258d239bac6248d1eb26ac-Paper-Conference.pdf",
            "topics": ["KV cache", "LLM serving"],
            "problem": "Hybrid models mix attention with recurrent layers such as state-space models. A recurrent layer updates its state in place, so a cached state cannot be rolled back to a shorter prefix: only exact-match hits work, and caching a state at every position floods the cache with large entries that are rarely reused.",
            "solution": "Admit recurrent states only at positions likely to be reused, based on a taxonomy of reuse (purely-input prefixes such as system prompts versus input-plus-output prefixes such as chat history). Evict with a score combining recency and FLOP efficiency, the compute saved per byte of cached state.",
            "key_result": "Up to 34.4x higher token hit rates than state-of-the-art prefix caching systems, translating into up to 71.1% (617 ms) lower P95 time to first token (from the abstract).",
            "detail": {
                "problem_html": """<p>Prefix caching (vLLM, SGLang's RadixAttention) stores KV caches in a radix tree keyed by tokens; any shared prefix of a cached sequence is a hit because KV entries are per token and can be truncated. Hybrid LLMs (Jamba, Zamba, NVIDIA's hybrid Mamba models) keep a few attention layers but replace most with SSM layers, whose state summarizes the whole prefix in a fixed-size tensor updated in place.</p>
<p>An SSM state for position 1000 cannot produce the state for position 600, so partial-overlap hits become impossible. Naive extensions of prefix caching therefore checkpoint SSM states at many positions, each a large entry with low reuse probability, and evict useful attention KV to make room.</p>""",
                "method_html": """<p><strong>Admission by reuse taxonomy.</strong> Marconi classifies reused prefixes into <em>purely input</em> (system prompts, instructions, few-shot examples, shared documents) and <em>input and output</em> (conversation history, agent trajectories). For the first kind it caches SSM states at branch points of the radix tree, the positions where different requests diverge, which are where future requests are likely to share up to. For the second kind it caches the state at the end of the last decoded token, where a follow-up turn will resume. All other positions get no SSM checkpoint.</p>
<p><strong>FLOP-aware eviction.</strong> For each entry, FLOP efficiency is the total compute saved across attention, SSM and MLP layers on a hit divided by the memory of all states stored. KV size grows linearly with length, but SSM state size is constant, so long hybrid prefixes save a lot of compute per byte. Eviction scores combine normalized recency and FLOP efficiency with a tunable weight chosen by replaying recent requests.</p>
<p><strong>Implementation.</strong> Marconi extends a radix-tree prefix cache with per-node SSM states and attention KV, and shares the memory budget between them.</p>""",
                "method_diagrams": [
                    {"title": "What Marconi caches in the radix tree", "ascii": """                    [system prompt] <- branch point: cache SSM state
                     /            \\
        [user A turn 1]          [user B turn 1]
              |                        |
        [reply A1] <- end of output: cache SSM state (chat resumes here)
attention KV: per token, any prefix reusable
SSM state:    only at branch points and sequence ends (exact match only)
evict lowest:  recency + w * (FLOPs saved / bytes stored)"""},
                ],
                "results_html": """<p>Evaluation uses hybrid models with different ratios of attention to SSM layers (built on 7B-scale Mamba and attention mixes) and traces from LMSys chat, ShareGPT, SWE-bench agent trajectories and similar workloads. Baselines are vLLM and SGLang prefix caching extended to hybrid models.</p>
<p>Marconi improves token hit rates by an average of <strong>4.5x to 34.4x</strong> over these baselines, cutting P95 TTFT by <strong>36.1% to 71.1%</strong> (103.3 to 617.0 ms). Gains grow with longer contexts, higher SSM-layer ratios and larger state dimensions, trends the paper notes align with recent model releases.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Prefix caching assumes truncatable per-token state; recurrent layers break that assumption.</li>
<li>Cache admission matters as much as eviction when entries are large and only exact hits count.</li>
<li>Value per byte (compute saved divided by memory) is a better eviction signal than recency alone for heterogeneous entries.</li>
<li>Limitation: the admission taxonomy is heuristic and could miss reuse patterns that do not align with branch points or turn ends.</li>
</ul>""",
            },
        },
        {
            "slug": "comet-moe",
            "title": "COMET: Fine-grained Computation-communication Overlapping for Mixture-of-Experts",
            "authors": "Shulai Zhang et al. (ByteDance Seed, Shanghai Jiao Tong University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/e27ea0cd50b798ff8942caf9203f0992-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/e27ea0cd50b798ff8942caf9203f0992-Paper-Conference.pdf",
            "topics": ["MoE communication", "collective communication", "GPU kernels"],
            "problem": "In distributed MoE execution, token dispatch and combine across GPUs take 47% of execution time on average for popular models on 8 H800 GPUs. Existing systems pipeline communication with expert computation in coarse chunks, which shrinks per-expert GEMMs, misaligns the granularity of communication and computation, and hides latency poorly.",
            "solution": "Analyze the shared tensors between communication and computation, decompose them along the dimension that removes dependencies, and reorder tile computation so the GEMM starts on local tokens while remote ones are in flight. Fuse communication and computation into one kernel with thread-block specialization, and tune the number of blocks given to each at runtime.",
            "key_result": "1.96x speedup for a single MoE layer and 1.71x on average end to end over state-of-the-art MoE systems; deployed in production clusters of over ten thousand GPUs, saving millions of GPU hours (from the abstract).",
            "detail": {
                "problem_html": """<p>With expert parallelism, an MoE layer receives tokens from other GPUs (dispatch), runs grouped GEMMs for its experts, and sends results back (combine), followed by a top-k weighted reduction. Systems such as Tutel and FasterMoE split the data into chunks and pipeline chunk communication with chunk computation on separate streams.</p>
<p>Two problems remain. Smaller chunks mean smaller GEMMs with lower efficiency, and the chunk granularity rarely matches the communication pattern, leaving bubbles. And when communication and computation run as separate kernels, they compete for SMs and memory bandwidth unpredictably, so the hardware split between them cannot be controlled.</p>""",
                "method_html": """<p><strong>Shared-tensor dependency resolving.</strong> COMET identifies the buffer that links communication and computation in each pipeline (the received token buffer before the first GroupGEMM, the expert output before the top-k reduction and combine). It decomposes the shared tensor along a dimension that keeps computation independent: along the token (M) dimension for layer 0, so expert computation can start on any received subset, and along the hidden (N) dimension for layer 1, so a column block of outputs can be reduced and sent as soon as it is finished.</p>
<p><strong>Rescheduling tile order.</strong> Tokens are sorted by source rank and the GroupGEMM computes tiles holding local tokens first, while remote tokens are still arriving; in layer 1 tiles are ordered so complete column blocks finish early. The overlap becomes fine grained without shrinking GEMM tiles.</p>
<p><strong>Thread-block specialization.</strong> Communication and computation are fused in one kernel: some thread blocks move remote data using NVSHMEM's fine-grained, GPU-initiated transfers, others run the GEMM, so communication no longer disturbs the GEMM's cache and SM behavior.</p>
<p><strong>Adaptive workload assignment.</strong> The split of thread blocks between communication and computation is tuned per configuration (model shape, parallelism, input length) so that both finish together, minimizing bubbles. COMET is integrated into Megatron-LM and released in ByteDance's Flux library.</p>""",
                "method_diagrams": [
                    {"title": "Coarse pipelining versus COMET", "ascii": """coarse (chunked streams)
  comm : [recv c1][recv c2]
  comp :          [GEMM c1][GEMM c2]        small GEMMs, bubbles
COMET (one fused kernel, thread blocks specialized)
  comm blocks: [recv remote tokens ..........]
  GEMM blocks: [local-token tiles][tiles whose data has arrived ...]
  layer1 GEMM: finish column block N1 -> reduce + send N1 while N2 computes
  #comm blocks vs #GEMM blocks tuned so both end together"""},
                ],
                "results_html": """<p>Experiments use H800 and L20 clusters with Mixtral-8x7B, Qwen2-MoE and Phi-3.5-MoE, under several expert- and tensor-parallel configurations. Baselines, all on Megatron-LM, are Megatron with CUTLASS grouped GEMM, Megatron with Transformer Engine, FasterMoE and Tutel.</p>
<p>COMET speeds up a single MoE layer by <strong>1.96x</strong> on average and end-to-end model execution by <strong>1.71x</strong> on average versus these baselines. The abstract adds that it runs in ByteDance production clusters with over ten thousand GPUs, saving millions of GPU hours.</p>""",
                "results_chart": {"title": "Average speedup over SOTA MoE systems (abstract)", "unit": "x", "note": "Abstract: 1.96x per MoE layer and 1.71x end to end on average.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "COMET end-to-end", "value": 1.71}, {"label": "COMET MoE layer", "value": 1.96}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Overlap granularity should follow data dependencies on the shared tensor, not arbitrary chunking.</li>
<li>Fusing communication into the compute kernel and dedicating thread blocks to it gives explicit control over the hardware split.</li>
<li>Reordering GEMM tiles (local first, complete columns first) creates overlap without shrinking tiles.</li>
<li>Limitation: tuned for NVLink-connected GPUs and specific kernel stacks; porting to new hardware requires new fused kernels, the problem TileLink (same venue) and ParallelKittens (2026) target.</li>
</ul>""",
            },
        },
        {
            "slug": "neo-offload",
            "title": "NEO: Saving GPU Memory Crisis with CPU Offloading for Online LLM Inference",
            "authors": "Xuanlin Jiang et al. (Peking University, UC Berkeley, UC Davis, Harvard University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/66a026c0d17040889b50f0dfa650e5e0-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/66a026c0d17040889b50f0dfa650e5e0-Paper-Conference.pdf",
            "topics": ["LLM serving", "KV cache"],
            "problem": "GPU memory, mostly taken by weights and KV cache, caps batch size in online LLM inference and leaves compute idle. Earlier offloading systems such as FlexGen trade latency for throughput with huge batches and layer-by-layer swapping, and FastDecode needs many remote CPUs for one GPU.",
            "solution": "Offload decoding attention and the KV cache of a subset of requests to the local host CPU and run two asymmetric sub-batches in a pipeline: one on the GPU only and one whose attention runs on the CPU, overlapped so neither side idles. A load-aware scheduler decides each iteration which requests to offload and how to form batches.",
            "key_result": "Up to 7.5x, 26% and 14% higher throughput than GPU-only serving on T4, A10G and H100 at the same latency, and up to 79.3% gain on A10G with a more powerful CPU (from the abstract).",
            "detail": {
                "problem_html": """<p>Batching is how LLM serving reaches high throughput, but a 7B to 70B model plus per-request KV cache quickly fills GPU memory, so the batch stops growing long before compute is saturated, especially on smaller GPUs such as T4 and A10G.</p>
<p>The host CPU and its DRAM come free with every GPU server. Existing offloading designs do not fit online serving: FlexGen and similar swap KV caches back and forth layer by layer over PCIe with very large batches, which ruins latency; FastDecode moves all attention to CPUs and needs far more CPU than a single host has, so the CPU becomes the bottleneck.</p>""",
                "method_html": """<p><strong>Partial offload of decode attention.</strong> Only decoding attention, the part of the computation that is memory bound and has no weights, is moved to the CPU, together with the KV cache of the offloaded requests. Linear layers for all requests stay on the GPU. Prefill stays on the GPU, and newly produced KV for offloaded requests is sent to CPU memory.</p>
<p><strong>Asymmetric GPU-CPU pipelining.</strong> Each iteration runs two sub-batches of different composition: batch 0 contains GPU-resident requests, batch 1 contains CPU-offloaded requests. While the CPU computes attention for batch 1, the GPU runs linear layers and attention for batch 0, and vice versa, so both processors work concurrently and the total batch exceeds what GPU memory alone allows.</p>
<p><strong>Load-aware scheduling.</strong> Every iteration the scheduler looks at waiting and running queues and the measured speeds of GPU and CPU, then decides which requests to offload and how to split batches so that CPU attention time does not exceed the GPU work it overlaps with. When offloading would not help (short sequences, weak CPU), it falls back to GPU-only execution, so it never does worse.</p>
<p><strong>Implementation.</strong> NEO is built on the SwiftLLM engine with a paged KV cache in both memories; CPU attention kernels are written in ISPC, which compiles to AVX2, AVX-512 or ARM Neon, and called from a multi-threaded C++ extension.</p>""",
                "method_diagrams": [
                    {"title": "Asymmetric pipelining within one iteration", "ascii": """          sub-batch 0 (KV on GPU)        sub-batch 1 (KV on CPU)
GPU:  [linear b0][attn b0][linear b1 ]   [linear b0][attn b0] ...
CPU:             [ decode attention b1 ]            [attn b1] ...
PCIe:  q/k/v of b1 --> CPU,  attention out <-- CPU   (small vectors)
scheduler: pick b1 size so CPU attn time <= overlapping GPU work"""},
                ],
                "results_html": """<p>Testbeds are AWS g4dn.4xlarge (T4), g5.2/4/8/16xlarge (A10G with 8 to 64 CPU cores), and an 8x H100 SXM server, serving Llama-2-7B, Llama-3.1-8B and Llama-3.1-70B on code generation and summarization workloads. Baselines are vLLM with chunked prefill, the same engine without offloading (GPU-only), and FastDecode+, a version of FastDecode's full attention offloading on local CPUs; FastDecode+ becomes CPU bound as outputs grow and drops below 60% of the GPU-only throughput.</p>
<p>At equal latency NEO reaches up to <strong>7.5x</strong> higher throughput on T4, <strong>26%</strong> on A10G and <strong>14%</strong> on H100; with larger CPU instances the A10G gain grows to <strong>79.3%</strong>. Gains are highest where GPU memory is most constrained relative to compute.</p>""",
                "results_chart": {"title": "Throughput gain over GPU-only at same latency (abstract)", "unit": "x", "note": "Abstract: up to 7.5x (T4), 26% (A10G), 14% (H100); 79.3% on A10G with a stronger CPU.",
                                  "bars": [{"label": "GPU-only", "value": 1.0}, {"label": "NEO H100", "value": 1.14}, {"label": "NEO A10G", "value": 1.26}, {"label": "NEO A10G, big CPU", "value": 1.793}, {"label": "NEO T4", "value": 7.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The host CPU is a useful co-processor for the memory-bound, weight-free part of decoding, if offloading is partial.</li>
<li>Asymmetric sub-batches let GPU and CPU overlap instead of waiting on each other.</li>
<li>Benefit scales inversely with GPU memory size relative to compute: large for T4, modest for H100.</li>
<li>Limitation: depends on CPU memory bandwidth and core count; on high-end GPUs with large memory the gain is small.</li>
</ul>""",
            },
        },
        {
            "slug": "seesaw-resharding",
            "title": "Seesaw: High-throughput LLM Inference via Model Re-sharding",
            "authors": "Qidong Su et al. (University of Toronto, Vector Institute, CentML, Stanford University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2025/hash/cbc4ab80cd77aa0eb87da062fbcddb46-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2025/file/cbc4ab80cd77aa0eb87da062fbcddb46-Paper-Conference.pdf",
            "topics": ["LLM serving", "GPU scheduling", "collective communication"],
            "problem": "Offline, throughput-oriented LLM inference on GPUs with slow interconnects must pick one parallelization for both phases. Tensor parallelism suffers in prefill from all-reduce traffic over PCIe, while pipeline parallelism suffers in decode because each micro-batch reloads weights; any static choice is wrong for one phase.",
            "solution": "Re-shard the model dynamically: run prefill with a communication-light configuration such as pipeline parallelism and decode with tensor parallelism, switching weights and KV cache between layouts. Tiered KV cache buffering in CPU memory and a transition-minimizing scheduler let many prefills accumulate before one switch to decode, amortizing the re-sharding cost.",
            "key_result": "Up to 1.78x (1.36x on average) higher throughput than vLLM, especially with low-bandwidth interconnects (from the abstract).",
            "detail": {
                "problem_html": """<p>Batch workloads such as information extraction, database queries and knowledge-graph construction care about throughput, not latency, and often run on cheaper GPUs (L4, A10) connected by PCIe. The paper's breakdown for LLaMA2-13B on 8 L4s shows communication overhead growing with tensor-parallel degree, dominating prefill.</p>
<p>The two phases want opposite things. Prefill processes many tokens per step, so it is compute and communication heavy and prefers pipeline parallelism, which only passes activations between stages. Decode processes one token per sequence, so weight loading dominates; pipeline parallelism splits the batch into micro-batches that each reload weights, so tensor parallelism is better. A single static strategy, as in vLLM, leaves throughput on the table.</p>""",
                "method_html": """<p><strong>Dynamic model re-sharding.</strong> Seesaw keeps two parallel configurations, one for prefill and one for decode. At each phase switch it re-shards the weights by reloading the required shards from CPU memory, a cost that is constant per switch and amortized over large batches, and re-shards the KV cache as it moves between CPU and GPUs.</p>
<p><strong>Tiered KV cache buffering.</strong> Prefill-prioritized scheduling would switch phases constantly; decode-prioritized scheduling would run decode with small batches. Seesaw instead uses CPU memory as a large buffer for KV caches produced by prefill, so it can run many prefills in a row, then switch once and decode with the largest batch that fits on the GPUs, swapping KV between CPU and GPU in the background.</p>
<p><strong>Transition-minimizing scheduling.</strong> The scheduler transitions from prefill to decode only when the CPU KV buffer is full, keeps the GPU KV cache full during decoding by swapping in buffered requests, and switches back to prefill once the whole CPU buffer has been consumed. This minimizes the number of re-shardings while keeping decode batches at the maximum size.</p>
<p><strong>Asynchronous pipelining.</strong> CPU-GPU KV transfers run on a separate prefetcher thread and overlap with computation; KV is kept in CPU memory in a layout that makes these transfers contiguous.</p>""",
                "method_diagrams": [
                    {"title": "Phase timeline with re-sharding", "ascii": """GPU config:   PP=4 (prefill) ......... | TP=4 (decode) ...... | PP=4 ...
work:         [P][P][P][P][P][P][P][P] | [D D D D D D D D D]  | [P][P]
KV:            \\  \\  \\  \\  \\  \\  \\  \\  |  GPU <-- prefetch -- CPU
               '-> CPU KV buffer fills -' (switch when full)
one re-shard per many prefills, decode always at max batch size"""},
                ],
                "results_html": """<p>Hardware is NVIDIA A10 and L4 on AWS (g5.48xlarge, g6.48xlarge) and A100 on GCP, with PCIe 4.0 links at 16 GiB/s and, for A100, NVLink at 600 GiB/s; 80 GiB of CPU memory is allocated per GPU. Models are a 15B Llama 3 variant, CodeLlama-34B and Llama-2-70B in float16, on throughput-oriented workloads; the baseline is vLLM with its best static configuration.</p>
<p>Seesaw improves throughput by up to <strong>1.78x</strong> and <strong>1.36x</strong> on average over vLLM. Gains are largest on PCIe-only machines, where tensor-parallel prefill is most expensive, and smaller on NVLink-connected A100s.</p>""",
                "results_chart": {"title": "Throughput relative to vLLM (abstract)", "unit": "x", "note": "Abstract: up to 1.78x, average 1.36x.",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "Seesaw (avg)", "value": 1.36}, {"label": "Seesaw (max)", "value": 1.78}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Prefill and decode prefer different parallelism, just as DistServe found they prefer different GPUs.</li>
<li>Re-sharding is affordable if transitions are rare; buffering KV in CPU memory makes them rare.</li>
<li>Most useful on commodity GPUs with slow interconnects, a common setting for offline batch inference.</li>
<li>Limitation: targets throughput, not latency; long prefill phases delay first tokens, unsuitable for interactive serving.</li>
</ul>""",
            },
        },
    ],
}
