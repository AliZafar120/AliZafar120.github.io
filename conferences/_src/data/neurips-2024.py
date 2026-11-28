CONF = {
    "conf": "neurips", "year": 2024, "name": "NeurIPS 2024",
    "full_name": "38th Annual Conference on Neural Information Processing Systems",
    "dates": "December 10 to 15, 2024, Vancouver, Canada",
    "url": "https://neurips.cc/virtual/2024/papers.html",
    "status": "held",
    "topics": ["LLM serving", "KV cache", "speculative decoding", "quantization", "attention kernels", "pipeline parallelism"],
    "summary_html": """<p>NeurIPS 2024 accepted more than 4,000 papers, and a visible slice of them were systems papers in disguise: work whose contribution is a faster kernel, a serving runtime or a scheduling policy rather than a new model. The common thread was the cost of long contexts. Prefill latency, KV-cache memory and the memory-bound decode loop each got dedicated attacks: <strong>MInference</strong> (spotlight) cut 1M-token prefill from 30 minutes to 3 by exploiting dynamic sparse attention patterns, <strong>SnapKV</strong> and <strong>KVQuant</strong> shrank the KV cache by eviction and by 3-bit quantization, and <strong>QuaRot</strong> pushed weights, activations and KV cache to 4 bits with Hadamard rotations.</p>
<p>On the kernel side, <strong>FlashAttention-3</strong> (spotlight) rebuilt attention around Hopper's asynchronous Tensor Cores and FP8, reaching 840 TFLOPs/s on H100. Speculative decoding matured into a systems topic: <strong>Sequoia</strong> (spotlight) searched for the optimal draft tree and showed that offloaded 70B decoding on a single L40 can run at 0.6 s per token. Serving-runtime papers also appeared in the main track: <strong>SGLang</strong> introduced RadixAttention for KV-cache reuse across LLM program calls, and <em>Efficient LLM Scheduling by Learning to Rank</em> replaced first-come-first-serve with a learned shortest-job-first approximation inside vLLM.</p>
<p>Compared with 2023, when H2O and Scissorhands introduced KV eviction as a research idea, the 2024 crop measured itself in end-to-end latency and GPU memory on real serving stacks. Training systems were a smaller presence but included <em>Pipeline Parallelism with Controllable Memory</em>, which gave a clean theory of activation memory in pipeline schedules, and a characterization of MoE inference inefficiencies from Meta that introduced dynamic gating and expert buffering.</p>""",
    "papers": [
        {
            "slug": "flashattention-3",
            "title": "FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision",
            "authors": "Jay Shah et al. (Colfax Research, Meta, NVIDIA, Georgia Tech, Princeton University, Together AI)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/7ede97c3e082c6df10a8d6103a2eebd2-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/7ede97c3e082c6df10a8d6103a2eebd2-Paper-Conference.pdf",
            "topics": ["attention kernels"],
            "problem": "FlashAttention-2 was written for Ampere-era GPUs with a synchronous execution model. On the H100 it reached only about 35% of peak Tensor Core throughput while optimized GEMM kernels reach 80 to 85%, because it did not use the Hopper features that hide latency (asynchronous WGMMA and the Tensor Memory Accelerator) and did not use FP8.",
            "solution": "Restructure the fused attention kernel around asynchrony: dedicate producer warps to loading tiles with TMA while consumer warpgroups run matrix multiplies, and reorder the inner loop so the softmax of one block overlaps the GEMMs of the next. Add an FP8 path whose accuracy is protected by block quantization and incoherent (Hadamard) processing.",
            "key_result": "1.5 to 2.0x faster than FlashAttention-2 on H100, reaching up to 840 TFLOPs/s in BF16 (85% utilization) and 1.3 PFLOPs/s in FP8, with FP8 numerical error 2.6x lower than a baseline FP8 attention (from the abstract).",
            "detail": {
                "problem_html": """<p>Attention is the main cost of long-context Transformers because the score matrix grows quadratically in sequence length. FlashAttention fused the whole computation into one kernel so the N by N score matrix never touches HBM, and FlashAttention-2 improved parallelism across the sequence. Both were designed for Ampere.</p>
<p>Hopper changed the execution model. Matrix multiplies are issued as asynchronous warpgroup instructions (WGMMA), bulk tile loads go through the Tensor Memory Accelerator (TMA) without occupying threads, and FP8 Tensor Cores double arithmetic throughput. A kernel written in the old synchronous style leaves all of this idle: the authors measured FlashAttention-2 at about 35% of peak on H100 while cuBLAS GEMM reaches 80 to 85%.</p>
<p>The obstacle is a data dependence. Softmax needs the row maximum of the scores from the first GEMM before the second GEMM can consume the probabilities, and softmax runs on the comparatively slow multi-function units (exponentials) rather than on Tensor Cores. In a naive schedule the Tensor Cores wait for softmax every block. FP8 adds a second obstacle: LLM activations have outlier features, and quantizing them per tensor destroys accuracy.</p>""",
                "method_html": """<p><strong>Producer-consumer warp specialization.</strong> Each thread block splits its warps into a producer group that issues TMA loads of K and V tiles into a circular shared-memory buffer, and consumer warpgroups that run WGMMA on those tiles. Register reallocation (setmaxnreg) moves registers from the producer, which needs few, to the consumers, which need many for accumulators. Synchronization is through hardware barriers, so loads for block j+1 are in flight while block j is being multiplied.</p>
<p><strong>Pingpong scheduling between warpgroups.</strong> Two consumer warpgroups alternate: while one performs its GEMMs on the Tensor Cores, the other performs softmax on the multi-function units. Named barriers force this alternation so the two kinds of units stay busy at the same time.</p>
<p><strong>Intra-warpgroup two-stage pipelining.</strong> Inside one warpgroup the loop is rewritten so that the softmax of score block j runs while the asynchronous WGMMA for block j+1 (QK) and the PV multiply for block j-1 are executing. This breaks the sequential chain GEMM, softmax, GEMM at the cost of a few extra registers.</p>
<p><strong>FP8 path.</strong> WGMMA in FP8 requires operands laid out differently (K-major for V), so the kernel transposes V tiles in shared memory. To preserve accuracy it quantizes Q, K and V per block rather than per tensor, and applies a random orthogonal (Hadamard) transform to Q and K beforehand (incoherent processing), which spreads outliers so the block scales are not dominated by a single feature. The attention output is unchanged because the transform cancels in the dot product.</p>
<p>The backward pass gets the same warp specialization and GEMM-softmax overlap, reaching 1.5 to 1.75x over FlashAttention-2.</p>""",
                "method_diagrams": [
                    {"title": "Warp-specialized pipeline inside one thread block", "ascii": """producer warp:  TMA load K0,V0 | TMA load K1,V1 | TMA load K2,V2 | ...
                   |                |                |
shared memory:  [slot0]----->  [slot1]----->  [slot2]----->  (circular buffer)
                   v                v                v
consumer WG 1:  GEMM QK0  softmax0 GEMM PV0 | GEMM QK2 ...
consumer WG 2:           GEMM QK1  softmax1  GEMM PV1 | ...
                 ^ Tensor Cores busy on WG1 while WG2 runs softmax (pingpong)"""},
                    {"title": "Two-stage softmax/GEMM overlap in one warpgroup", "ascii": """iteration j:   WGMMA  S(j+1) = Q K(j+1)^T   (async, Tensor Cores)
               softmax on S(j)               (multi-function units)
               WGMMA  O += P(j-1) V(j-1)     (async, Tensor Cores)
FlashAttention-2 did: GEMM -> wait -> softmax -> wait -> GEMM"""},
                ],
                "results_html": """<p>Benchmarked on an H100 80GB SXM5 with hidden size 2048, head dimensions 64, 128 and 256, sequence lengths 512 to 16k, against a standard PyTorch implementation, FlashAttention-2, a Triton FlashAttention-2 using Hopper instructions, and NVIDIA's cuDNN attention.</p>
<p>In BF16 the forward pass is 1.5 to 2.0x faster than FlashAttention-2 and up to 3 to 16x faster than standard attention, reaching 840 TFLOPs/s (85% of peak). For sequences of 1k and above it also beats cuDNN. The backward pass is 1.5 to 1.75x faster than FlashAttention-2. The FP8 forward pass reaches 1.3 PFLOPs/s.</p>
<p>An ablation with fixed shape (batch 4, sequence 8448, 16 heads, head dim 128) shows the algorithmic changes alone, warp specialization plus GEMM-softmax pipelining, lift throughput from 570 to 661 TFLOPs. FP8 with block quantization and incoherent processing has 2.6x lower RMS error than per-tensor FP8 attention on inputs with outlier features.</p>""",
                "results_chart": {"title": "Attention speed on H100 relative to FlashAttention-2", "unit": "x", "note": "Abstract and Section 4.1: forward pass 1.5 to 2.0x, backward pass 1.5 to 1.75x; the upper ends are shown.",
                                  "bars": [{"label": "FlashAttention-2", "value": 1.0}, {"label": "FlashAttention-3 forward (up to)", "value": 2.0}, {"label": "FlashAttention-3 backward (up to)", "value": 1.75}]},
                "results_ascii": """H100 forward throughput (TFLOPs/s), head dim 128, long sequences
standard PyTorch   |####                                   ~ far below
FlashAttention-2   |###########################            ~ 35% of peak
FlashAttention-3   |##########################################  840 (85%)
FA-3 FP8           |################################################...  1300""",
                "takeaways_html": """<ul>
<li>Kernel speed on new GPUs comes from matching the hardware's execution model (asynchrony, warp specialization) rather than only from reducing memory traffic.</li>
<li>The softmax dependence is not fundamental: with two-stage pipelining the exponentials hide under the next block's matrix multiply.</li>
<li>FP8 attention is usable only with outlier handling; block scaling plus a Hadamard rotation gave 2.6x lower error than per-tensor FP8.</li>
<li>FlashAttention-3 became the default attention backend for Hopper in vLLM, SGLang and PyTorch; FlashAttention-4 and SageAttention3 later extended the same ideas to Blackwell and FP4.</li>
<li>Limitation: the kernel is Hopper specific and FP8 is forward-pass only in the paper.</li>
</ul>""",
            },
        },
        {
            "slug": "sglang",
            "title": "SGLang: Efficient Execution of Structured Language Model Programs",
            "authors": "Lianmin Zheng et al. (UC Berkeley, Stanford University, Shanghai Jiao Tong University)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/724be4472168f31ba1c9ac630f15dec8-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/724be4472168f31ba1c9ac630f15dec8-Paper-Conference.pdf",
            "topics": ["LLM serving", "KV cache"],
            "problem": "Applications increasingly drive LLMs through programs: agents, few-shot prompts, tree-of-thought, JSON output, multi-turn chat. Inference engines such as vLLM treated every call as independent, discarding the KV cache after each request even when the next call shares most of its prefix, and decoded constrained output one token at a time.",
            "solution": "A Python-embedded language for LLM programs plus a runtime that exploits their structure. RadixAttention keeps finished requests' KV caches in a radix tree with LRU eviction so any shared prefix is reused automatically, a cache-aware scheduler orders requests to raise hit rate, and a compressed finite-state machine decodes several fixed tokens of a constrained grammar in one step.",
            "key_result": "Up to 6.4x higher throughput than state-of-the-art inference systems across agent, reasoning, few-shot, JSON decoding, RAG and multi-turn chat workloads (from the abstract); latency drops by up to 3.7x in the paper.",
            "detail": {
                "problem_html": """<p>By 2024 most LLM usage was no longer a single prompt and a single answer. A ReAct agent issues a chain of calls that share a long system template; a tree-of-thought solver forks many branches from one prefix; a multi-turn chat resends the whole history every turn; a few-shot benchmark prepends the same examples to thousands of questions. The paper calls these <em>LM programs</em>: multiple generation calls with control flow and structured inputs and outputs.</p>
<p>Serving engines optimized throughput and latency without knowing this structure. The KV cache of a request, which holds the attention state for its prompt, was freed when the request finished. The next request with a 90% identical prefix recomputed everything, wasting both prefill compute and memory that could have held more concurrent requests. Prefix sharing existed only as a manual, static feature for a single system prompt.</p>
<p>Structured output had a similar inefficiency. Constrained decoding enforces a regular expression or JSON schema by masking disallowed tokens at each step, so even when the grammar allows exactly one continuation (for example the literal string <code>{"summary": "</code>) the engine spends one full forward pass per token.</p>""",
                "method_html": """<p><strong>Frontend language.</strong> SGLang programs are Python functions using primitives <code>gen</code>, <code>select</code>, <code>extend</code>, <code>fork</code> and <code>join</code>. An interpreter treats the prompt as a stream, submits primitives asynchronously and manages intra-program parallelism; programs can also be traced and compiled.</p>
<p><strong>RadixAttention.</strong> The runtime keeps KV caches of all recent requests in a radix tree keyed by token sequences. A new request walks the tree to find its longest cached prefix and only prefills the remainder; its own KV blocks are inserted as a new branch. Leaves are evicted LRU when GPU memory is needed, and a reference count protects prefixes still in use. Because the tree stores token-prefix paths rather than whole prompts, it captures few-shot sharing, multi-turn history, fork/join branches and agent templates with the same mechanism.</p>
<p><strong>Cache-aware scheduling.</strong> When many requests are waiting, the scheduler sorts them by matched prefix length so requests sharing a prefix are prefilled together and the shared blocks are not evicted between them. The paper shows this reaches 96% of the optimal hit rate on average.</p>
<p><strong>Compressed finite-state machine.</strong> A regular-expression constraint is compiled to an FSM over tokens; chains of states with a single outgoing transition are collapsed so that the engine appends all of those tokens in one decoding step instead of one per step.</p>
<p><strong>API speculative execution.</strong> For closed API models, the interpreter can speculatively ask for a longer generation and reuse it for subsequent <code>gen</code> calls in the same program, cutting round trips.</p>""",
                "method_diagrams": [
                    {"title": "RadixAttention: KV cache shared along a radix tree", "ascii": """root
 |-- "You are a helpful assistant..." (system prompt, KV blocks 0-3)
      |-- "Q: 2+2?"  -> [KV 4]  -> "A: 4"  (turn 1)
      |     |-- "Q: and 3+3?" -> [KV 5,6]   (turn 2 reuses 0-4)
      |-- "Q: capital of France?" -> [KV 7]  (another user, reuses 0-3)
new request: walk tree, longest match = blocks 0-3, prefill only the rest
eviction: LRU on leaves; nodes with running requests are pinned"""},
                    {"title": "Compressed FSM for a JSON schema", "ascii": """regex FSM:   {  "  n  a  m  e  "  :  "  [free text]  "  }
                ^-------- single-path chain --------^
compressed:  [{"name":"] ---(1 step)---> [free text, 1 token/step] --> ["}]
normal engine: one forward pass per token on the fixed part"""},
                ],
                "results_html": """<p>Implemented in PyTorch with FlashInfer and Triton kernels, evaluated mostly on AWS G5 instances with NVIDIA A10G 24GB GPUs (7B on one GPU, larger models with tensor parallelism) plus some A100 80GB runs. Models: Llama-2 7B to 70B, Mixtral 8x7B, LLaVA image and video models, and GPT-3.5 through the API. Baselines: Guidance with llama.cpp, vLLM v0.2.5, and LMQL with Transformers.</p>
<p>Across MMLU, HellaSwag, ReAct and generative agents, tree-of-thought, skeleton-of-thought, LLM-as-judge, JSON decoding, multi-turn chat and a DSPy RAG pipeline, SGLang raises throughput by up to 6.4x and reduces latency by up to 3.7x. Cache hit rates range from 50% to 99%. The gain is smallest for long-output multi-turn chat where decoding dominates and little is shared.</p>""",
                "results_chart": {"title": "Throughput relative to vLLM (best case)", "unit": "x", "note": "Abstract and Section 6.2: up to 6.4x higher throughput; per-benchmark values in Figures 5 to 7.",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "SGLang (best case)", "value": 6.4}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Treat the KV cache as a cache: a radix tree with LRU eviction turns every kind of prefix sharing into one mechanism, with no manual configuration.</li>
<li>Knowing the program structure (fork/join, repeated templates) lets the scheduler order work for cache locality, which a request-at-a-time engine cannot do.</li>
<li>Constrained decoding does not have to be one token per step; the compressed FSM is now standard in structured-output libraries.</li>
<li>SGLang grew into one of the two dominant open-source serving engines; prefix caching became a default feature in vLLM as well.</li>
<li>Limitation: gains depend on prefix sharing in the workload; long independent generations see little benefit.</li>
</ul>""",
            },
        },
        {
            "slug": "sequoia",
            "title": "Sequoia: Scalable and Robust Speculative Decoding",
            "authors": "Zhuoming Chen et al. (Carnegie Mellon University, Together AI, HSE University, Yandex)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/ea1f5f0878d43ff4fb8bf64ef4a2326c-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/ea1f5f0878d43ff4fb8bf64ef4a2326c-Paper-Conference.pdf",
            "topics": ["speculative decoding", "LLM serving"],
            "problem": "Tree-based speculative decoding verifies many candidate tokens per target-model pass, but existing hand-made tree shapes (k independent chains, full k-ary trees) stop yielding more accepted tokens as the tree grows, and existing sampling-verification schemes lose acceptance at low temperature because the draft can resample the same wrong token. This leaves the large speculation budgets of memory-bound settings such as offloading unused.",
            "solution": "Formulate tree construction as an optimization over the expected number of accepted tokens and solve it exactly with dynamic programming from measured acceptance rates; verify with sampling without replacement so a rejected draft token is never proposed again at that position; and choose tree size and depth per hardware from a cost model.",
            "key_result": "Up to 4.04x, 3.73x and 2.27x faster decoding for Llama2-7B, Llama2-13B and Vicuna-33B on an A100, and 0.60 s per token for offloaded Llama3-70B-Instruct on a single L40, 9.5x faster than DeepSpeed-Zero-Inference (from the abstract).",
            "detail": {
                "problem_html": """<p>Generating one token requires reading every parameter of the model, so at small batch sizes decoding is bound by memory bandwidth and the arithmetic units sit idle. The imbalance is extreme when weights are offloaded to CPU memory: a single token of a 70B model on an L40 takes about 5.7 s with DeepSpeed-Zero-Inference, the same time it takes to process a prompt of thousands of tokens.</p>
<p>Speculative decoding fills that idle compute. A small draft model proposes tokens, the target verifies them in one forward pass, and the output distribution is preserved. Tree variants such as SpecInfer propose a tree of alternatives so each position has several candidates. But the authors observe that the expected number of accepted tokens for k independent sequences is bounded no matter how large k grows, and full k-ary trees waste budget on deep unlikely branches. The verification budget that offloading makes available (hundreds of tokens per pass) could not be converted into speedup.</p>
<p>Robustness is the second gap. SpecInfer and SpecTr sample draft tokens with replacement; at temperature near zero the draft keeps proposing its single favourite token, and if the target rejects it the remaining tree positions are wasted. Top-k verification fails at the other end, at high temperature.</p>""",
                "method_html": """<p><strong>Optimal tree by dynamic programming.</strong> Sequoia first measures an acceptance-rate vector: the probability that the i-th sample from the draft at a position is accepted, given the previous i-1 were rejected. For a given tree size n and depth d, the expected number of accepted tokens of a tree is a sum over nodes of the product of acceptance probabilities along the path. The authors show the optimal tree can be built recursively, child subtree by child subtree, and compute it with a dynamic program over (size, depth). The resulting trees are wide near the root and narrow deeper down, and their expected yield keeps growing roughly logarithmically with size instead of saturating.</p>
<p><strong>Sampling without replacement.</strong> At each node the draft's children are sampled without replacement from the draft distribution; after a rejection the target's residual distribution is renormalized and the next child is tried. This keeps the exact target output distribution while guaranteeing the draft never repeats a rejected token, which fixes the low-temperature failure of SpecInfer and the high-temperature failure of top-k.</p>
<p><strong>Hardware-aware tree size.</strong> Verifying n tokens costs t(n), measured on the target hardware (nearly flat until the GPU saturates, then rising). Sequoia picks the (n, d) that maximizes accepted tokens per second, G(n,d) divided by t(n) plus draft time, so an A100 uses trees of 128 tokens while an offloaded L40 uses 768.</p>
<p>The implementation runs on Hugging Face Transformers with CUDA graphs, since the tree shape is fixed in advance.</p>""",
                "method_diagrams": [
                    {"title": "Tree shapes and their accepted-token yield", "ascii": """k independent chains      full 3-ary tree           Sequoia (DP optimal)
o-o-o-o-o                  o                          o
o-o-o-o-o                 /|\\                     / / | \\ \\
o-o-o-o-o                o o o                     o o  o  o  o
o-o-o-o-o              / | \\ ...                  /|   |
                      o  o  o                     o o   o
yield saturates        budget wasted deep          yield grows ~ log(size)"""},
                    {"title": "One decoding step with offloaded 70B target", "ascii": """draft (8B on GPU): build 768-token tree  ---->  target (70B, weights
                  with sampling without                  streamed from CPU)
                  replacement                          verify tree in ONE pass
                                                   <----  accept ~11.7 tokens
L40 offloading: 5.7 s per pass either way, so 1 token/pass -> 11.7 tokens/pass"""},
                ],
                "results_html": """<p>On-device experiments pair JackFram-Llama-68M or Sheared-Llama-1.3B drafts with Llama2-7B, Llama2-13B and Vicuna-33B targets on an A100 80GB (and an L40); offloading experiments pair Llama2-7B-chat with Llama2-70B-chat and Llama3-8B-Instruct with Llama3-70B-Instruct on a single L40 with PCIe 4. Datasets: C4, OpenWebText, CNN DailyMail, MT Bench, at temperatures 0 and 0.6. Baselines: SpecInfer with 5x8 trees (on device) and 16x48 trees (offloading), and DeepSpeed-Zero-Inference for offloaded incremental decoding.</p>
<p>On the A100, Sequoia reaches up to 4.04x speedup over incremental decoding for Llama2-7B (5.08 tokens per step), 1.05 to 1.34x better than SpecInfer. In offloading, Llama3-70B-Instruct decodes at 0.60 s per token versus 5.7 s for DeepSpeed-Zero-Inference, a 9.5x speedup with 11.68 tokens accepted per step; SpecInfer with a 16x48 tree gets 7.0x. Ablations show the Sequoia tree yields up to 33% more tokens per step than 16 independent sequences at tree size 512, and the sampling scheme gives up to 1.65x over SpecInfer and 1.27x over top-k across temperatures.</p>""",
                "results_chart": {"title": "Offloaded Llama3-70B-Instruct decoding speedup on one L40 (MT Bench, T=0)", "unit": "x", "note": "Table 2: incremental decoding with DeepSpeed-Zero-Inference is 5.7 s/token; SpecInfer 16x48 tree 7.0x; Sequoia (768, 18) tree 9.5x, 0.60 s/token.",
                                  "bars": [{"label": "DeepSpeed-Zero-Inference", "value": 1.0}, {"label": "SpecInfer (16x48 tree)", "value": 7.0}, {"label": "Sequoia (768-node tree)", "value": 9.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The shape of the speculation tree matters as much as the draft model; an optimal tree keeps paying off as the budget grows, hand-made shapes do not.</li>
<li>Sampling without replacement is the robust verification rule: it never retries a rejected token and keeps the exact output distribution at any temperature.</li>
<li>Speculation budget should be set from measured hardware cost: offloading tolerates trees of hundreds of tokens, an A100 saturates near 128.</li>
<li>Later work (MagicDec, TriForce, EAGLE-2's dynamic trees) built on the idea of budget-aware tree construction; the acceptance-rate-vector model is reused widely.</li>
<li>Limitation: the tree is static per (model pair, hardware) and the evaluation is at batch size 1.</li>
</ul>""",
            },
        },
        {
            "slug": "minference",
            "title": "MInference 1.0: Accelerating Pre-filling for Long-Context LLMs via Dynamic Sparse Attention",
            "authors": "Huiqiang Jiang et al. (Microsoft Research, University of Surrey)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/5dfbe6f5671e82c76841ba687a8a9ecb-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/5dfbe6f5671e82c76841ba687a8a9ecb-Paper-Conference.pdf",
            "topics": ["long-context serving", "attention kernels"],
            "problem": "Prefilling a 1M-token prompt with an 8B model takes about 30 minutes on a single A100, and over 90% of that is attention. Attention matrices are highly sparse, but which entries matter changes with the input, so fixed sparse patterns (Longformer, BigBird, StreamingLLM) lose accuracy on long-context LLMs unless the model is retrained.",
            "solution": "Classify every attention head offline into one of three sparse shapes observed in long-context models (A-shape, vertical-slash, block-sparse), then at inference estimate the concrete sparse index for each head from a cheap partial attention computation and run custom GPU kernels for that pattern. No retraining is needed.",
            "key_result": "Prefill latency reduced by up to 10x on an A100 for 1M-token prompts (30 minutes to 3 minutes for LLaMA-3-8B) while maintaining accuracy on InfiniteBench, RULER, PG-19 and Needle in a Haystack (from the abstract).",
            "detail": {
                "problem_html": """<p>Long-context models (128K to 1M tokens) make the prefill stage the bottleneck for time to first token. The authors show LLaMA-3-8B on one A100 needs 3 minutes to prefill a 300K prompt and 30 minutes for 1M, with attention responsible for more than 90% of the time because its cost is quadratic in length while the FFN cost is linear.</p>
<p>Attention is known to be sparse: in their measurements the top 4096 of a million keys capture over 96% of the attention mass for a head. But the positions of those keys depend on the prompt, so static masks fail, and earlier dynamic-sparse methods estimate the pattern using low-rank projections whose overhead is itself large at these lengths. The engineering question is how to find the right sparse index cheaply enough that the saved attention FLOPs are not spent on prediction.</p>""",
                "method_html": """<p><strong>Three head patterns.</strong> Studying attention matrices of long-context LLMs, the authors find each head consistently exhibits one of three spatial shapes: <em>A-shape</em> (attention to the first tokens plus a local window, the StreamingLLM pattern), <em>vertical-slash</em> (a few key columns that every query attends to, plus diagonals at fixed relative offsets), and <em>block-sparse</em> (dense attention concentrated in a small number of blocks whose positions vary).</p>
<p><strong>Offline kernel-aware search.</strong> For each head, a calibration pass picks the pattern and its budget (number of vertical lines, slashes or blocks) that best recovers the full attention output for a fixed FLOP target, using the real kernel cost rather than a count of nonzeros. This runs once per model.</p>
<p><strong>Online index estimation.</strong> At inference the pattern is fixed but the indices are computed per prompt. For vertical-slash heads, attention between the last 64 queries and all keys is computed and used to pick the strongest vertical columns and diagonal offsets for the whole matrix. For block-sparse heads, queries and keys are mean-pooled in blocks of 64, a block-level attention map is computed, and the top blocks are selected. A-shape needs no estimation.</p>
<p><strong>Sparse kernels.</strong> Three kernels, built on FlashAttention, Triton and the PIT dynamic sparse compiler, consume these indices: vertical-slash attention gathers the selected columns and diagonals, block-sparse attention loops only over selected 64x64 blocks. The approach removes about 95% of attention FLOPs in prefill; decoding stays dense.</p>""",
                "method_diagrams": [
                    {"title": "The three sparse attention shapes (keys along x, queries down y)", "ascii": """A-shape            vertical-slash         block-sparse
##                 #  |    /               ##
##.                #  |   /                ##   ##
## .               #  |  /                      ##
##  .              #  | /   ...          ##
##   ...           #  |/                 ##        ##
first tokens +     few global columns     a few dense blocks,
local window       + fixed diagonals      positions vary by prompt"""},
                    {"title": "Per-head pipeline at prefill time", "ascii": """offline:  calibrate head h  ->  pattern(h), budget(h)      (once per model)
online:   Q,K of prompt --> cheap estimate (last 64 queries, or 64x64 pooling)
                        --> sparse index for head h
                        --> pattern-specific kernel (PIT / Triton / FlashAttn)
                        --> attention output, ~5% of dense FLOPs"""},
                ],
                "results_html": """<p>Evaluated on LLaMA-3-8B-Instruct-1M (Gradient), GLM-4-9B-1M and Yi-9B-200K, with Needle in a Haystack also on Phi-3-Mini-128K and Qwen2-7B-128K, using greedy decoding and bfloat16 on a single A100. Benchmarks: InfiniteBench (average context 214K tokens), RULER (4K to 128K), Needle in a Haystack up to 1M, and PG-19 language modeling up to 100K. Baselines: StreamingLLM and its dilated and strided variants, InfLLM, and a static-index version of the method.</p>
<p>MInference matches or slightly exceeds full attention on InfiniteBench and keeps RULER effective context windows of 32K and 64K for LLaMA-3-8B-262K and GLM-4-9B-1M, while StreamingLLM-style baselines fail retrieval tasks. On latency, prefill for a 1M-token prompt drops from 30 minutes to 3 minutes on one A100, up to 10x, with the online index estimation adding only a small overhead.</p>""",
                "results_chart": {"title": "Prefill latency for a 1M-token prompt, LLaMA-3-8B on one A100", "unit": "minutes", "note": "Abstract and Section 1: full attention about 30 minutes, MInference about 3 minutes (up to 10x).",
                                  "bars": [{"label": "Full attention (FlashAttention)", "value": 30.0}, {"label": "MInference", "value": 3.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Attention sparsity in long-context LLMs is dynamic in position but static in shape per head; fixing the shape offline and estimating positions online is the cheap middle ground.</li>
<li>Pattern search should account for kernel cost, not nonzero count, or the chosen sparsity will not translate into speed.</li>
<li>Training-free: the method applies to released checkpoints, which made it immediately usable.</li>
<li>Follow-ups (MMInference for multimodal, SeerAttention, FlashPrefill, XAttention) refined pattern prediction; chunked-prefill serving later exposed new overheads that CompactAttention (NeurIPS 2026) addresses.</li>
<li>Limitation: prefill only; the decode phase and KV memory are untouched.</li>
</ul>""",
            },
        },
        {
            "slug": "kvquant",
            "title": "KVQuant: Towards 10 Million Context Length LLM Inference with KV Cache Quantization",
            "authors": "Coleman Hooper et al. (UC Berkeley)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/028fcbcf85435d39a40c4d61b42c99a4-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/028fcbcf85435d39a40c4d61b42c99a4-Paper-Conference.pdf",
            "topics": ["KV cache", "quantization"],
            "problem": "For long contexts the KV cache, not the weights, dominates inference memory (LLaMA-7B at 128K tokens caches far more activation than parameters). Existing KV quantization kept acceptable accuracy only at 4 bits and above because keys have outlier channels, RoPE scrambles those outliers, and uniform integer grids waste levels.",
            "solution": "Quantize keys per channel and before the rotary embedding is applied (RoPE is then applied on the fly after dequantization), values per token; derive per-layer non-uniform datatypes from a sensitivity-weighted k-means on calibration data; and store the rare outlier values of each vector separately in a sparse format.",
            "key_result": "Under 0.1 perplexity degradation at 3-bit on Wikitext-2 and C4 across LLaMA, Llama-2, Llama-3 and Mistral; LLaMA-7B serves 1M tokens on one A100-80GB and 10M on 8 GPUs; custom kernels up to about 1.7x faster than fp16 matrix-vector multiplication (from the abstract).",
            "detail": {
                "problem_html": """<p>Small-batch LLM decoding is bound by memory traffic, and the traffic has two sources: weights and the KV cache. The paper's Figure 1 makes the point for LLaMA-7B: at 512 tokens the weights dominate, at 128K tokens the KV cache does. Batched serving multiplies the cache by the batch size. Weight quantization alone therefore stops helping at long contexts.</p>
<p>Quantizing the cache below 4 bits had failed for structural reasons. Keys contain a few channels with much larger magnitude than the rest, so a per-token scale is set by the outlier and crushes everything else. The rotary positional embedding mixes pairs of channels with position-dependent rotations, which makes the outlier channels inconsistent from token to token. Uniform integer grids place levels where no values live, and even a good grid is distorted by a handful of extreme values per vector.</p>""",
                "method_html": """<p><strong>Per-channel, pre-RoPE key quantization.</strong> Keys are quantized along the channel dimension (one scale per channel, shared across tokens), which isolates the outlier channels. To make the channel statistics stable, keys are quantized before RoPE; the rotation is applied to the dequantized key inside the attention kernel, which is cheap because it is an elementwise operation fused into the matrix-vector product. Values, whose outliers are not channel-aligned, are quantized per token as before.</p>
<p><strong>Non-uniform quantization (NUQ).</strong> Instead of a uniform or NormalFloat grid, the signposts for each layer are obtained offline by k-means on calibration activations, weighted by a Fisher-information sensitivity so that levels are placed where errors would hurt the model most. The result is a lookup-table datatype per layer, usable at 4, 3 and 2 bits.</p>
<p><strong>Dense-and-sparse per vector.</strong> About 1% of values per vector are outliers; they are removed from the quantization range and stored in fp16 in a sparse (CSR-style) layout. The dense low-bit grid then covers a much tighter range. The paper also keeps the first token (the attention sink) in higher precision.</p>
<p><strong>Kernels.</strong> Custom CUDA kernels perform the quantized key and value matrix-vector products, including dequantization through the lookup table, the fused RoPE, and the sparse outlier contribution, so compression also speeds up the memory-bound attention step.</p>""",
                "method_diagrams": [
                    {"title": "Where KVQuant intervenes in the attention path", "ascii": """                 K (pre-RoPE)                       V
                 | per-CHANNEL scale                 | per-TOKEN scale
                 | NUQ 3-bit LUT + 1% fp16 outliers  | NUQ 3-bit + outliers
                 v                                   v
   cache:  [dense codes][sparse outliers]      [dense codes][sparse outliers]
                 |                                   |
   kernel: dequant -> apply RoPE -> q.K^T      dequant -> softmax(.)V
  baseline: K quantized per token AFTER RoPE (outlier channels smeared)"""},
                ],
                "results_html": """<p>Perplexity on Wikitext-2 and C4 for LLaMA 7B to 65B, Llama-2 7B to 70B, Llama-3 8B and 70B, and Mistral-7B, against uniform and NormalFloat quantization without grouping and against the grouped configurations used by Atom and FlexGen, with 16 calibration samples of 2K tokens. Long-context tests use LLaMA-2-7B-32K and the Llama-2-70B-32K LongLoRA model on perplexity versus context length, passkey retrieval and LongBench, with KIVI as a reference.</p>
<p>With outliers, 4-bit quantization loses under 0.02 perplexity, 3-bit under 0.1 and 2-bit under 0.5 on Wikitext-2 across all models, while shrinking the cache by 3.7x, 4.8x and 6.9x respectively. Passkey retrieval accuracy is preserved at 32K, and the 3-bit configuration beats KIVI at matched compression on LongBench. The kernels deliver up to about 1.7x speedup over fp16 matrix-vector products for LLaMA-7B, and the memory savings allow 1M-token contexts on one A100-80GB and 10M on an 8-GPU node.</p>""",
                "results_chart": {"title": "KV cache compression versus fp16 at matched accuracy", "unit": "x smaller", "note": "Section 4.1: 4-bit, 3-bit and 2-bit KVQuant with 1% outliers give 3.7x, 4.8x and 6.9x memory savings with under 0.02, 0.1 and 0.5 perplexity loss on Wikitext-2.",
                                  "bars": [{"label": "fp16 cache", "value": 1.0}, {"label": "KVQuant 4-bit", "value": 3.7}, {"label": "KVQuant 3-bit", "value": 4.8}, {"label": "KVQuant 2-bit", "value": 6.9}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Keys and values have different statistics: quantize keys per channel and values per token, and do keys before RoPE so channel outliers stay aligned.</li>
<li>A tiny sparse set of outliers (about 1%) is what lets the dense grid go to 3 or 2 bits.</li>
<li>Sensitivity-weighted non-uniform grids beat both int and NormalFloat for activations.</li>
<li>KVQuant's pre-RoPE and per-channel ideas appear in later systems such as QServe and in quantized KV support of serving engines; KIVI, ZipCache and Coupled Quantization explored neighbouring designs the same year.</li>
<li>Limitation: the dense-and-sparse format complicates kernels and batching, and speedups were measured at batch size 1.</li>
</ul>""",
            },
        },
        {
            "slug": "quarot",
            "title": "QuaRot: Outlier-Free 4-Bit Inference in Rotated LLMs",
            "authors": "Saleh Ashkboos et al. (ETH Zurich, EPFL, Microsoft Research, IST Austria)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/b5b939436789f76f08b9d0da5e81af7c-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/b5b939436789f76f08b9d0da5e81af7c-Paper-Conference.pdf",
            "topics": ["quantization", "LLM serving"],
            "problem": "Running the whole forward pass in 4-bit integer arithmetic would make prefill up to 4x cheaper than FP16, but activations contain outlier channels that uniform 4-bit quantization cannot represent. Prior methods kept outlier channels in higher precision, which needs mixed-precision kernels and calibration, or stopped at 8 bits.",
            "solution": "Exploit computational invariance: multiply the residual stream by a random Hadamard matrix and fold the inverse into adjacent weight matrices so the network computes the same function but its hidden states have no outliers. Apply additional online Hadamard transforms inside attention and before the down-projection so keys, values and FFN inputs are also outlier free, then quantize weights, activations and KV cache to 4 bits with plain integer GEMMs.",
            "key_result": "4-bit LLaMA2-70B loses at most 0.47 WikiText-2 perplexity and keeps 99% of zero-shot accuracy; 6- and 8-bit models are lossless with round-to-nearest and no calibration (from the abstract); the paper reports up to 3.33x prefill speedup and 3.89x decode memory saving on LLaMA2-70B.",
            "detail": {
                "problem_html": """<p>Prefill is compute bound, so the way to speed it up is lower-precision arithmetic: INT4 Tensor Core throughput is four times FP16. That requires quantizing activations as well as weights, and activations are the hard part. A few hidden-state channels carry values orders of magnitude larger than the rest (Figure 1 of the paper shows this at the FFN input of LLaMA2-7B). A per-token 4-bit scale set by those channels leaves almost no resolution for the others.</p>
<p>Existing 4-bit activation methods (Atom, QUIK) identified outlier channels from calibration data and kept them in INT8 or FP16, which means mixed-precision matrix multiplies, channel reordering, and a dependence on the calibration set. SmoothQuant's per-channel scaling works at 8 bits but not at 4. The KV cache has the same outlier problem in keys and values, and was usually left in 16 bits.</p>""",
                "method_html": """<p><strong>Offline rotation of the residual stream.</strong> Transformer blocks with RMSNorm are invariant to an orthogonal transform Q applied to the residual: if every weight that reads from the residual is multiplied by Q and every weight that writes to it by Q transposed, the output is identical (the SliceGPT observation). QuaRot chooses Q as a randomized Hadamard matrix. Multiplying by a Hadamard spreads each outlier channel's energy across all channels, so the rotated hidden states have a flat, near-Gaussian profile. This is done once to the checkpoint, with no runtime cost.</p>
<p><strong>Online Hadamard transforms.</strong> Two places cannot be fixed offline. The input to the FFN down-projection and the attention output are outlier-prone and are produced inside the block, so a fast Walsh-Hadamard transform is applied on the fly (cost O(d log d), negligible next to the GEMM) with its inverse folded into the following weight. For the KV cache, a per-head Hadamard is applied to queries and keys (the transform cancels in the dot product) and to values with the inverse folded into the output projection, which makes keys and values quantizable to 4 bits.</p>
<p><strong>Quantization.</strong> Weights are quantized with GPTQ (or round-to-nearest at 6 and 8 bits), activations per token with a clipping ratio of 0.9, and the KV cache with group size 128. All matrix multiplies then run in INT4 with INT32 accumulation through CUTLASS kernels, with no channels left in higher precision.</p>""",
                "method_diagrams": [
                    {"title": "Hadamard rotation folded into the weights", "ascii": """before:  x --RMSNorm--> [W_in] -> act -> [W_out] --(+)--> x'
          x has outlier channels  ->  4-bit activations fail

after:   x H --RMSNorm--> [H^T W_in] -> act -> [W_out H] --(+)--> x' H
          same function (H orthogonal), but x H is flat: no outliers
          online H before down_proj and inside attention for K and V"""},
                    {"title": "4-bit data path of one QuaRot block", "ascii": """INT4 x  -> INT4 GEMM (CUTLASS, INT32 acc) -> FP16 softmax/norm -> quantize
KV cache: K,V rotated per head -> 4-bit, group 128 -> dequant in FlashInfer
weights: GPTQ INT4 (or RTN at 6/8 bit, no calibration)"""},
                ],
                "results_html": """<p>Accuracy is measured on WikiText-2 perplexity and six zero-shot tasks (PIQA, WinoGrande, HellaSwag, LAMBADA, ARC-easy and ARC-challenge) for LLaMA-2 7B, 13B and 70B, with GPTQ calibration on 128 WikiText-2 samples; Llama-3 results are in the appendix. Baselines are 4-bit SmoothQuant, OmniQuant, QUIK with all layers in 4 bits, and Atom with matched group sizes. Performance is measured with CUTLASS INT4 kernels on an RTX 3090 for a single transformer block.</p>
<p>QuaRot's 4-bit weights, activations and KV cache (W4A4KV4) lose at most 0.63 perplexity (0.47 on 70B) and at most 4.18% average zero-shot accuracy (1.09% on 70B), better than all prior 4-bit work and without any higher-precision channels. Prefill speedup over FP16 at sequence length 2048 is 1.97 to 2.16x for the 7B block and up to 3.33x for the 70B block as batch size grows; peak decode memory drops by up to 3.89x (3.63x shown in Figure 4) thanks to the 4-bit KV cache. At 6 and 8 bits, round-to-nearest without calibration is lossless.</p>""",
                "results_chart": {"title": "Prefill speedup of INT4 QuaRot over FP16 (RTX 3090, seq 2048, one block)", "unit": "x", "note": "Section 5.2 and Figure 4: 1.97 to 2.16x on LLaMA2-7B and up to 3.33x on LLaMA2-70B depending on batch size.",
                                  "bars": [{"label": "FP16", "value": 1.0}, {"label": "QuaRot LLaMA2-7B (up to)", "value": 2.16}, {"label": "QuaRot LLaMA2-70B (up to)", "value": 3.33}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Outliers are a basis problem, not a data problem: an orthogonal rotation that leaves the network function unchanged removes them without any mixed precision.</li>
<li>Hadamard transforms are cheap enough to apply online where a weight fold is impossible (down-projection, attention), which is what makes the KV cache quantizable too.</li>
<li>Uniform INT4 for everything means standard Tensor Core GEMMs, which is why the speedups are real rather than theoretical.</li>
<li>SpinQuant (learned rotations), QServe and FlashAttention-3's FP8 incoherent processing all build on the rotation idea; rotations are now standard in low-bit LLM deployment.</li>
<li>Limitation: accuracy loss is still noticeable for the 7B model, and the kernels were measured on one block of a consumer GPU.</li>
</ul>""",
            },
        },
        {
            "slug": "snapkv",
            "title": "SnapKV: LLM Knows What You are Looking for Before Generation",
            "authors": "Yuhong Li et al. (University of Illinois Urbana-Champaign, Cohere, Princeton University)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/28ab418242603e0f7323e54185d19bde-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/28ab418242603e0f7323e54185d19bde-Paper-Conference.pdf",
            "topics": ["KV cache", "long-context serving"],
            "problem": "Long prompts (documents, chat histories, codebases) leave a KV cache that grows linearly with prompt length, raising per-step decoding latency and memory and limiting batch size. Earlier eviction methods targeted tokens generated during decoding and were not evaluated on prompt-heavy long-context workloads.",
            "solution": "Observe that each attention head attends to a stable subset of prompt positions throughout generation, and that this subset is already visible from the attention of the last few prompt tokens. SnapKV uses that observation window at the end of the prompt to vote for important positions per head, pools the votes to keep clusters of neighbouring tokens, and keeps only those positions plus the window.",
            "key_result": "At 16K-token inputs, 3.6x faster generation and 8.2x better memory efficiency than the baseline with comparable accuracy on 16 long-sequence datasets, and up to 380K context tokens on a single A100-80GB (from the abstract).",
            "detail": {
                "problem_html": """<p>In many applications the prompt is far longer than the answer: summarize this report, answer a question about this codebase, continue this multi-turn chat. Every decoding step reads the entire KV cache of that prompt, so per-token latency grows linearly with prompt length, and the cache occupies memory that could hold other requests. The paper measures the baseline LWM-Text-Chat-1M running out of memory beyond 16K tokens at batch size 2 on an A100-80GB.</p>
<p>Earlier eviction work such as H2O and StreamingLLM dropped tokens as generation proceeds, mostly from the generated portion, and was tested on short prompts. The open question was whether the prompt's own cache can be compressed safely before generation starts, when the model has not yet produced a single answer token to reveal what it needs.</p>""",
                "method_html": """<p><strong>Observation.</strong> The authors measure, for many prompts, the overlap between the prompt positions a head attends to during generation and those it attends to from a short window at the end of the prompt. The overlap is high and stable across the generated sequence: the heads have already decided what matters before the first output token. The pattern is per head and differs between heads.</p>
<p><strong>Voting from the observation window.</strong> After prefill, SnapKV takes the last 16 prompt tokens (the observation window) and, for each head, sums their attention weights over all earlier prompt positions. Positions with the highest aggregated weight are candidates for retention.</p>
<p><strong>Pooling for clusters.</strong> Keeping isolated high-scoring tokens breaks the local context around them and hurts retrieval of exact spans. SnapKV applies 1D max pooling (kernel size 5) over the vote scores before selecting the top positions, so neighbours of important tokens survive with them. The top positions per head, up to a fixed budget (for example 1024 or 2048 per head), are selected.</p>
<p><strong>Compressed cache.</strong> The selected prompt KV entries are gathered and concatenated with the observation window's own KV entries to form the new cache, which stays fixed for the rest of generation. Nothing is fine-tuned and the change is a few dozen lines in a Hugging Face model; the method composes with other tricks such as parallel decoding.</p>""",
                "method_diagrams": [
                    {"title": "SnapKV compression after prefill", "ascii": """prompt KV (per head):  [t0 t1 t2 ...................... t_{n-16} ... t_n]
                                                         ^ observation window
attention of window -> vote scores over t0..t_{n-17}:  . . ### . . ##### . .
max-pool (k=5)      -> keeps clusters, not isolated spikes
top-k positions     -> [t5 t6 t7 | t40..t44 | ...] + window KV
decode steps read the compressed cache only; size independent of n"""},
                ],
                "results_html": """<p>Experiments use LWM-Text-Chat-1M (7B, 1M context) for a Needle-in-a-Haystack pressure test and speed benchmarks on an A100-80GB, Mistral-7B-Instruct-v0.2 for ablations on LongEval-Lines, and LongBench for accuracy across 16 datasets, with and without SnapKV at budgets such as 1024 and 2048 per head.</p>
<p>With a 1024-entry budget, SnapKV retrieves needles across a 380K-token haystack, a 380x compression. In the speed test with a 2048 budget and 512 generated tokens, baseline decoding latency grows linearly with input length and exceeds 100 ms per token at 16K with batch size 2, while SnapKV stays flat under 40 ms (about 3.6x); at batch size 2 the baseline runs out of memory past 16K tokens whereas SnapKV reaches 131K (about 8.2x). Pooling is shown to be essential for retrieval accuracy in noisy contexts, and LongBench scores stay close to the full cache.</p>""",
                "results_chart": {"title": "Decoding latency at 16K input, batch size 2, LWM-Text-Chat-1M on A100-80GB", "unit": "ms/token (approx.)", "note": "Section 5.1.2 and Figure 7: baseline exceeds 100 ms per token, SnapKV stays below 40 ms (about 3.6x); values are the stated bounds.",
                                  "bars": [{"label": "Baseline (full prompt KV)", "value": 100.0}, {"label": "SnapKV (2048 budget)", "value": 40.0}]},
                "results_ascii": """decode latency vs prompt length (batch 2, A100)
baseline |          /        -> OOM past 16K
         |        /
         |      /
SnapKV   |______________________________  flat, cache size fixed
         +------------------------------>  prompt tokens (to 131K)""",
                "takeaways_html": """<ul>
<li>The prompt tells you what the model will look at: the attention of the last few prompt tokens predicts the important positions for the whole generation.</li>
<li>Compress clusters, not points; pooling before selection is what preserves exact-span retrieval.</li>
<li>Because the compressed cache has fixed size, decode latency and memory become independent of prompt length.</li>
<li>SnapKV became the standard baseline for prompt KV compression (PyramidKV, Ada-KV and KVzip all compare against it); KVzip later showed its query-dependence hurts when one cache serves many questions.</li>
<li>Limitation: selection depends on the final window, so information needed by a later, different question may be evicted.</li>
</ul>""",
            },
        },
        {
            "slug": "llm-ltr-scheduling",
            "title": "Efficient LLM Scheduling by Learning to Rank",
            "authors": "Yichao Fu et al. (UC San Diego, Tsinghua University, Snowflake, UC Berkeley)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/6c8985579293e0209bdaa4f21bb1d237-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/6c8985579293e0209bdaa4f21bb1d237-Paper-Conference.pdf",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "LLM serving systems schedule requests first-come-first-serve because the output length of a request is unknown in advance. Under load, one long generation blocks many short ones (head-of-line blocking), inflating average and tail latency, even though shortest-job-first is known to minimize average latency.",
            "solution": "Exact lengths are not needed, only their order. Train a small model (OPT-125M) with a listwise learning-to-rank loss to rank a batch of incoming prompts by expected output length, measure schedule quality with Kendall's Tau against the oracle shortest-job-first order, and schedule by predicted rank at every iteration in vLLM, with a starvation-prevention promotion rule.",
            "key_result": "2.8x lower latency in chatbot serving and 6.5x higher throughput in synthetic data generation compared with the state-of-the-art serving system (from the abstract).",
            "detail": {
                "problem_html": """<p>A serving engine such as vLLM admits requests in arrival order. The paper's toy example makes the cost concrete: with throughput of one token per second, a 10-token request arriving before a 2-token and a 1-token request gives per-token latencies of 1, 6 and 13 seconds (average 6.67), while serving the short ones first gives 1.3, 1.5 and 1 (average 1.27), a 5.3x difference. In real traces the generated lengths vary by two orders of magnitude, so head-of-line blocking is severe under load.</p>
<p>Shortest-job-first and shortest-remaining-time-first fix this but need the job lengths. Prior attempts predicted the exact output length with a regression or classification model, or made the LLM itself guess (Perception Only), and the predictions were noisy enough that the resulting schedules did not approach SJF. Multi-level feedback queues (FastServe) approximate SRTF without prediction but add preemption and KV-cache swapping overhead.</p>""",
                "method_html": """<p><strong>Rank, not length.</strong> The authors argue that SJF only needs a correct ordering. They propose Kendall's Tau between a predicted ordering and the oracle (true lengths) as the schedule quality metric and show empirically that higher Tau translates to lower latency and higher throughput, which turns scheduler design into a ranking problem.</p>
<p><strong>Learning-to-rank predictor.</strong> A small OPT-125M (OPT-350M for the 70B target) reads each prompt and emits a score. It is trained on 10k prompts with the ListMLE listwise loss so that scores reproduce the ordering of true generation lengths within a batch, rather than the lengths themselves. Inference on a batch of new prompts costs a negligible fraction of an LLM step.</p>
<p><strong>Ranking scheduler.</strong> At every iteration, new arrivals are scored in a batch and appended to the queue, the queue is sorted by (priority, score), and the running batch is filled from the front. To avoid starving long requests, a request that waits beyond a threshold is promoted to high priority for a quantum of iterations and then demoted. The scheduler is about 500 lines on top of vLLM and works for both online chat (minimize latency) and offline batch generation (maximize throughput).</p>""",
                "method_diagrams": [
                    {"title": "Per-iteration ranking scheduler", "ascii": """new requests --> [OPT-125M ranker] --> score per prompt (lower = shorter)
                                          |
waiting queue:  sort by (priority, score) ---> fill running batch
                                          |
starvation guard: waited > threshold ? promote for Q iterations, then demote
FCFS:  R0(10 tok) R1(2) R2(1)      ->  avg 6.67 s/token
rank:  R2(1) R1(2) R0(10)          ->  avg 1.27 s/token"""},
                ],
                "results_html": """<p>Testbed: a DGX server with 8 A100 40GB GPUs; Llama-3 8B on one GPU and Llama-3 70B with 8-way tensor parallelism, FP16/BF16; workloads sampled from ShareGPT and LMSYS-Chat-1M (10k prompts for serving, 10k for training the ranker), sampling at temperature 1.0. Baselines on vLLM v0.4.1: FCFS, a multi-level feedback queue with chunked prefill, Perception Only, and a length classifier with the same OPT backbone.</p>
<p>The ranking scheduler attains the highest Kendall's Tau and the best end-to-end numbers: up to 2.8x lower p90 per-token latency for chatbot serving and 6.5x higher request throughput for offline synthetic data generation, with predictor overhead that is negligible relative to an LLM iteration.</p>""",
                "results_chart": {"title": "Improvement over FCFS in vLLM", "unit": "x", "note": "Abstract and Section 5: 2.8x lower p90 latency in chatbot serving (Llama-3 on ShareGPT and LMSYS-Chat-1M); throughput for synthetic data generation improves 6.5x.",
                                  "bars": [{"label": "FCFS (vLLM default)", "value": 1.0}, {"label": "Learning-to-rank scheduler (latency gain)", "value": 2.8}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Scheduling needs the order of job lengths, not the lengths; ranking is an easier and more robust prediction target.</li>
<li>Kendall's Tau against the oracle is a useful offline proxy for how good a length predictor will be for scheduling.</li>
<li>A 125M-parameter ranker amortizes to nothing against a 70B forward pass, so prediction-based scheduling is practical in production engines.</li>
<li>Length-aware scheduling has since appeared in vLLM and SGLang variants and in later work on preemption and on data-parallel routing (for example BalanceRoute at NeurIPS 2026).</li>
<li>Limitation: the ranker is trained per model and dataset; distribution shift in prompts degrades the ordering.</li>
</ul>""",
            },
        },
        {
            "slug": "moe-dynamic-gating",
            "title": "Toward Efficient Inference for Mixture of Experts",
            "authors": "Haiyang Huang et al. (Duke University, Meta, University of Pennsylvania)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/98bf3b8505c611ac21055dd9d355c66e-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/98bf3b8505c611ac21055dd9d355c66e-Paper-Conference.pdf",
            "topics": ["MoE systems", "LLM serving"],
            "problem": "MoE models cost little extra compute per token but are hard to serve: they are large and their all-to-all token routing has a complex communication pattern. The authors measure MoE inference at 15x slower for language modeling and 3x slower for machine translation than FLOP-equivalent dense models, and trace much of the gap to the gating function and the static per-expert capacity it assumes.",
            "solution": "Characterize the latency and memory of MoE inference component by component, then fix the three main inefficiencies: dynamic gating that sizes each expert's buffer to the tokens actually routed to it instead of a fixed capacity padded with placeholders; expert buffering that keeps only hot experts in GPU memory and the rest in CPU memory; and load balancing that redistributes tokens using runtime expert-load statistics.",
            "key_result": "Dynamic gating raises maximum throughput 6.21 to 11.55x for language modeling, 5.75 to 10.98x for the MT encoder and 2.58 to 5.71x for the MT decoder, reduces memory up to 1.36x, and expert buffering cuts static memory allocation by 1.47x (from the abstract).",
            "detail": {
                "problem_html": """<p>In a sparse MoE layer each token is routed to one or two of many expert FFNs; with expert parallelism the experts live on different GPUs, and tokens travel to their experts and back through two all-to-all exchanges. Training frameworks (here Fairseq) implement the gate with a fixed <em>expert capacity</em>: every expert receives a buffer of the same size, filled with real tokens and padded with placeholders, and tokens beyond capacity are dropped or overflowed. This keeps tensor shapes static, which training wants.</p>
<p>At inference the static capacity is wasteful. The paper's profile shows the gate itself is a major latency and memory contributor: large dispatch masks (tokens by experts by capacity) are materialized, placeholders are communicated and computed, and the fixed shape forces small batch sizes. Load across experts is also skewed at inference because the token distribution differs from training, so the GPU hosting a hot expert is the straggler of each layer. Finally all experts occupy GPU memory even though only a few are active at any moment.</p>""",
                "method_html": """<p><strong>Characterization.</strong> Two workloads are profiled, a language model and an encoder-decoder machine-translation model, on multi-GPU clusters, breaking latency and memory down by component. MoE inference comes out 15x (LM) and 3x (MT) slower than FLOP-equivalent dense models, with the gating function and all-to-all communication the dominant terms.</p>
<p><strong>Dynamic gating.</strong> The gate no longer produces a padded dispatch mask. It computes assignment indices and sorted decision vectors, sends each expert exactly the tokens routed to it (variable-size buffers in the all-to-all), and runs the expert on exactly those tokens. Placeholder communication and computation disappear and activation memory shrinks (79.6% for LM at batch 8), which in turn allows much larger batches.</p>
<p><strong>Expert buffering.</strong> Expert activations show temporal locality: the same experts stay hot across consecutive batches. Each GPU keeps a fixed-size cache of expert weights in GPU memory and the remaining experts in CPU memory, bringing an expert in on a miss. A LIFO replacement policy is shown to approach Belady's optimal miss rate. This reduces static GPU memory by 1.47x at the cost of occasional transfer latency.</p>
<p><strong>Load balancing.</strong> Expert loads are tracked at runtime, and when some experts (and their GPUs) are oversubscribed, tokens are redistributed to keep per-GPU work even, reducing stragglers and out-of-memory risk.</p>""",
                "method_diagrams": [
                    {"title": "Static capacity gating versus dynamic gating", "ascii": """static (Fairseq):  expert buffers all size C, padded with placeholders
  E0 [t t t t t t t t]   E1 [t t . . . . . .]   E2 [t t t . . . . .]
  all-to-all moves and FFNs compute the dots too

dynamic:           each expert gets exactly its tokens
  E0 [t t t t t t t t]   E1 [t t]               E2 [t t t]
  -> less traffic, less memory, larger batches fit"""},
                    {"title": "Expert buffering on one GPU", "ascii": """GPU memory: [hot expert cache: E3 E7 E12 ...] (fixed size, LIFO)
CPU memory: [all other experts ...............]
batch k routes to E7 -> hit; routes to E20 -> miss -> copy E20 in, evict"""},
                ],
                "results_html": """<p>Baselines are Fairseq's MoE implementation, Tutel, FasterMoE and Megablocks, re-implemented or adapted for inference with token dropping disabled to preserve output quality. Experiments run on two clusters named Apple (multi-node, used for the characterization) and Pear (single node, NVIDIA Ampere GPUs), on language modeling and machine translation workloads with batch sizes up to 96.</p>
<p>Dynamic gating increases single-node LM throughput by 6.21x over Fairseq and 3.32x over Tutel, MT encoder throughput by 5.75x and 5.33x, and MT decoder throughput by 2.58x and 1.88x; across two and four nodes the gains over Fairseq reach 11.55x, 10.98x and 5.71x. It beats FasterMoE by up to 2.49x at equal batch size and overtakes Megablocks at batch sizes of 32 and above (1.46x at batch 80). Activation memory falls from 6.29 GB to 1.28 GB for LM at batch 8, allowing 8x larger batches. Expert buffering with a LIFO cache tracks Belady's MIN closely, and shrinking the cache to one expert saves 32% of static memory in the MT setting.</p>""",
                "results_chart": {"title": "Language-model inference throughput relative to Fairseq static gating", "unit": "x", "note": "Section 7.1: dynamic gating gives 6.21x on a single node and up to 11.55x across four nodes versus Fairseq; 3.32x versus Tutel on one node.",
                                  "bars": [{"label": "Fairseq (static gating)", "value": 1.0}, {"label": "Dynamic gating, 1 node", "value": 6.21}, {"label": "Dynamic gating, 4 nodes", "value": 11.55}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Training-time conveniences (fixed expert capacity, padded dispatch masks) are the main inference inefficiency of early MoE stacks; variable-size dispatch fixes them.</li>
<li>Expert access has temporal locality, so a small GPU cache backed by CPU memory can hold a model that does not otherwise fit.</li>
<li>Inference load across experts is skewed and differs from training, so load balancing must happen at runtime.</li>
<li>Later MoE serving systems (DeepSpeed-MoE inference, MoE-Infinity, vExpert at NeurIPS 2026) adopted dropless dispatch, expert caching and runtime rebalancing as standard components.</li>
<li>Limitation: results are on Fairseq-era models and clusters, and expert buffering trades memory for transfer latency that grows with miss rate.</li>
</ul>""",
            },
        },
        {
            "slug": "v-shape-pipeline",
            "title": "Pipeline Parallelism with Controllable Memory",
            "authors": "Penghui Qi et al. (Sea AI Lab, National University of Singapore)",
            "url": "https://proceedings.neurips.cc/paper_files/paper/2024/hash/527dad0b9159805289906d5740a0bdd3-Abstract-Conference.html",
            "pdf": "https://proceedings.neurips.cc/paper_files/paper/2024/file/527dad0b9159805289906d5740a0bdd3-Paper-Conference.pdf",
            "topics": ["pipeline parallelism", "training systems"],
            "problem": "Pipeline parallel schedules were designed case by case (GPipe, 1F1B, interleaved 1F1B, Chimera, zero bubble) with no systematic theory, and nearly all of them, the authors show, waste activation memory: the first stage of 1F1B holds p microbatches of activations while the last holds one, so peak memory is set by the worst stage.",
            "solution": "View any pipeline schedule as a building block (the forward and backward passes of one microbatch across stages) repeated in time, and prove that the lifespan of the block determines peak activation memory. Then design V-shaped building blocks, where each device holds two non-adjacent model chunks so memory is balanced across devices, yielding schedules with half or a third of 1F1B's activation memory, or zero bubbles at 1F1B's memory.",
            "key_result": "Peak activation memory reduced to 1/2 of 1F1B with no loss of efficiency, or to 1/3 with comparable throughput; near-zero pipeline bubbles at 1F1B's memory; 7% to 55% higher throughput than 1F1B in pure pipeline settings and 16% after a hybrid-parallel grid search (from the abstract).",
            "detail": {
                "problem_html": """<p>Pipeline parallelism splits a model into stages on different devices and streams microbatches through them. Its two costs are bubbles (devices idle while waiting for dependencies) and activation memory (a stage must keep the activations of every microbatch whose backward pass has not yet run). 1F1B bounds the memory to p microbatches per stage for p stages, but that bound is only reached on the first stage; the last stage needs just one. Memory is therefore unbalanced, and the peak device limits the microbatch size or forces recomputation.</p>
<p>Prior schedules attacked one cost each. Interleaved 1F1B lowers bubbles at the price of more communication and some extra memory, BPipe shuffles activations between devices to balance memory at high communication cost, Chimera doubles parameter memory, and zero-bubble schedules can remove bubbles only by doubling activation memory. None of these came from a general principle that explains where the memory goes.</p>""",
                "method_html": """<p><strong>Building blocks and lifespan.</strong> Any synchronous pipeline is the schedule of one microbatch (its forward passes F through the stages, its backward passes B, and in zero-bubble style the weight-gradient passes W) repeated for successive microbatches with a fixed offset. The paper proves that the peak activation memory of a stage is proportional to the lifespan of its building block, the time between the forward pass that produces an activation and the backward pass that frees it. For 1F1B the lifespan on stage 1 is about 2p units, on stage p about 2, hence the imbalance.</p>
<p><strong>V-shape building blocks.</strong> Instead of giving device i the i-th stage, the model is cut into 2p chunks and device i holds chunks i and 2p+1-i. The forward pass of a microbatch descends from device 1 to device p and comes back up (a V), and the backward retraces it. Every device now sees its two chunks at symmetric times, so lifespans are equal across devices and the peak is halved. Different offsets between repeated blocks give a family: <em>V-Min</em> with activation memory about 1/3 of 1F1B, <em>V-Half</em> with 1/2 and comparable or better throughput, and <em>V-ZB</em> with the same memory as 1F1B and nearly zero bubbles, using the B/W split from zero-bubble scheduling to fill gaps.</p>
<p><strong>Cost.</strong> The only price is that activations cross device boundaries twice as often (2p chunk transitions instead of p), a point-to-point communication the paper shows is small and easily overlapped. The schedules are implemented in Megatron-LM and released with the zero-bubble codebase.</p>""",
                "method_diagrams": [
                    {"title": "1F1B building block versus V-shape building block (4 devices)", "ascii": """1F1B (one chunk per device)          V-shape (two chunks per device)
dev1: F1 . . . . . . B1              dev1: F1 . . . . . F8  B8 . . . . . B1
dev2:   F2 . . . . B2                dev2:   F2 . . . F7  .  . B7 . . . B2
dev3:     F3 . . B3                  dev3:     F3 . F6  .  .  .  . B6 . B3
dev4:       F4 B4                    dev4:       F4F5  .  .  .  .  .  B5B4
lifespan: dev1 long, dev4 short      lifespan equal on every device
peak memory set by dev1              peak halves (V-Half) or thirds (V-Min)"""},
                ],
                "results_html": """<p>Implemented on Megatron-LM and run on up to 40 A100 SXM 80GB GPUs across 5 nodes connected by RoCE RDMA, with GPT-3-like models of 9.6B, 21B and 38.5B parameters on 16, 24 and 32 pipeline stages. Compared schedules: 1F1B, interleaved 1F1B, 1F1B with full activation recomputation (1F1B-R), zero-bubble ZB-1P and ZB-2P, and the proposed V-Min, V-Half and V-ZB.</p>
<p>V-ZB has the highest model FLOPs utilization of all schedules, and V-Min and V-Half cut activation memory to about 1/3 and 1/2 of the others. V-Min matches 1F1B's throughput at moderate microbatch counts and always beats 1F1B-R, the usual way to save memory. On the Pareto plot of MFU versus memory the V-shape schedules form the frontier; ZB-2P and interleaved 1F1B run out of memory in the default configuration. Overall, pure pipeline throughput is 7% to 55% above 1F1B and a grid search over hybrid parallelism gives 16% for large language models.</p>""",
                "results_chart": {"title": "Peak activation memory relative to 1F1B", "unit": "x of 1F1B", "note": "Sections 3.2 and 4.2: V-ZB matches 1F1B memory with near-zero bubbles; V-Half uses about 1/2 and V-Min about 1/3 of 1F1B's activation memory.",
                                  "bars": [{"label": "1F1B", "value": 1.0}, {"label": "V-ZB (zero bubble)", "value": 1.0}, {"label": "V-Half", "value": 0.5}, {"label": "V-Min", "value": 0.33}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Activation memory of a pipeline schedule equals the lifespan of its building block; balance lifespans across devices and the peak falls.</li>
<li>Holding two symmetric model chunks per device (the V) balances memory for free, apart from doubled but cheap stage-to-stage communication.</li>
<li>Memory saving and bubble removal are not in conflict: V-ZB gets near-zero bubbles at 1F1B's memory.</li>
<li>The V-shape idea was adopted in DeepSeek-V3's DualPipe and in later schedules such as PipeOffload and SlimPipe.</li>
<li>Limitation: V-Min loses throughput at large microbatch counts because of a repeating bubble, and all variants assume uniform stage cost.</li>
</ul>""",
            },
        },
    ],
}
