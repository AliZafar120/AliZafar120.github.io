CONF = {
    "conf": "neurips", "year": 2026, "name": "NeurIPS 2026",
    "full_name": "40th Annual Conference on Neural Information Processing Systems",
    "dates": "December 6 to 12, 2026, Sydney, Australia (satellite sites in Atlanta and Paris, December 9 to 13)",
    "url": "https://neurips.cc/virtual/2026/papers.html",
    "status": "accepted",
    "topics": ["KV cache", "sparse attention", "LLM serving", "MoE systems", "collective communication", "distributed training"],
    "summary_html": """<p>NeurIPS 2026 takes place December 6 to 12 in Sydney, with satellite sites in Atlanta and Paris; its accepted list (over 9,000 entries on the virtual site) is public but the conference has not yet been held, so the walkthroughs below are based on the papers' arXiv versions. The systems papers show serving research moving into the details of production stacks. Where 2024 papers asked whether attention could be sparse, 2026 papers ask how sparse attention survives chunked prefill, paged KV layouts and prefix caching: <strong>CompactAttention</strong> (spotlight) turns block-sparse masks into paged KV block tables so a dense kernel can do the work, and <strong>Vortex</strong> gives sparse attention a programming model inside SGLang that AI coding agents use to invent new algorithms.</p>
<p>Disaggregated and data-parallel serving at scale produced its own bottlenecks. <strong>SplitZip</strong> compresses the KV cache losslessly at hundreds of GB/s for prefill-to-decode transfer, <strong>BalanceRoute</strong> routes decode requests across data-parallel replicas of DeepSeek-V3 on a 144-NPU cluster, and <strong>vExpert</strong> uses host DRAM as a second tier of expert storage so MoE expert load can be rebalanced every few iterations. KV eviction continued from 2025: <strong>Fast KVzip</strong> distills KVzip's reconstruction scores into tiny gates, and <strong>P-EAGLE</strong> makes EAGLE drafting parallel for long reasoning outputs.</p>
<p>Training-side highlights deal with heterogeneity: <strong>HetCCL</strong> runs collectives across NVIDIA and AMD GPUs in one job, and <strong>AsyncMesh</strong> removes synchronization from both data and pipeline parallelism for training over slow links.</p>""",
    "papers": [
        {
            "slug": "compactattention",
            "title": "CompactAttention: Accelerating Chunked Prefill with Block-Union KV Selection",
            "authors": "Jiwon Song et al. (Seoul National University, Amazon)",
            "url": "https://openreview.net/forum?id=H2kz1bJFuL",
            "pdf": "https://arxiv.org/pdf/2605.16839",
            "topics": ["sparse attention", "long-context serving"],
            "problem": "Serving engines process long prompts with chunked prefill, so each chunk's short query block attends to a long accumulated KV cache. Block-sparse prefill kernels need long query blocks to be efficient and lose most of their speedup in this regime, their pattern search is repeated for every chunk, and the chunked-prefill alternative QUOKA selects tokens by subsampled queries and must copy them into a compact buffer.",
            "solution": "Use block-sparse masks only to select KV blocks, not to drive a sparse kernel: take the union of selected blocks over all query blocks of a chunk and over all query heads of a GQA group, producing a per-group KV block table, and hand that table to a dense paged-attention kernel (FlashInfer) that reads the selected blocks in place with no copying.",
            "key_result": "On LLaMA-3.1-8B-Instruct, accuracy close to dense attention on RULER with up to 2.79x attention speedup over dense attention and 1.25x over FlashPrefill at 128K context under chunked prefill (from the abstract).",
            "detail": {
                "problem_html": """<p>Chunked prefill, now standard in vLLM and SGLang, processes a long prompt in fixed chunks (for example 512 or 1024 tokens) so that long prefills do not stall decode requests sharing the GPU. Each chunk's queries attend to their own keys plus the whole KV cache accumulated by earlier chunks, so attention has Q much shorter than KV.</p>
<p>Block-sparse prefill methods (SeerAttention, XAttention, FlashPrefill, MInference) were designed for one-shot prefill where both dimensions are long. With few query blocks per chunk, a block-sparse kernel exposes too little parallelism to amortize its irregular memory access, so real speedup falls far below nominal sparsity; XAttention and SeerAttention can be slower than dense attention. Their pattern search must also be repeated for every chunk over a growing cache. QUOKA avoids sparse kernels by attending densely to a token subset chosen by a few sampled queries, but misses keys needed by unsampled queries and pays for gathering selected tokens into a new buffer.</p>""",
                "method_html": """<p><strong>Masks as selection signals.</strong> CompactAttention reuses any lightweight block-sparse pattern estimator (SeerAttention's learned gate or FlashPrefill's training-free threshold) to produce a 2D mask over (query block, KV block) for each head.</p>
<p><strong>Q-block union.</strong> For one chunk, the masks of all its query blocks are ORed together, giving one set of KV blocks per head that covers every query in the chunk.</p>
<p><strong>Intra-group union.</strong> Under grouped-query attention several query heads share one KV head. Their sets are unioned so each KV head has a single block list, which is what a paged attention kernel indexes.</p>
<p><strong>Zero-copy paged execution.</strong> The resulting per-group block tables are passed to FlashInfer as page metadata. The dense paged kernel (FlashAttention-2 or FlashAttention-3 backend) then reads only the selected KV blocks directly from the paged cache, without compacting them. The authors show these tables are the minimal ones that preserve every selected block under paged constraints; the union slightly reduces sparsity but dense execution more than pays for it.</p>""",
                "method_diagrams": [
                    {"title": "From block-sparse masks to a paged block table", "ascii": """chunk = query blocks q0..q3, GQA group = heads h0,h1 sharing KV head g
mask(h0):  q0: KV 0 . 2 . . 5    mask(h1): q0: KV 0 1 . . . 5
           q1: KV 0 . 2 3 . .              q1: KV 0 . . . . 5 ...
Q-block union per head:  h0 -> {0,2,3,5}   h1 -> {0,1,5}
intra-group union:       g  -> {0,1,2,3,5}
block table for g --> FlashInfer dense paged attention (reads in place)
no sparse kernel, no KV gather/copy"""},
                ],
                "results_html": """<p>Models: LLaMA-3.1-8B-Instruct (128K context) and Qwen3-30B-A3B-Instruct-2507 (MoE, 256K), both with GQA; accuracy on RULER and LongBench V2 with chunk size 1024. Hardware: RTX PRO 6000 (Blackwell, TP=2, batch 4, chunk 512) and H200 SXM (Hopper, TP=2, batch 8, chunk 1024). Baselines: dense FlashInfer, SeerAttention, XAttention, FlashPrefill and QUOKA.</p>
<p>On H200 at 128K, CompactAttention with FlashPrefill selection reaches 2.79x attention speedup and 1.98x end-to-end chunked-prefill speedup over dense attention, and 1.25x and 1.15x over FlashPrefill, the strongest baseline. XAttention and SeerAttention are often slower than dense in this regime, and QUOKA's gather overhead limits it at long contexts. Accuracy stays close to dense on RULER and LongBench V2, while QUOKA degrades on hard samples.</p>""",
                "results_chart": {"title": "Attention speedup over dense at 128K under chunked prefill (H200)", "unit": "x", "note": "Abstract and Section 4.2: CompactAttention-FP 2.79x over dense and 1.25x over FlashPrefill (FlashPrefill value derived as 2.79 / 1.25).",
                                  "bars": [{"label": "Dense (FlashInfer)", "value": 1.0}, {"label": "FlashPrefill (derived)", "value": 2.23}, {"label": "CompactAttention-FP", "value": 2.79}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Sparse attention research tuned for one-shot prefill does not transfer to chunked prefill; Q much shorter than KV changes which kernels win.</li>
<li>Separating what to read (block selection) from how to compute (dense paged kernel) reuses the fastest existing kernels.</li>
<li>GQA forces unions across heads; designing for the KV-head granularity avoids wasted work.</li>
<li>Limitation: gains grow with context and are modest over the best baseline (1.25x attention, 1.15x end to end).</li>
</ul>""",
            },
        },
        {
            "slug": "vortex-sparse-attn",
            "title": "Vortex: Efficient and Programmable Sparse Attention Serving",
            "authors": "Zhuoming Chen et al. (Carnegie Mellon University, Rice University, National University of Singapore, Amazon)",
            "url": "https://openreview.net/forum?id=dsBz9htCtC",
            "pdf": "https://arxiv.org/pdf/2606.06453",
            "topics": ["sparse attention", "LLM serving"],
            "problem": "Sparse attention is the main lever on decode cost for long generations, but new algorithms are hard to deploy: serving systems store the KV cache in paged, non-contiguous layouts that tensor frameworks cannot express, so each method needs custom kernels (Double Sparse needs about 2000 lines in SGLang), and research implementations often lose all speedup (Quest's original code is 44.4x slower than SGLang full attention).",
            "solution": "A system with a Python-embedded frontend language over a page-centric tensor abstraction in which a sparse attention algorithm is written as what to cache and how to select pages, an interpreter that lowers programs to optimized operators over paged tensors, and a backend integrated with SGLang so that prefix caching, paged attention and modern attention kernels keep working. Its simplicity lets AI coding agents design and iterate on algorithms.",
            "key_result": "AI agents using Vortex produced algorithms reaching up to 3.46x higher throughput than full attention at preserved accuracy; Vortex reaches up to 4.7x on MLA-based GLM-4.7-Flash and 1.37x on the 229B MiniMax-M2.7 on NVIDIA B200 GPUs (from the abstract).",
            "detail": {
                "problem_html": """<p>Reasoning, agentic and RL-rollout workloads generate long outputs, and during decode the cost is moving the KV cache. Dynamic sparse attention (Quest, block top-k and many others) reads only the relevant pages, and frontier models such as DeepSeek build sparse attention into the architecture.</p>
<p>Three gaps slowed adoption. FlashInfer and FlexAttention can execute a known sparse pattern over paged KV, but in dynamic methods computing the pattern is itself the expensive part, and there is no abstraction for it. Serving systems hard-code a few methods; adding one means reimplementing GEMM, reduce and top-k over paged tensors. Custom research kernels are usually incompatible with paged attention and prefix caching, so their theoretical gains disappear: evaluating Llama-3.1-8B on AMC23 with Quest's original implementation takes nearly two hours.</p>""",
                "method_html": """<p><strong>Page-centric abstraction.</strong> Vortex exposes the KV cache as a logical tensor of pages, hiding the physical page table. Algorithms declare auxiliary caches (for example per-page key summaries) and operators over pages.</p>
<p><strong>Frontend language.</strong> In a Python-embedded language a sparse attention method is a short program: how to summarize pages when they are written, how to score pages for the current query, and how many to select. Programs compose generic operators (GEMM, reductions, top-k) applied to paged tensors.</p>
<p><strong>Interpreter and backend.</strong> An interpreter lowers programs to optimized operators that run directly on SGLang's paged KV storage, and the selected page indices feed the serving engine's attention backend. Because everything stays in the engine's own layout, prefix caching, continuous batching and tensor parallelism are preserved, so measured speedups are end to end.</p>
<p><strong>Agents as algorithm designers.</strong> Claude Code and Codex were given eight sparse-attention papers and the Vortex documentation and asked to propose algorithms one shot, and in a second study to iterate autonomously for 18 hours against AIME24 throughput and accuracy.</p>""",
                "method_diagrams": [
                    {"title": "Vortex stack", "ascii": """sparse attention program (Python-embedded, ~tens of lines)
  on_write(page):  summary = reduce(keys of page)
  on_decode(q):    score = gemm(q, summaries); idx = topk(score, k)
          |
          v  interpreter: lower to paged-tensor operators
+---------------------------------------------------+
| SGLang: paged KV cache, prefix cache, batching, TP|
|  selected page idx --> existing attention kernel  |
+---------------------------------------------------+"""},
                ],
                "results_html": """<p>Agent studies use Qwen3-1.7B on an H200 SXM with RULER, AMC23 and AIME24 (16K maximum generated tokens). All 60 agent-generated algorithms compiled and ran; the best are Pareto efficient at full-attention accuracy with 2 to 3.1x higher throughput, and an 18-hour autonomous loop improved AIME24 throughput by up to 3.46x over dense attention while preserving accuracy.</p>
<p>For deployment, Vortex implementations of block top-k and Quest achieve up to 3.60x and 2.98x higher server throughput than full attention at matched accuracy, and reduce P95 latency by 11.7x and 12.8x at a 16K prompt length and request rate 8.0. A rope-aware sparse attention designed for MLA reaches up to 4.7x throughput on GLM-4.7-Flash, and block top-k gives 1.37x on the 229B MiniMax-M2.7 served with TP=4 on B200 GPUs.</p>""",
                "results_chart": {"title": "Server throughput relative to full attention", "unit": "x", "note": "Abstract and Section 6.4.1: Quest 2.98x and block top-k 3.60x in Vortex; MLA design on GLM-4.7-Flash 4.7x (abstract).",
                                  "bars": [{"label": "Full attention", "value": 1.0}, {"label": "Quest in Vortex", "value": 2.98}, {"label": "Block top-k in Vortex", "value": 3.6}, {"label": "MLA sparse, GLM-4.7-Flash", "value": 4.7}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The barrier to sparse attention in production is programmability over paged layouts, not kernel speed.</li>
<li>Running inside the serving engine is the only way to get end-to-end numbers; standalone kernels can be 44x slower in practice.</li>
<li>A small, safe programming surface is what lets AI agents explore algorithm design productively.</li>
<li>Limitation: decode-focused; agent results are on a 1.7B model with reasoning benchmarks.</li>
</ul>""",
            },
        },
        {
            "slug": "splitzip",
            "title": "SplitZip: Ultra Fast Lossless KV Compression for Disaggregated LLM Serving",
            "authors": "Yipin Guo et al. (University of Notre Dame)",
            "url": "https://openreview.net/forum?id=tksnxsc1Fc",
            "pdf": "https://arxiv.org/pdf/2605.01708",
            "topics": ["KV cache", "LLM serving"],
            "problem": "With prefill-decode disaggregation, the KV cache produced by prefill workers must be shipped to decode workers, and when the two run on different nodes or clusters this transfer becomes a bottleneck for long inputs. Existing lossless codecs target offline weight compression, run on CPUs, or use variable-length entropy coding that cannot keep up with KV production on the GPU.",
            "solution": "Exploit the fact that BF16 exponents of KV activations are highly redundant while sign and mantissa are not: map the 16 most frequent exponents (from an offline calibrated codebook) to fixed 4-bit codes, send sign and mantissa untouched, and route rare exponents through a sparse escape stream of (position, raw exponent). Fixed-length codes make both encoding and decoding fully parallel on the GPU and bit exact.",
            "key_result": "613.3 GB/s compression and 2181.8 GB/s decompression on real BF16 KV tensors; end to end up to 1.32x faster KV transfer, 1.30x faster TTFT and 1.23x higher request throughput, plus up to 1.14x compression over native FP8 E5M2 (from the abstract).",
            "detail": {
                "problem_html": """<p>Disaggregated serving (DistServe, Splitwise, and now vLLM, SGLang and Dynamo) runs compute-bound prefill and memory-bound decode on separate workers, which requires moving each request's KV cache from the prefill GPU to a decode GPU. Inside a tightly coupled RDMA fabric that is cheap; in production, prefill and decode are often separated across nodes or clusters for isolation, elasticity or different accelerators, and the transfer crosses slower links. For long-context and agentic requests it can dominate TTFT.</p>
<p>Lossy KV compression changes model outputs. Lossless compressors exist (nvCOMP, DFloat11, ZipNN, ZipServ, Falcon), but they were built for weights compressed once offline, or run on the CPU, or rely on Huffman-style variable-length codes whose sequential decoding is slow on GPUs. A codec on this path must be faster than the link it saves time on.</p>""",
                "method_html": """<p><strong>Split the float.</strong> A BF16 value is 1 sign bit, 8 exponent bits and 7 mantissa bits. Across KV tensors the exponent field takes few distinct values, while sign and mantissa are close to random. SplitZip leaves sign and mantissa as an exact byte stream and compresses only the exponent.</p>
<p><strong>Calibrated top-16 codebook.</strong> Offline, per model, the 16 most frequent exponent values are found on calibration data (WikiText-2). Each exponent in that set is encoded as a fixed 4-bit code, two codes per byte. Coverage exceeds 99%, so 16 bits per value become about 12, an upper bound of 1.33x. No online histogram is needed.</p>
<p><strong>Escape stream.</strong> Exponents outside the codebook are written into a small sparse buffer of (position, raw exponent) pairs, tracked per chunk of 1024 values. The decoder first expands all 4-bit codes in parallel, merges them with sign and mantissa, then overwrites the escaped positions, giving a bit-exact reconstruction.</p>
<p><strong>Integration.</strong> SplitZip encodes on the prefill GPU, the compressed payload travels over Mooncake transport, and the decode GPU decodes it inside SGLang, without touching model execution. The same idea applies to FP8 E5M2 caches.</p>""",
                "method_diagrams": [
                    {"title": "SplitZip on the prefill-to-decode path", "ascii": """prefill GPU                          decode GPU
BF16 KV: [s|eeeeeeee|mmmmmmm]
  exponent -> top-16 codebook -> 4-bit codes (2 per byte)
  rare exponents -> escape list (pos, raw exp) per 1024-value chunk
  sign+mantissa -> 8-bit stream, untouched
     |  header | 4-bit codes | escapes | sign+mantissa |
     +-------- RDMA / Mooncake, ~1.32x fewer bytes ---------> decode:
                                      expand codes in parallel
                                      merge sign+mantissa
                                      patch escapes -> exact BF16 KV"""},
                ],
                "results_html": """<p>Platform: NVIDIA H200 servers with ConnectX-7 InfiniBand/RDMA; codec tests on Qwen3-32B KV tensors (256M BF16 values); transfer tests with Mooncake on Llama-3-8B and Qwen3-30B-A3B across sequence-length and batch-size sweeps; end-to-end tests with SGLang on Qwen3-32B. Baselines: nvCOMP LZ4, Cascaded and Bitcomp, DFloat11, ZipNN, ZipServ and Falcon.</p>
<p>SplitZip encodes at 613.3 GB/s and decodes at 2181.8 GB/s, 1.8x faster encoding than nvCOMP Bitcomp, 14.1x faster decoding than nvCOMP Cascaded, 1.7x faster decoding than ZipServ's GPU kernel and 68.9x faster encoding than Falcon. Its compression ratio (about 1.32x for BF16) is 7.1% higher than ZipServ and only 7.0% lower than Huffman-based DFloat11. Transfer time falls once payloads are bandwidth bound, giving up to 1.32x faster KV transfer, 1.30x faster TTFT and 1.23x higher request throughput end to end.</p>""",
                "results_chart": {"title": "End-to-end gains of SplitZip in SGLang with Mooncake transfer", "unit": "x", "note": "Abstract: up to 1.32x KV transfer speedup, 1.30x TTFT speedup and 1.23x request throughput.",
                                  "bars": [{"label": "Native BF16 transfer", "value": 1.0}, {"label": "KV transfer speed", "value": 1.32}, {"label": "TTFT speed", "value": 1.3}, {"label": "Request throughput", "value": 1.23}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>On the critical path, codec throughput matters more than ratio: a modest 1.32x at over 600 GB/s beats a better ratio at CPU speed.</li>
<li>Floating-point redundancy lives in the exponent; fixed-length codes plus a sparse escape path keep decoding parallel.</li>
<li>Lossless means it can be deployed without accuracy validation.</li>
<li>Limitation: the ratio is bounded near 1.33x, so gains appear only when transfer is bandwidth bound (long sequences, slow links).</li>
</ul>""",
            },
        },
        {
            "slug": "balanceroute",
            "title": "Tackling the Data-Parallel Load Balancing Bottleneck in LLM Serving: Practical Online Routing at Scale",
            "authors": "Tianci Bu et al. (HKUST, Huawei Hong Kong Research Center, Peking University, Stanford University)",
            "url": "https://openreview.net/forum?id=6T70E9SD49",
            "pdf": "https://arxiv.org/pdf/2605.06113",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "Large models are sharded with tensor or expert parallelism and replicated across data-parallel workers; the per-step collectives make every decode step wait for the most loaded replica. Routers use generic heuristics (round robin, join shortest queue, power of two choices) that ignore that assignments are sticky (moving a KV cache is costly), per-request load grows each token, and decisions must be made in milliseconds.",
            "solution": "BalanceRoute, a family of online routers for decode requests. BR-0 needs no prediction: a piecewise-linear F-score measures how an admission changes the step's imbalance, penalizing admissions that push a worker past the current maximum, and a two-stage decomposition keeps per-step cost small. BR-H adds a constant lookahead H using a lightweight classifier of which requests will finish soon.",
            "key_result": "On a 144-NPU cluster serving DeepSeek-V3, BalanceRoute substantially reduces average DP imbalance and improves throughput over vLLM routers (abstract); the paper reports BR-0 cutting imbalance 4.1x on a production trace versus join-shortest-queue and deployed BR-H raising throughput by 15.4%.",
            "detail": {
                "problem_html": """<p>A DeepSeek-V3-class model is too large for one device group, so each data-parallel (DP) replica is itself sharded with TP or EP. Every decode step involves an all-reduce or all-to-all across ranks, which acts as a barrier across DP replicas: the step ends when the slowest replica is done. Order statistics make the gap between maximum and mean load grow with the number of workers, and the paper cites production measurements where more than 40% of accelerator time is lost to this barrier idle.</p>
<p>The router assigns finished-prefill requests to decode workers. Its decisions are sticky because the request's KV cache lives on that worker; each request's load (its KV length) grows every step until it terminates at an unknown time; arrivals are bursty; and decisions must be made inside a sub-100 ms decode step over hundreds of waiting requests. Generic load-balancing heuristics in vLLM's router consider none of this.</p>""",
                "method_html": """<p><strong>Model.</strong> Each worker's load is the total KV workload of its running requests; per-step imbalance is maximum minus minimum load across the G decode workers, the proxy for barrier idle.</p>
<p><strong>BR-0.</strong> From the marginal effect of admitting a request on single-step imbalance, the authors derive a piecewise-linear F-score: admissions that fill a worker's safe margin below the current maximum are cheap, while admissions that overflow above the envelope are expensive with a sharp slope change. A two-stage algorithm first decides how many requests each worker should take, then which ones, keeping the per-step decision within millisecond budgets without any prediction.</p>
<p><strong>BR-H.</strong> If a lightweight termination predictor is available, the F-score is extended to a horizon-discounted form over H future steps, accounting for load growth and expected terminations. BR-0 is the H = 0 case. Two deployed predictors are evaluated: Survival (reads termination probabilities off the training output-length distribution) and ExactMatch (a prompt-hash-keyed distribution with Survival as fallback).</p>""",
                "method_diagrams": [
                    {"title": "Decode barrier and routing", "ascii": """prefill cluster --finished requests--> BalanceRoute router
                                          | F-score per (request, worker)
                                          v
decode workers (DP=8, each TP=4):  W1 W2 W3 W4 W5 W6 W7 W8
load (KV tokens):                  ## ### ##### ## ### ## #### ##
every step: TP collectives -> barrier -> step time = max load
JSQ: route by queue length, ignores growth and stickiness
BR-0: avoid admissions that raise the max envelope
BR-H: same, looking H=80 steps ahead with termination estimates"""},
                ],
                "results_html": """<p>Deployment: vllm-ascend with the V1 scheduler and Mooncake for KV transfer on a 144-NPU Ascend 910C cluster serving DeepSeek-V3 671B (W8A8) in a 4P1D topology (four prefill nodes with TP=8, one decode node with DP=8 and TP=4). Workloads: a proprietary production trace with heavy-tailed outputs and the Azure-2024 conversation trace filtered to outputs above 1000 tokens, at heavy load. Baselines: Random, Round-Robin, Power-of-Two-Choices and Join-Shortest-Queue (the vllm-ascend default).</p>
<p>Every BalanceRoute variant beats every baseline on imbalance, P95 TPOT and throughput. BR-0 reduces average imbalance by 4.1x on the production trace and 1.94x on Azure-2024 versus JSQ, raising throughput by 11.8% and 8.8%. Oracle BR-H halves imbalance again on the production trace; deployed BR-H with ExactMatch recovers most of that, reaching 977 and 909 tokens/s, 15.4% and 14.5% above the strongest baseline, with the lowest P95 TPOT.</p>""",
                "results_chart": {"title": "Decode throughput gain over join-shortest-queue (production trace)", "unit": "x", "note": "Section 6.2 and Table 1: BR-0 +11.8%, deployed BR-H (ExactMatch) +15.4% over the strongest baseline (JSQ).",
                                  "bars": [{"label": "JSQ (vllm-ascend default)", "value": 1.0}, {"label": "BR-0", "value": 1.118}, {"label": "BR-H deployed (ExactMatch)", "value": 1.154}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>At scale, cross-replica imbalance at the per-step barrier is a first-order serving cost, not a detail.</li>
<li>Good routing needs LLM-specific structure: sticky placement, growing per-request load and termination.</li>
<li>Even without prediction, a score that penalizes raising the maximum load captures most of the gain; lookahead adds the rest.</li>
<li>Limitation: evaluated on Ascend NPUs with one decode node of 8 DP workers; benefits grow with worker count per the analysis.</li>
</ul>""",
            },
        },
        {
            "slug": "vexpert",
            "title": "vExpert: Virtualizing Expert Storage for Adaptive Load Balancing in Distributed MoE Inference",
            "authors": "Wenxun Wang et al. (Tsinghua University, Peking University, Capital Normal University)",
            "url": "https://openreview.net/forum?id=6XDcsFJkyg",
            "pdf": "https://arxiv.org/pdf/2611.06057",
            "topics": ["MoE systems", "LLM serving"],
            "problem": "With expert parallelism, experts are placed statically on GPUs, but routing shifts with the input, so GPUs hosting hot experts become stragglers. Replicating hot experts helps only a little because HBM is full of weights and KV cache (1 to 2 redundant experts per GPU), periodic rebalancing stalls inference, and classic DRAM offloading fails in distributed inference because host-to-device transfers contend with all-to-all traffic on shared PCIe and pinned host memory costs GPU memory per process.",
            "solution": "Keep a full redundant copy of all experts in host DRAM and expose virtual expert slots on each GPU that can be mapped to any physical expert at runtime. A performance model of H2D latency, PCIe contention and load imbalance drives a lightweight allocator that decides, per layer, how many virtual slots to fill and with which experts, and a disaggregated memory manager shares pinned host memory across GPU processes.",
            "key_result": "On DeepSeek-V3.1 across an 8-node H100 cluster, load-balance ratio improved by up to 55% and 1.2x end-to-end speedup (from the abstract).",
            "detail": {
                "problem_html": """<p>Expert parallelism shards experts across GPUs; each MoE layer does an all-to-all dispatch and combine. Expert popularity varies strongly with the input and across layers and iterations (the paper shows this for DeepSeek-V3.1), so a static placement leaves some GPUs with several hot experts. Systems such as SGLang with EPLB periodically rebalance placement from historical statistics and add a redundant copy of hot experts in spare HBM, but HBM leaves room for only one or two redundant experts per GPU and each rebalance stalls for a second or more.</p>
<p>Host DRAM is large (terabytes) and aggregate host-to-device bandwidth (about 512 GB/s over PCIe Gen5 per node) rivals NVLink, so streaming expert weights is plausible. Existing offloading keeps a subset of experts resident and fetches misses, assuming transfers hide under compute. In distributed inference they do not: H2D copies share PCIe switches with the NICs carrying all-to-all traffic, and the miss traffic is constant regardless of actual load. Pinned memory at the scale of a 671B model also consumes gigabytes of HBM for page tables per process, shrinking KV capacity.</p>""",
                "method_html": """<p><strong>Full redundancy in host memory.</strong> Every expert is resident on its home GPU as usual and also stored once in host DRAM, visible to all GPUs on the node. Each GPU reserves a few virtual expert slots in HBM.</p>
<p><strong>Virtual expert mapping.</strong> At runtime a virtual slot can be bound to any physical expert by copying its weights from host memory. Tokens for a hot expert can then be split between its home GPU and other GPUs whose virtual slots hold a copy, balancing load without moving the home placement.</p>
<p><strong>Performance model and allocator.</strong> The authors model end-to-end layer latency as a function of load imbalance, H2D transfer time of the virtual experts, and PCIe contention with all-to-all. A lightweight allocator uses it every few iterations (10 by default) to assign virtual slots per layer, spending transfers only on imbalanced layers: in one iteration it gave 41 slots to 35 imbalanced layers and none to 23 balanced ones.</p>
<p><strong>Disaggregated memory manager.</strong> Instead of each GPU process pinning its own copy of host weights, a shared manager pins the expert store once and exposes it to all processes, removing per-process page-table overhead in HBM.</p>""",
                "method_diagrams": [
                    {"title": "Tiered expert storage in vExpert", "ascii": """host DRAM (shared, pinned once): E0 E1 E2 ... E255   (full copy)
          | H2D over PCIe (modelled with all-to-all contention)
          v
GPU0 HBM: home experts [E0..E31]   virtual slots [v0=E7 ][v1=   ]
GPU1 HBM: home experts [E32..E63]  virtual slots [v0=E7 ][v1=E40]
...
hot E7: tokens split between home GPU0 and GPU1's virtual slot
allocator every 10 iterations: slots per layer = f(imbalance, H2D, PCIe)"""},
                ],
                "results_html": """<p>Testbed: 8 nodes, each with 8 H100 GPUs on NVLink, 1.8 TB DDR5 and 4x400 Gbps InfiniBand. Model: DeepSeek-V3.1 671B with a synthetic dynamic workload mixing ShareGPT, LongBench and LiveCodeBench. Baselines on SGLang: vanilla expert parallelism (B0), EPLB rebalancing (B1), EPLB plus one HBM-resident redundant expert per GPU (B2), and offloading one expert per GPU.</p>
<p>The load-balance ratio is 0.43 for vanilla, 0.44 and 0.49 for B1 and B2, and 0.76 for vExpert, a 55% improvement over the best baseline. End-to-end throughput improves by 28.4% at batch size 256 and 12.4% at 128 over vanilla, while offloading loses 10% and EPLB alone loses ground due to rebalance stalls. Per-layer allocation adds 28% throughput over uniform offloading, and allocator overhead is under 2%.</p>""",
                "results_chart": {"title": "Load-balance ratio (higher is better), DeepSeek-V3.1, batch 256", "unit": "ratio", "note": "Section 5.2 and Figure 6a.",
                                  "bars": [{"label": "Vanilla EP (B0)", "value": 0.43}, {"label": "EPLB (B1)", "value": 0.44}, {"label": "EPLB + redundant (B2)", "value": 0.49}, {"label": "vExpert", "value": 0.76}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Redundancy capacity, not placement policy, limits MoE load balancing; host DRAM removes the HBM ceiling.</li>
<li>Offloading designed for single-GPU inference fails at cluster scale because H2D traffic contends with expert-parallel communication; it must be modelled.</li>
<li>Only imbalanced layers deserve transfers; per-layer allocation is where much of the gain comes from.</li>
<li>Limitation: end-to-end speedup is moderate (1.2x) and shrinks at small batch sizes, where H2D time is a larger fraction.</li>
</ul>""",
            },
        },
        {
            "slug": "fast-kvzip",
            "title": "Fast KVzip: Efficient and Accurate LLM Inference with Gated KV Eviction",
            "authors": "Jang-Hyun Kim et al. (Seoul National University, NAVER AI Lab)",
            "url": "https://openreview.net/forum?id=hbemMJsy3u",
            "pdf": "https://arxiv.org/pdf/2601.17668",
            "topics": ["KV cache", "long-context serving"],
            "problem": "KV eviction faces a trade-off: cheap heuristics such as SnapKV lose accuracy, while accurate query-agnostic methods such as KVzip need a context-reconstruction pass that doubles prefill compute, too slow for latency-sensitive serving.",
            "solution": "Predict each KV pair's future importance directly from the layer's input hidden states with a tiny gate per attention layer, an attention-sink-inspired low-rank module, trained to reproduce KVzip's reconstruction-based importance scores while the LLM stays frozen. The gate runs inside the normal forward pass during both chunked prefill and decoding, so eviction costs almost nothing.",
            "key_result": "Near-lossless performance while evicting up to 70% of the KV cache across Qwen2.5-1M, Qwen3 and Gemma3 models on long-context, code and math tasks (from the abstract); about 5x faster 170K-token prefill than KVzip in the paper.",
            "detail": {
                "problem_html": """<p>KV memory scales linearly with context, and long prompts and long reasoning traces make it the inference bottleneck. KVzip (NeurIPS 2025) gave an accurate query-agnostic importance score by asking the model to reconstruct its context, but computing it doubles prefill, and it cannot score tokens generated during decoding.</p>
<p>Cheap online methods (SnapKV, Expected Attention, R-KV) score entries from attention to a few recent queries and degrade at aggressive budgets, especially when one cache serves many later queries.</p>""",
                "method_html": """<p><strong>Importance is in the hidden state.</strong> The key insight is that how much a KV pair will be used later is largely an intrinsic property of the token's representation, so it can be decoded from the input hidden state of the layer without any reconstruction.</p>
<p><strong>Gate design.</strong> The authors explore gate architectures and find that operating on input hidden states beats operating on attention features, and that a low-rank sink-attention gate works best: the token attends to a few learned sink vectors, and the result is mapped to an importance score per KV head.</p>
<p><strong>Training by distillation.</strong> Gates are trained layer by layer to regress KVzip's importance scores computed on FineWeb-Edu, using only forward passes of the frozen LLM (no backpropagation through it). Training takes under one H100 hour for 14B-scale models, and one set of gates generalizes across tasks.</p>
<p><strong>Eviction.</strong> During chunked prefill, each chunk's gate scores are computed in the forward pass and low-scoring pairs are evicted to keep a target budget, which also cuts peak prefill memory. During decoding, generated tokens are scored the same way, so the cache can stay at a fixed size for long reasoning.</p>""",
                "method_diagrams": [
                    {"title": "KVzip versus Fast KVzip", "ascii": """KVzip:      prefill CTX -> reconstruction pass (2x prefill) -> scores -> evict
Fast KVzip: for each layer l in the normal forward pass:
              h_l --> [low-rank sink-attention gate] --> score per KV head
              keep top budget (e.g. 30%) of (k_l, v_l), evict the rest
            works chunk by chunk in prefill and token by token in decode
gate training: distill KVzip scores, frozen LLM, under 1 H100 hour"""},
                ],
                "results_html": """<p>Models: Qwen2.5-7B-1M and 14B-1M, Qwen3-8B and 14B, Qwen3-8B-FP8 and Gemma3-12B (hybrid sliding-window attention), on a single H100 80GB with FlashAttention-2. Prefill-intensive benchmarks: SCBench, OpenAI MRCR and SQuAD up to 170K tokens in the query-agnostic setting; decoding-intensive: AIME24 and MATH with up to 32K generated tokens. Baselines: KVzip, SnapKV, Expected Attention with Ada-KV, DuoAttention, R-KV and TrimKV.</p>
<p>Fast KVzip outperforms all baselines across 12 prefill datasets and matches KVzip, keeping full-cache performance at 30 to 40% budgets, and works with FP8 weights and hybrid attention. For a 170K-token chunked prefill it is about 5x faster than KVzip and cuts peak prefill memory by roughly 3x compared with no compression.</p>""",
                "results_chart": None,
                "results_ascii": """170K-token chunked prefill, Qwen2.5-7B, 30% KV budget (Figure 1b)
prefill time:  KVzip       |##########################| (2x prefill compute)
               Fast KVzip  |#####                     |  about 5x faster
peak memory:   no compress |###############|
               Fast KVzip  |#####|                       about 3x lower""",
                "takeaways_html": """<ul>
<li>An expensive but accurate eviction signal can be distilled into a near-free gate inside the forward pass.</li>
<li>Gating on input hidden states beats gating on attention scores.</li>
<li>One mechanism covers prefill and decode, which matters for long reasoning outputs.</li>
<li>Limitation: gates are trained per model, and quality is bounded by the teacher (KVzip) scores.</li>
</ul>""",
            },
        },
        {
            "slug": "p-eagle",
            "title": "P-EAGLE: Parallel-Drafting EAGLE with Scalable Training",
            "authors": "Xin Huang et al. (AWS, UC Santa Cruz)",
            "url": "https://openreview.net/forum?id=PlnpZsdFsg",
            "pdf": "https://arxiv.org/pdf/2602.01469",
            "topics": ["speculative decoding", "LLM serving"],
            "problem": "EAGLE drafters generate draft tokens autoregressively, one draft forward pass per token. Parallel drafting predicts several tokens in one pass, but its training memory grows with sequence length times number of parallel positions, so existing parallel drafters (ParallelSpec, PARD) cannot be trained on the long sequences that reasoning models produce, and drafters trained on short sequences lose up to 25% acceptance on long traces.",
            "solution": "Turn EAGLE into a parallel multi-token predictor: the first position uses the target's real hidden state as in EAGLE, and further positions use a learnable shared hidden state plus mask-token embeddings, so all draft tokens come out of one pass. Make training scale to long contexts with precomputed attention masks and sequence partitioning that allows gradient accumulation within a single long sequence.",
            "key_result": "Implemented in vLLM, P-EAGLE runs 1.10 to 1.36x faster than drafting token by token with EAGLE-3, measured on GPT-OSS at 120B and 20B and on Qwen3-Coder 30B (from the abstract).",
            "detail": {
                "problem_html": """<p>EAGLE drafters, deployed in vLLM, SGLang and TensorRT-LLM, give 2 to 3x speedups, but producing k draft tokens still costs k sequential draft passes. Parallel drafting removes that sequential cost by predicting several positions at once.</p>
<p>Training a parallel drafter multiplies the effective sequence length by the number of parallel positions, and attention memory grows quadratically in that product. Meanwhile reasoning models make sequences long: GPT-OSS 120B on UltraChat has a median of 3,891 tokens and a p90 of 10,800. ParallelSpec runs out of memory at 8K training context and PARD's per-batch mask construction is prohibitive beyond 4K, yet drafters trained on short sequences suffer up to 25% lower acceptance on long traces.</p>""",
                "method_html": """<p><strong>Architecture.</strong> The drafter reads target hidden states from three layers (2, L/2 and L-1) concatenated and projected. Position 1 is ordinary next-token prediction with the real context hidden state. Positions 2 to k have no preceding hidden state at inference, so they receive a single learnable shared hidden state h_shared and a mask-token embedding. All positions pass through the drafter's transformer layers together, and the target's LM head produces k draft tokens in one forward pass.</p>
<p><strong>Amortized mask construction.</strong> The attention mask that keeps parallel positions from seeing each other's future is precomputed once for the maximum length and sliced per batch, instead of being built for every batch.</p>
<p><strong>Sequence partitioning.</strong> A long training sequence with its parallel positions is split into partitions that are processed one at a time with gradient accumulation, preserving the dependencies of the full sequence. This bounds memory and lets training scale to 20K-token contexts.</p>
<p><strong>Serving.</strong> The drafter plugs into vLLM's speculative decoding path; verification is unchanged.</p>""",
                "method_diagrams": [
                    {"title": "One P-EAGLE drafting pass (k = 4)", "ascii": """target (frozen): prompt+generation -> hidden states layers 2, L/2, L-1
                                      |
drafter input:   pos1: emb(new token) + h_context      (like EAGLE)
                 pos2: emb(mask)      + h_shared        (learned)
                 pos3: emb(mask)      + h_shared
                 pos4: emb(mask)      + h_shared
                 -> N drafter layers -> target LM head -> t1 t2 t3 t4
EAGLE-3 needs 4 sequential draft passes; P-EAGLE needs 1"""},
                ],
                "results_html": """<p>Targets: GPT-OSS 120B, GPT-OSS 20B and Qwen3-Coder 30B, with drafts trained on long reasoning traces; evaluation on MT-Bench and other benchmarks, serving in vLLM. Under identical training conditions with GPT-OSS 120B, ParallelSpec has very low acceptance at 1K and 4K training contexts and runs out of memory at 8K, PARD becomes computationally infeasible beyond 4K, and P-EAGLE trains up to 20K tokens with competitive acceptance length.</p>
<p>End to end in vLLM, P-EAGLE is 1.10 to 1.36x faster than autoregressive EAGLE-3 across the three targets.</p>""",
                "results_chart": {"title": "Decoding speedup over autoregressive EAGLE-3 in vLLM", "unit": "x", "note": "Abstract: 1.10 to 1.36x across GPT-OSS 120B, 20B and Qwen3-Coder 30B; range endpoints shown.",
                                  "bars": [{"label": "EAGLE-3", "value": 1.0}, {"label": "P-EAGLE (low end)", "value": 1.1}, {"label": "P-EAGLE (high end)", "value": 1.36}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Once acceptance is good, the sequential draft passes become the remaining cost; parallel drafting removes them.</li>
<li>For reasoning models the drafter must be trained on long sequences, which makes training-memory engineering the real contribution.</li>
<li>A single learned hidden state is enough to stand in for unknown future context.</li>
<li>Limitation: gains over EAGLE-3 are moderate (up to 1.36x) and evaluated on three target models.</li>
</ul>""",
            },
        },
        {
            "slug": "hetccl",
            "title": "HetCCL: Efficient LLM Training on Heterogeneous Vendor GPUs",
            "authors": "Heehoon Kim et al. (Moreh, Seoul National University, Samsung Electronics)",
            "url": "https://openreview.net/forum?id=atJocPineV",
            "pdf": "https://arxiv.org/pdf/2601.22585",
            "topics": ["collective communication", "distributed training"],
            "problem": "Organizations grow GPU clusters piecemeal and end up with NVIDIA and AMD GPUs side by side, but a single training job cannot span both because NCCL and RCCL do not interoperate, so one vendor's GPUs sit idle or run separate jobs.",
            "solution": "A collective communication library that unifies vendor-specific backends: it establishes direct RDMA between NVIDIA and AMD GPU memory without driver modifications, builds cross-vendor collectives while still calling NCCL and RCCL for the intra-vendor parts, abstracts the two runtimes behind one API so PyTorch code runs unchanged, and adjusts micro-batch sizes per GPU type to reduce stragglers.",
            "key_result": "Matches NCCL and RCCL in homogeneous setups and scales in heterogeneous ones (abstract); on a 16-GPU mixed cluster, jointly using both vendors averages 1.38x over NVIDIA-only and 2.69x over AMD-only training, with up to 97% efficiency (paper).",
            "detail": {
                "problem_html": """<p>Data, tensor, pipeline and expert parallelism all depend on collectives (all-reduce, all-gather, reduce-scatter). Each vendor ships its own optimized library, NCCL for NVIDIA and RCCL for AMD, and frameworks such as PyTorch bind to one of them. PyTorch can target either vendor, but not both in one process group, because the two libraries cannot talk to each other.</p>
<p>Academic and research clusters are often bought incrementally, so mixed-vendor clusters are common. Without cross-vendor collectives the only options are MPI (far slower) or leaving part of the cluster idle. Even with communication solved, the slower GPUs become stragglers at every synchronization.</p>""",
                "method_html": """<p><strong>Cross-vendor RDMA.</strong> HetCCL shows that NICs can read and write both NVIDIA and AMD device memory directly (GPUDirect RDMA and its AMD equivalent) in one job without modifying drivers or runtimes, so inter-node transfers between vendors avoid host staging.</p>
<p><strong>Hybrid collectives.</strong> Collectives are decomposed so that intra-vendor parts use NCCL or RCCL (keeping vendor-optimized algorithms) and cross-vendor parts use HetCCL's own RDMA transport. The paper introduces two mechanisms for this cross-vendor composition.</p>
<p><strong>Runtime abstraction.</strong> A unified API wraps CUDA and HIP runtime calls and integrates vendor-specific code into one library that replaces the NCCL or RCCL backend, so DeepSpeed and PyTorch programs run with no source changes.</p>
<p><strong>Workload balancing.</strong> GPU-aware micro-batch size adjustment gives faster GPUs more work per step, reducing waiting at collectives.</p>""",
                "method_diagrams": [
                    {"title": "HetCCL in a mixed cluster", "ascii": """ PyTorch / DeepSpeed (unchanged) --> process group backend = HetCCL
       |                                            |
 NVIDIA node: 4 GPUs                         AMD node: 4 GPUs
 intra-node: NCCL                            intra-node: RCCL
       \\                                          /
        +--- cross-vendor RDMA (NIC <-> GPU mem, no driver mods) ---+
 micro-batch per GPU sized to its speed -> fewer stragglers"""},
                ],
                "results_html": """<p>Cluster: four nodes, two with four NVIDIA GPUs (PCIe Gen3) and two with four AMD GPUs (PCIe Gen4), 16 GPUs in total. Baselines: NCCL and RCCL in homogeneous settings, and GPU-aware MPI (in the appendix). Workloads: GPT and LLaMA models of several sizes trained with PyTorch and DeepSpeed ZeRO.</p>
<p>Point-to-point and collective bandwidth of HetCCL matches NCCL on NVIDIA-only runs and slightly exceeds default RCCL on AMD-only runs; cross-vendor bandwidth approaches that of the slower endpoint. In training, combining both vendors gives average speedups of 1.38x over NVIDIA-only and 2.69x over AMD-only runs, with up to 97% of the sum of homogeneous throughputs, and near-linear scaling from 8 to 16 GPUs; micro-batch balancing lifts LLaMA-1B ZeRO-3 efficiency from 89% to 97%. HetCCL is 11.4x faster than GPU-aware MPI.</p>""",
                "results_chart": {"title": "Training throughput of mixed NVIDIA+AMD run relative to single-vendor runs", "unit": "x", "note": "Section 5.3: average speedups of 1.38x over NVIDIA-only (NCCL) and 2.69x over AMD-only (RCCL).",
                                  "bars": [{"label": "AMD-only (RCCL)", "value": 1.0}, {"label": "NVIDIA-only (NCCL)", "value": 1.95}, {"label": "NVIDIA+AMD (HetCCL)", "value": 2.69}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The barrier to mixed-vendor training is the communication library, not the frameworks; a drop-in backend removes it.</li>
<li>Reusing vendor libraries inside each vendor's island keeps homogeneous performance intact.</li>
<li>Heterogeneity needs load balancing at the micro-batch level or the slow vendor sets the pace.</li>
<li>Limitation: evaluated on 16 PCIe GPUs; NVLink-class scale-up fabrics and larger clusters are untested. The NVIDIA-only bar is derived from the two stated ratios.</li>
</ul>""",
            },
        },
        {
            "slug": "asyncmesh",
            "title": "AsyncMesh: Fully Asynchronous Optimization for Data and Pipeline Parallelism",
            "authors": "Thalaiyasingam Ajanthan et al. (Pluralis Research, Australian National University)",
            "url": "https://openreview.net/forum?id=5e4wynkfYC",
            "pdf": "https://arxiv.org/pdf/2601.22442",
            "topics": ["distributed training", "pipeline parallelism"],
            "problem": "Data and pipeline parallelism both need fast interconnects: pipeline stages exchange activations and gradients in lock step, and data-parallel replicas all-reduce every step. This confines training to co-located clusters and makes it impossible over internet-grade links or with heterogeneous, unreliable devices.",
            "solution": "Make both axes asynchronous. Pipeline stages update independently, and staleness is compensated with a Nesterov-style weight look-ahead. Data-parallel replicas of the same stage do not all-reduce gradients; they exchange sparse partitions of their weights asynchronously, overlapped with training, with an exponential-moving-average correction to keep replicas in consensus. Convergence guarantees are given for both.",
            "key_result": "On language models up to 1B parameters the approach matches the fully synchronous baseline while significantly reducing communication overhead (from the abstract; no headline number in the abstract).",
            "detail": {
                "problem_html": """<p>In a 2D mesh of pipeline stages and data-parallel replicas, synchronous training has two barriers: each pipe moves forward and backward in lock step, and replicas pause to average. Both assume high bandwidth and similar device speeds. Compression and scheduling tricks lower communication but keep the barriers.</p>
<p>Asynchrony removes the barriers and allows heterogeneous hardware to run at full speed, but introduces staleness: a stage computes gradients for weights that have since changed, and replicas drift apart. Prior asynchronous pipeline work handled only the pipeline axis.</p>""",
                "method_html": """<p><strong>Asynchronous pipeline.</strong> Each stage alternates forward and backward passes on whatever microbatches are available and updates its weights immediately. Delay depends on stage depth, and earlier work by the same group showed that extrapolating along the previous update direction (a Nesterov look-ahead) compensates for it. AsyncMesh uses NAdamW with high momentum for this.</p>
<p><strong>Asynchronous sparse averaging across replicas.</strong> Instead of exact gradient all-reduce, peers that hold the same stage periodically exchange a sparse subset (a partition) of their weights and average it, in the background while training continues. Different partitions are exchanged at different times, so communication per step is a small fraction of the model.</p>
<p><strong>EMA correction.</strong> Because the average arrives late, replicas apply the stale average through an exponential-moving-average based correction with an adaptive coefficient, which keeps them close to consensus. The paper proves convergence for sparse averaging and for asynchronous updates.</p>
<p>The method underpins Pluralis's Agora system for collaborative training over the internet.</p>""",
                "method_diagrams": [
                    {"title": "SyncMesh versus AsyncMesh (2 replicas, 3 stages)", "ascii": """SyncMesh:  pipe1 S1 S2 S3  -- lock-step F/B --  | all-reduce, all wait |
           pipe2 S1 S2 S3  -- lock-step F/B --  |                      |
AsyncMesh: pipe1 S1 S2 S3  each stage: F,B,update now (Nesterov look-ahead)
           pipe2 S1 S2 S3
                 |  |  |   same-stage peers swap SPARSE weight partitions
                 v  v  v   in the background; apply with EMA correction
no idle time for PP communication or DP averaging"""},
                ],
                "results_html": """<p>Experiments train GPT-style language models (a 163M model with context 1024, 12 layers and the GPT-2 tokenizer, up to a 1B model trained to convergence) in several DP by PP configurations, comparing validation loss of the averaged consensus model against FullSync (ideal synchronous training) and against asynchronous training with dense averaging (DPAvg).</p>
<p>AsyncMesh matches the synchronous baseline's validation performance in the tested configurations, including a heterogeneous setup with strongly varying device speeds where the small loss gap is outweighed by wall-clock gains. Sparse averaging is robust to FP8 quantization of the exchanged weights while dense averaging degrades in BF16 and diverges in FP8, making AsyncMesh 40x more communication efficient than DPAvg. Ablations show the EMA correction helps early training.</p>""",
                "results_chart": None,
                "results_ascii": """relative communication volume (paper, quantized averaging study)
DPAvg (dense async)       |########################################| 40
AsyncMesh (sparse + FP8)  |#                                       |  1""",
                "takeaways_html": """<ul>
<li>Removing barriers on both parallelism axes is what makes training over slow, heterogeneous links feasible.</li>
<li>Staleness is manageable with look-ahead for pipelines and EMA-corrected sparse averaging for replicas.</li>
<li>Complements DiLoCo-style infrequent synchronization (NeurIPS 2025) by also decoupling pipeline stages.</li>
<li>Limitation: validated up to 1B parameters; wall-clock gains are reported qualitatively or as idealized estimates.</li>
</ul>""",
            },
        },
    ],
}
