CONF = {
    "conf": "osdi", "year": 2026, "name": "OSDI 2026",
    "full_name": "20th USENIX Symposium on Operating Systems Design and Implementation",
    "dates": "July 13 to 15, 2026, Seattle, WA",
    "url": "https://www.usenix.org/conference/osdi26/technical-sessions",
    "status": "held",
    "topics": ["KV cache", "LLM serving", "MoE training", "RL post-training", "training reliability", "ML compilers"],
    "summary_html": """<p>OSDI 2026 was by far the largest ML-systems program of the three years. ML now filled whole named sessions: "KV Cache and Long Context", "LLM Training at Scale", "RL Training at Scale", "Expert Mixture", "Training Reliability and Silent Errors", "Resource-Efficient LLM Serving" and "GPU Compilers and Kernels", plus ML papers in the agentic, accelerator-virtualization and fleet-scheduling sessions. Many of them were operational-systems papers from ByteDance, Alibaba and NVIDIA, describing deployments at 10K GPUs and more.</p>
<p>Two themes were new compared with 2025. <strong>Reinforcement-learning post-training</strong> became a systems problem of its own, with rollout and training phases on different clusters (Weave, RLinf, DynaRL, RollArt, Seer, RobustRL). And <strong>MoE at scale</strong> drove work on heterogeneous pipelines (Tessera) and portable expert-parallel communication (UEP). On serving, the focus moved from scheduling single requests to the memory hierarchy: <strong>Strata</strong>'s hierarchical context caching for long contexts and <strong>Prism</strong>'s GPU memory ballooning for many models per GPU.</p>
<p>Standouts: the Jay Lepreau Best Paper went to ByteDance's study of <strong>data pipelines for LLM pre-training</strong>, which kept HDFS and fixed checkpoint and data-loading bottlenecks with storage-side changes; <strong>MPK</strong> compiled whole multi-GPU inference into one persistent mega-kernel; <strong>AEGIS</strong> reported silent data corruption detection over 35 million GPU-hours of production training. Reliability (SDCs, interruptions, debugging) received a whole session, continuing the 2025 straggler and silent-error work.</p>""",
    "papers": [
        {
            "slug": "strata",
            "title": "Strata: Hierarchical Context Caching for Long Context Language Model Serving",
            "authors": "Zhiqiang Xie et al. (Stanford University, NVIDIA, Shanghai Jiao Tong University, University of Colorado Boulder, Carnegie Mellon University, University of Michigan)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/xie-zhiqiang",
            "pdf": "https://www.usenix.org/system/files/osdi26-xie-zhiqiang.pdf",
            "topics": ["KV cache", "LLM serving"],
            "problem": "Long-context serving reuses cached KV states across requests, but GPU memory holds only a few long contexts (about 0.3M tokens of Llama-8B in 40 GB), so systems spill the cache to CPU memory and SSD. Naive hierarchical caching becomes I/O bound: paged KV layouts turn loads into many tiny transfers that waste PCIe bandwidth, cache loading stalls prefill, and schedulers ignore loading cost and 'delay hits', concurrent requests for a context whose cache miss is still being served.",
            "solution": "Use GPU-assisted I/O, small GPU kernels on a few SMs that move many small KV pages between GPU and CPU memory directly and transform the layout on the way, so the GPU keeps its fine-grained paged layout while lower tiers use a layout suited to large transfers; and add a cache-aware scheduler that merges delay hits, builds batches with enough prefill compute to hide loading, and fills unavoidable stalls with complementary work such as decode batches.",
            "key_result": "Up to 5x higher throughput than vLLM-LMCache and 3.75x higher than NVIDIA TensorRT-LLM on long-context workloads, without hurting short-context performance (from the abstract).",
            "detail": {
                "problem_html": """<p>Applications such as document QA, agents with long tool histories and multi-turn chats repeatedly query contexts of hundreds of thousands of tokens. Recomputing the prefill each time is prohibitive, so engines cache KV states by prefix and extend the cache to CPU DRAM, local SSD or remote pools. In principle this turns repeated prefills into loads.</p>
<p>In practice the loads are slow. Engines use small pages for the GPU cache (32, 16 and 1 tokens in TensorRT-LLM, vLLM and SGLang) because larger pages lower cache hit rates and raise TTFT; on an H200 with Mistral-24B, TTFT rose up to 2x on average and 2.9x at P90 at the largest page sizes. But a small page of one layer is only a few KB, and by Little's law achieved bandwidth is concurrency times transfer size over latency, so thousands of tiny <code>cudaMemcpyAsync</code> calls cannot saturate PCIe.</p>
<p>Scheduling adds two more problems. A scheduler that treats the GPU as the only resource forms batches whose loads cannot be hidden behind compute, so prefill stalls; even with efficient I/O up to 24% of prefill time remained stalled on loading. And with agentic workloads many requests hit the same context at once (38% of requests in the Mooncake agent trace share a 6k-token prefix with another request within one second), so while the first miss is loading, the others miss too and trigger redundant loads or recomputes.</p>""",
                "method_html": """<p><strong>GPU-assisted I/O with decoupled layouts.</strong> Instead of issuing one DMA copy per small page, Strata moves KV pages between GPU and CPU memory with an I/O kernel whose threads read and write host memory directly, so thousands of fragmented pages are handled with high concurrency. The kernel is launched as a small number of large CUDA blocks so the hardware scheduler confines it to very few SMs (as few as one): with two blocks of 1024 threads it reaches 48 GB/s while slowing a concurrent prefill by under 5% and decoding by about 10%. Because the copy is done by GPU threads, layout transformation is nearly free, so the GPU keeps the small-page, layer-first layout that attention and prefix caching want while CPU memory and SSD use a layout organized for large transfers. Host-GPU loads overlap with prefill layer by layer; SSD loads use a best-effort policy because storage latency is higher and less predictable.</p>
<p><strong>Delay-hit mitigation.</strong> The scheduler tracks contexts whose loads are in flight. A new request for such a context waits for the ongoing load instead of issuing another load or a recompute, and requests for the same context are grouped once it lands.</p>
<p><strong>Load-aware batch balancing.</strong> When forming a batch the scheduler estimates each request's loading time and its prefill compute, and pairs cache-hit requests (mostly I/O) with requests that have substantial new prefill compute, so that loading of the next layers overlaps with useful computation instead of stalling the GPU.</p>
<p><strong>Complementary work.</strong> When a stall is unavoidable, for example a large load with little compute available, the scheduler inserts other work, typically decode batches that are memory bound and independent of the pending load, to keep the GPU busy. Strata is integrated into SGLang (alongside its HiCache hierarchical cache) and is deployed in production at several AI companies.</p>""",
                "method_diagrams": [
                    {"title": "GPU-assisted I/O with decoupled layouts", "ascii": """GPU HBM: paged, layer-first layout, page = 1-32 tokens, scattered
  [p17][p03][p88][p41] ...     <- attention kernels, prefix cache
     ^          |
     |  I/O kernel on 1-2 SMs: GPU threads read/write host memory
     |  directly, thousands of small pages at once, layout converted
     |  in flight (48 GB/s with 2 blocks x 1024 threads)
     |          v
CPU DRAM: layout organized for large transfers  <-> SSD (best effort)
baseline: one cudaMemcpyAsync per small page -> PCIe underutilized"""},
                    {"title": "Cache-aware scheduling", "ascii": """queue: R1 (hit, 100k cached), R2 (miss, same ctx as R1), R3 (new 8k prompt)
delay hit:  R2 waits on R1's in-flight load, no second load or recompute
batch:      R1 load overlapped with R3 prefill compute (balanced batch)
stall left? insert decode batch D while the load finishes
GPU:  [R3 prefill .........][D decode][R1 R2 attend on loaded KV]
PCIe: [R1 KV load ......................]"""},
                ],
                "results_html": """<p>Three platforms: a node with 8 NVIDIA H200 GPUs and 1.6 TB DRAM, a node with 8 H20 GPUs and an NVMe drive (7 GB/s) for SSD tiers, and a GH200 Grace Hopper node. Workloads are LooGLE and NarrativeQA (long documents queried repeatedly), ReviewMT (multi-agent paper reviewing) and ShareGPT for short contexts, with Poisson arrivals, on Llama-8B, Qwen2.5-14B and Mistral-24B. Baselines are SGLang with and without HiCache, vLLM with LMCache, and TensorRT-LLM, measured by average TTFT and output token throughput.</p>
<p>Non-hierarchical caches collapse on long contexts because GPU memory runs out and prefills are recomputed; hierarchical systems reach about 95% hit rate by using CPU memory. Among those, Strata delivers the best throughput-latency curves, up to <strong>5x the throughput of vLLM-LMCache</strong> and <strong>3.75x of TensorRT-LLM</strong>, and also beats SGLang-HiCache; with Llama-8B on LooGLE it reaches up to 3.2x over the strongest alternatives. On ShareGPT it matches the baselines, so short-context serving is not penalized.</p>""",
                "results_chart": {"title": "Throughput speedup of Strata on long-context workloads (abstract)", "unit": "x", "note": "Abstract: up to 5x over vLLM-LMCache and up to 3.75x over TensorRT-LLM; per-dataset curves in Figure 8. Each bar is Strata relative to that baseline.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "Strata vs TensorRT-LLM", "value": 3.75}, {"label": "Strata vs vLLM-LMCache", "value": 5.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Hierarchical KV caching is an I/O system; page size that suits attention is the wrong unit for PCIe and SSD.</li>
<li>Letting a few GPU threads perform fine-grained copies, instead of one DMA per page, saturates PCIe and makes layout conversion between tiers nearly free.</li>
<li>Schedulers must treat cache loading as a resource and handle delay hits, which become common in agentic workloads.</li>
<li>Integrated into SGLang and deployed in production; complements Prism and the KV offloading papers in the same session.</li>
<li>Limitation: gains concentrate on long, reused contexts, and the I/O kernel takes a small slice of SMs from prefill and decode.</li>
</ul>""",
            },
        },
        {
            "slug": "prism",
            "title": "Prism: Cost-Efficient Multi-LLM Serving via GPU Memory Ballooning",
            "authors": "Shan Yu et al. (UCLA, UC Berkeley, Harvard, CMU, Intel, Stanford, LMSYS, ByteDance, Alibaba Cloud, Rice University and others)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/yu-shan",
            "pdf": "https://www.usenix.org/system/files/osdi26-yu-shan.pdf",
            "topics": ["LLM serving", "GPU sharing", "KV cache"],
            "problem": "Providers must keep many LLMs available, most of them low-volume, and the usual answer is a dedicated GPU group per model, which wastes capacity. Space sharing (colocating models, as in MuxServe) and time sharing (swapping models in and out) each fit some load patterns, but production traces show bursty groups of models that become active together and shift over time, and static memory partitions cannot follow them.",
            "solution": "Make GPU memory elastic across models with a balloon driver, kvcached: each engine reserves a large virtual address space, and physical pages are mapped on demand, so memory can be reclaimed from idle models (to load another model's weights, time sharing) or from low-rate models' KV cache (to grow a busy model's cache, space sharing). A control plane places models to balance KV pressure and arbitrates requests by SLO slack.",
            "key_result": "Up to 3.3x higher TTFT SLO attainment and 2x higher TPOT attainment with the same GPUs, or over 2x cost reduction or 3.5x more requests at the same attainment, versus the state of the art (Section 1); kvcached is deployed on 10K+ GPUs.",
            "detail": {
                "problem_html": """<p>Inference platforms host thousands of base and fine-tuned models. To meet SLOs, the default practice dedicates a model-parallel GPU group to each model, which guarantees responsiveness but leaves most of the capacity idle for low-traffic models. As token prices fall, this under-utilization is the main cost problem.</p>
<p>Two families of sharing exist. <strong>Space sharing</strong> colocates several models on the same GPUs with fixed memory splits, which works for small, steadily used models. <strong>Time sharing</strong> keeps only active models resident and swaps the rest, which works for sporadic models but pays activation latency. Analysis of production traces shows neither fits: sets of models become active together in bursts and the sets change over time. Static partitions strand memory, for instance one model's unused KV reservation cannot be lent to a colocated model whose load surges, and engine activation is slow because engines assume they own the whole GPU from startup.</p>""",
                "method_html": """<p><strong>Balloon driver (kvcached).</strong> Borrowing from VM memory ballooning, Prism decouples virtual and physical GPU memory for serving engines. At startup an engine reserves a large virtual range for its KV cache, but physical pages are allocated and mapped only when needed and can be unmapped and returned when demand falls. The same pool supports both sharing modes: shrinking an idle model frees memory for another model's weights (time sharing), and shrinking a low-rate model's KV cache lets a busy colocated model grow (space sharing). Engines keep using PagedAttention unchanged on top of the virtual range.</p>
<p><strong>Fast activation.</strong> When a model must be brought in, Prism chunks its weights, loads the chunks in parallel through several GPUs on the node, and aggregates them on the target GPU over NVLink, streaming per weight tensor to limit interference with running models.</p>
<p><strong>Demand-complementary placement.</strong> A global scheduler places models on GPU groups to minimize the <strong>KV pressure ratio</strong>, roughly the models' KV memory demand relative to free capacity, so models whose bursts do not coincide share GPUs and every GPU keeps headroom for ballooning.</p>
<p><strong>Slack-aware request arbitration.</strong> Each GPU's local scheduler estimates each request's time slack against its TTFT and TPOT targets and admits requests in that order, so memory and compute go to latency-critical requests first when models contend.</p>""",
                "method_diagrams": [
                    {"title": "Memory ballooning across colocated models on one GPU", "ascii": """GPU physical memory pool (pages)
model A virtual KV range: [mapped][mapped][  reserved, unmapped   ]
model B virtual KV range: [mapped][  reserved, unmapped           ]
model C (idle): weights resident
 A bursts     -> kvcached maps more pages into A's range
 B goes quiet -> unmap B's pages back to the pool
 C idle long  -> evict C's weights, load model D (time sharing)"""},
                    {"title": "Prism control plane", "ascii": """          +------------------------------+
traces -> | global placement: minimize   |  which models share which GPU group
          | KV pressure ratio            |
          +------+----------------+------+
                 v                v
         GPU group 1          GPU group 2
         local scheduler:     slack-aware admission per request
         kvcached balloon:    map/unmap KV pages per model"""},
                ],
                "results_html": """<p>Evaluated with two production traces (Arena-Chat and Hyperbolic) and 58 LLMs of various sizes and architectures on clusters with up to 32 H100 GPUs, using common tensor-parallel settings (TP=4 for 32B, TP=4 or 8 for 70B). Baselines are static partitioning (SPartition), MuxServe++ (an improved MuxServe), QLM (time sharing) and ServerlessLLM; per-model SLOs are set from P95 TTFT and TPOT measured on dedicated GPUs.</p>
<p>With the same number of GPUs Prism achieves up to <strong>3.3x higher TTFT SLO attainment</strong> and <strong>2x higher TPOT attainment</strong>; at a fixed attainment target it needs over 2x fewer GPUs or serves 3.5x more requests. Serving all 58 models, Prism reaches nearly 99% TTFT attainment with 16 GPUs where MuxServe++ needs 32. Ablations show cross-model memory coordination raises throughput when one colocated model surges, demand-aware placement balances load across GPUs, and slack-aware admission improves the stricter model's TTFT attainment by more than 40%. Production deployments at two companies report higher throughput and revenue per GPU.</p>""",
                "results_chart": {"title": "GPUs needed for ~99% TTFT attainment, 58 models (Figure 9a)", "unit": "GPUs", "note": "Section 7 / Figure 9a: Prism reaches nearly 99% TTFT attainment with 16 GPUs; MuxServe++ needs 32 GPUs for similar attainment.",
                                  "bars": [{"label": "MuxServe++", "value": 32}, {"label": "Prism", "value": 16}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Elastic GPU memory unifies space sharing and time sharing; the policy decides how far to inflate or deflate each model.</li>
<li>Virtual-physical decoupling from OS and hypervisor memory management carries over directly to KV caches.</li>
<li>Placement should pair models whose bursts are complementary so ballooning always has headroom.</li>
<li>kvcached is open source and deployed on more than 10K GPUs; it composes with existing engines' PagedAttention.</li>
<li>Limitation: swapping a model in still costs weight loading time, and colocated models still share compute.</li>
</ul>""",
            },
        },
        {
            "slug": "mpk",
            "title": "MPK: A Compiler and Runtime for Mega-Kernelizing Tensor Programs",
            "authors": "Xinhao Cheng et al. (Carnegie Mellon University, Tsinghua University, NVIDIA, University of Michigan, Peking University)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/cheng",
            "pdf": "https://www.usenix.org/system/files/osdi26-cheng.pdf",
            "topics": ["ML compilers", "GPU kernels", "LLM serving"],
            "problem": "Inference engines launch one kernel per operator, and kernel boundaries act as device-wide barriers: dependent operators run strictly in sequence, the next operator cannot prefetch its data while the current one computes, and inter-GPU communication cannot overlap with the computation around it. For low-batch decoding, where each operator is short, launch overhead and these barriers are a large share of latency.",
            "solution": "Compile the whole multi-GPU model into one persistent mega-kernel. The compiler lowers the tensor program into a tGraph whose nodes are tasks for individual SMs and whose edges are fine-grained dependencies, and an in-kernel runtime executes the tasks with event-driven, decentralized schedulers on a few reserved SMs, enabling cross-operator pipelining and compute-communication overlap.",
            "key_result": "Up to 1.7x lower end-to-end inference latency than kernel-per-operator LLM serving systems such as vLLM and SGLang, approaching hardware limits (from the abstract); for example Qwen3-8B decode on an A100 drops from 14.5 ms to 12.5 ms per token.",
            "detail": {
                "problem_html": """<p>Modern engines are fast at the operator level, with hand-tuned attention and GEMM kernels, CUDA graphs to cut launch cost, and NCCL for tensor-parallel communication. But they all keep the <strong>kernel-per-operator</strong> model. A kernel ends only when every thread block finishes, so the next operator cannot start on SMs that are already idle, and data for the next operator cannot be loaded into shared memory while the current one is computing.</p>
<p>Communication suffers the same way: an all-reduce kernel waits for the whole GEMM before starting, and the next operator waits for the whole all-reduce, even though each tile of data is ready much earlier. Manual mega-kernels (a hand-written low-latency kernel for Llama-1B, FlashDMoE for MoE) show the gains are real, but they are written per model and per GPU. The open question is how to produce such kernels automatically for arbitrary models, multi-GPU configurations and dynamic workloads such as MoE.</p>""",
                "method_html": """<p><strong>tGraph.</strong> MPK's compiler takes a PyTorch program (as a <code>torch.compile</code> backend) and an inference configuration and lowers each operator into tasks, each executed by one SM on a tile of the output. Edges between tasks are expressed through <strong>events</strong>: a task triggers an event when done, and a dependent task can start once the events it waits on have fired. Because dependencies are per tile, a task of the next operator can start as soon as the tiles it reads exist. Compiler passes perform event fusion, graph normalization and linearization to reduce synchronization, and generate CUDA code for each task: MPK uses the Mirage superoptimizer to find an optimized thread-block graph per task and the Mirage compiler to emit it, with NVSHMEM for in-kernel inter-GPU communication.</p>
<p><strong>In-kernel runtime.</strong> The mega-kernel is launched once and persists. A few SMs (four in all experiments, 16 scheduler warps) run schedulers; the rest run worker loops that fetch task descriptions from queues and execute them. Synchronization uses semaphores in device memory updated with atomic adds. Scheduling is <strong>decentralized</strong>: each scheduler assigns tasks using local state, avoiding global coordination.</p>
<p><strong>Task launch modes.</strong> Ahead-of-time launch pre-assigns tasks to workers, so a task needs only one synchronization (its triggering event) before running; just-in-time launch lets schedulers assign tasks dynamically for load balance, at the cost of extra worker-scheduler communication. MPK combines both, using JIT where work is imbalanced (attention over variable-length sequences, MoE experts). Workers prefetch upcoming task descriptions into shared memory, and shared memory is managed as pages so the next task's data can be loaded while the current task computes (cross-operator software pipelining).</p>
<p><strong>Multi-GPU and MoE.</strong> Communication is just another task type, so an all-reduce of a tile can start as soon as that tile is produced and the consuming task starts as soon as the reduced tile arrives. For MoE MPK adds a hybrid workload balancer that reads routing metadata at runtime and a fused gather-GEMM for experts.</p>""",
                "method_diagrams": [
                    {"title": "Kernel-per-operator versus one mega-kernel", "ascii": """kernel-per-operator:
 SMs: [RMSNorm]|barrier|[QKV GEMM]|barrier|[attn]|barrier|[allreduce]|...
      each boundary waits for the slowest block, no prefetch across ops

MPK mega-kernel (launched once):
 SM 0-3:   schedulers (event queues, decentralized)
 SM 4-131: workers  [norm t0][gemm t0][attn t0][ar t0][gemm t5]...
                         [norm t1][gemm t1][attn t1]...
 a task starts when the events for its input tiles fire"""},
                    {"title": "tGraph: tasks and events", "ascii": """GEMM tile tasks  G0  G1  G2  G3
                  \\  /    \\  /
 events            e0      e1        (tile rows ready)
                   |        |
 all-reduce tasks AR0      AR1       (start before G2,G3 finish)
                   |        |
 next-op tasks    N0       N1        (prefetch data while AR runs)"""},
                ],
                "results_html": """<p>Evaluated on NVIDIA A100, H100 and B200 GPUs with five widely used LLMs, dense and mixture-of-experts, against vLLM and SGLang as kernel-per-operator baselines, using controlled request streams (64-token prompts, 1024 output tokens) to isolate system effects. MPK reserves four SMs for scheduling on every GPU.</p>
<p>For single-batch decoding MPK improves end-to-end performance by <strong>1.0x to 1.7x</strong> across models and hardware; for Qwen3-8B on one A100 per-token decode latency drops from 14.5 ms (vLLM and SGLang) to 12.5 ms. For the MoE model Qwen3-30B-A3B on B200, MPK's hybrid balancing gives about 1.14x to 1.18x lower MoE runtime than SGLang's MoE path across batch sizes 1 to 16. Multi-GPU experiments show that fine-grained overlap of communication tasks keeps scaling efficient, and ablations isolate the contribution of AOT/JIT launch, prefetching and paged shared memory.</p>""",
                "results_chart": {"title": "Qwen3-8B per-token decode latency on A100 (Section 6)", "unit": "ms", "note": "Section 6: vLLM and SGLang 14.5 ms per token, MPK 12.5 ms per token for Qwen3-8B on one A100 at batch size 1.",
                                  "bars": [{"label": "vLLM / SGLang", "value": 14.5}, {"label": "MPK", "value": 12.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Kernel boundaries are synchronization barriers; removing them unlocks cross-operator pipelining and fine-grained compute-communication overlap.</li>
<li>An SM-level task graph with events is the right representation for that, and it can be generated automatically from PyTorch.</li>
<li>Gains are largest where operators are short: low-batch decoding and latency-critical serving.</li>
<li>Builds on Mirage (OSDI 2025); the same program had Syncopate attacking overlap inside single fused kernels.</li>
<li>Limitation: up to 1.7x in latency at small batch; reserving SMs and persistent execution matter less for large-batch throughput serving.</li>
</ul>""",
            },
        },
        {
            "slug": "uep",
            "title": "UEP: Portable Expert-Parallel Communication",
            "authors": "Ziming Mao et al. (UC Berkeley, UC Davis, UW Madison, AMD, Tsinghua University, AWS, Broadcom, ICSI)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/mao-ziming-uep",
            "pdf": "https://www.usenix.org/system/files/osdi26-mao-ziming-uep.pdf",
            "topics": ["MoE training", "collective communication", "GPU networking"],
            "problem": "MoE models dispatch each token to the GPUs holding its chosen experts and combine the results, a fine-grained all-to-all that libraries like DeepEP make fast by letting GPU threads post RDMA operations directly to the NIC (IBGDA). That requires tight GPU-NIC vertical integration and in-order delivery, so it runs only on NVIDIA GPUs with NVIDIA NICs, not on AMD GPUs, Broadcom NICs or cloud fabrics like AWS EFA.",
            "solution": "Keep GPU-initiated, token-level semantics but move the NIC interaction to the CPU: GPUs write compact token-routing commands into a high-throughput GPU-CPU channel, multithreaded CPU proxies issue GPUDirect RDMA through standard libibverbs on the GPUs' behalf, and the ordering that EP modes require is emulated with RDMA immediate data on NICs that do not guarantee ordering.",
            "key_result": "2.1x higher dispatch and combine throughput than the best existing EP solution on EFA, up to 40% higher SGLang token throughput on NVIDIA+EFA, and up to 45% higher DeepSeek-V3 training throughput on 16 AMD+Broadcom nodes (from the abstract).",
            "detail": {
                "problem_html": """<p>Leading LLMs are MoEs, and expert parallelism puts different experts on different GPUs. Each layer performs <strong>dispatch</strong> (send each token's activation to the GPUs of its top-k experts) and <strong>combine</strong> (send the expert outputs back). Volumes per destination depend on routing and change every step, so bulk collectives from NCCL or RCCL are a poor fit; DeepEP instead lets GPU threads write individual tokens to remote GPUs as soon as routing is known.</p>
<p>DeepEP depends on NVIDIA's IBGDA, where GPU threads write directly to the NIC's doorbell and queue structures through MMIO. Supporting m GPU vendors and n NIC vendors this way needs O(m x n) integrations. AMD GPUs lack an equivalent hardware path to arbitrary NICs, and AWS EFA's SRD transport does not deliver in order, which DeepEP's low-latency modes rely on. GPU threads also have no visibility into congestion, so deployments need carefully tuned networks.</p>""",
                "method_html": """<p><strong>GPU-CPU control channel.</strong> When a GPU kernel decides where tokens go, it writes compact commands (destination, offsets, sizes) into ring buffers in host-visible memory rather than touching the NIC. The channel is designed to minimize PCIe traversals per command and reaches millions of messages per second from GPUs to CPUs.</p>
<p><strong>CPU proxies.</strong> Multiple CPU threads poll the rings and issue GPUDirect RDMA writes with libibverbs, which every NIC vendor supports, so the data still moves directly between GPU memories; only control goes through the CPU. Supporting a new GPU needs only the channel, giving O(m) effort instead of O(m x n). The CPU can also batch and pace operations, which GPU threads cannot.</p>
<p><strong>Ordering emulation.</strong> DeepEP's modes assume that a completion flag written after the data arrives after the data. On NICs without ordering, UEP embeds sequence information in RDMA immediate data (a field standardized in the RoCEv2 header and widely supported), and the receiver holds messages such as atomic flag updates until all earlier corresponding writes have completed, restoring the required semantics on EFA.</p>
<p><strong>Integration.</strong> UEP is a drop-in replacement for DeepEP-compatible applications with no code change, and runs on NVIDIA and AMD GPUs with EFA, ConnectX and Broadcom Thor-2 NICs, plugging into SGLang and Megatron-LM (including AMD's Primus).</p>""",
                "method_diagrams": [
                    {"title": "IBGDA-style versus UEP", "ascii": """IBGDA (DeepEP):   GPU threads --MMIO doorbell--> NIC --RDMA--> remote GPU
                  needs GPU-NIC co-design, in-order NIC, O(m x n) ports

UEP:              GPU threads --compact cmds--> ring buffer (host-visible)
                                                   |
                              CPU proxy threads (poll, batch, pace)
                                                   | libibverbs (any NIC)
                  GPU memory ====GPUDirect RDMA data====> remote GPU memory
                  ordering: immediate data + receiver-side counters"""},
                    {"title": "MoE layer with expert parallelism", "ascii": """GPU r: router picks top-k experts per token
  dispatch: tokens -> GPUs holding those experts   (uneven, per step)
  experts compute on received tokens
  combine:  outputs -> back to token owners, weighted sum
UEP handles both directions token by token, on any GPU + NIC pair"""},
                ],
                "results_html": """<p>Testbeds span NVIDIA GPUs (including H200) with AWS EFA and with ConnectX InfiniBand, and AMD GPUs with Broadcom Thor-2 and with InfiniBand. Baselines are NCCL and RCCL, DeepEP where it runs, Perplexity's MoE kernels (PPLX), and a CPU-assisted alternative.</p>
<p>On EFA, UEP's dispatch and combine throughput is <strong>2.1x</strong> that of the best existing EP solution. In SGLang with EP=32 on a prefill-heavy workload, Qwen3-235B reaches 62K tokens/s against 44K for NCCL (<strong>about 40% higher</strong>); DeepSeek-R1 reaches 74K tokens/s at EP=32, a configuration NCCL cannot run, with CPU utilization rising from 8% to 22%. Megatron-LM training on 32 H200 GPUs over EFA gains 12% to 24% TFLOPS over NCCL, and on 16 AMD nodes with Broadcom NICs a down-scaled DeepSeek-V3 trains up to <strong>45% faster</strong> than with RCCL.</p>""",
                "results_chart": {"title": "SGLang input throughput, Qwen3-235B at EP=32 on NVIDIA+EFA (Section 5)", "unit": "K tokens/s", "note": "Section 5.2: UEP 62K tokens/s versus 44K tokens/s for NCCL on a prefill-heavy workload (Figure 9).",
                                  "bars": [{"label": "NCCL", "value": 44}, {"label": "UEP", "value": 62}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Fine-grained, GPU-initiated communication does not require the GPU to drive the NIC; a fast GPU-to-CPU command channel plus CPU proxies preserves most of the benefit.</li>
<li>Portability across GPU and NIC vendors is an architectural property: moving NIC control to the CPU turns O(m x n) ports into O(m).</li>
<li>Ordering assumptions baked into EP libraries can be emulated in software with immediate data.</li>
<li>Companion to UCCL-Tran (same session, overlapping authors), which moves the RDMA control path to the CPU for collectives.</li>
<li>Limitation: costs extra CPU cores, and GPU-NIC-native paths can still win on NVIDIA hardware with InfiniBand.</li>
</ul>""",
            },
        },
        {
            "slug": "tessera",
            "title": "Tessera: A Holistic Pipeline Parallelism Framework for Trillion-Parameter Heterogeneous MoE Training",
            "authors": "Weifang Hu et al. (Huazhong University of Science and Technology, Alibaba Cloud)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/hu-weifang",
            "pdf": "https://www.usenix.org/system/files/osdi26-hu-weifang.pdf",
            "topics": ["MoE training", "training parallelism"],
            "problem": "Pipeline systems partition layers into stages assuming uniform Transformer blocks and serial per-layer costs. Models like Qwen3-Next mix sparse MoE with different attention variants, and once expert-parallel communication is overlapped with computation each layer combination hides a different fraction of its communication, so partitions that look balanced on serial cost are imbalanced in practice. At 10K+ GPUs, MoE routing variation also creates transient idle slots that a static plan cannot anticipate.",
            "solution": "Co-optimize partitioning and overlap: synthesize a fine-grained overlap schedule for each layer combination, profile its post-overlap cost, and partition stages to balance those measured costs; at runtime, a dynamic bubble optimizer reads routing metadata to predict idle slots and fills them with movable deferred tasks.",
            "key_result": "20% to 33% higher throughput than Alibaba's production baseline across five workloads at 4,096 to 12,288 GPUs, 39% MFU on a trillion-parameter model, and up to 1.24x higher MFU than Megatron-Core MoE with public recipes (from the abstract).",
            "detail": {
                "problem_html": """<p>Trillion-parameter models are trained with pipeline parallelism across thousands of accelerators, splitting the layers into stages and streaming microbatches through them, usually with interleaved virtual stages to shrink bubbles. Expert parallelism inside each stage adds all-to-all dispatch and combine for every MoE layer, and production systems hide that communication by interleaving it with the computation of another microbatch.</p>
<p>Existing planners choose stage boundaries from the serial cost of each layer. With homogeneous layers that is fine, but the Qwen family now combines MoE with different attention variants, and how much communication a pair of overlapped chunks can hide depends on the hardware resources each uses. The paper calls this a cyclic dependency: the right partition depends on post-overlap cost, but post-overlap cost depends on which layers end up together in a stage. Plans based on serial cost become imbalanced once overlap is applied.</p>
<p>At runtime, the number of tokens routed to each expert fluctuates across iterations, so all-to-all and expert compute durations vary, producing short idle slots that differ every step.</p>""",
                "method_html": """<p><strong>Overlap scheduler.</strong> For each combination of layer types that can co-occur in an overlapped pair (for example a backward chunk of one microbatch with a forward chunk of another), Tessera decomposes operations and synthesizes an interleaving that hides as much expert-parallel communication as possible, replacing one fixed overlap strategy with a specialized one per combination. Each synthesized schedule is profiled on the target hardware.</p>
<p><strong>Overlap-aware partitioner.</strong> Using the profiled post-overlap costs, Tessera chooses stage boundaries that balance measured cost rather than serial arithmetic, breaking the cyclic dependency with a profile-then-partition sequence. One plan is generated for a model-parallel device mesh and replicated across data-parallel ranks, so planning cost does not grow with cluster size.</p>
<p><strong>Dynamic bubble optimizer.</strong> At runtime the optimizer monitors MoE routing metadata within each expert-parallel group to predict where idle slots will occur in the current step and fills them with deferred work that can be moved without breaking dependencies. It operates within an EP group without cross-replica coordination.</p>""",
                "method_diagrams": [
                    {"title": "Serial-cost versus overlap-aware partitioning", "ascii": """layers: [MoE+attnA][MoE+attnB][MoE+attnA][dense+attnB] ...
serial-cost plan:   stage0 = 10 units  stage1 = 10 units   (looks balanced)
after overlap:      stage0 hides 4 -> 6 units, stage1 hides 1 -> 9 units
                    -> stage0 idles every microbatch
Tessera: profile post-overlap cost per layer combination, then partition
                    stage0 = 8 units  stage1 = 8 units (balanced)"""},
                    {"title": "Filling routing-induced bubbles at runtime", "ascii": """EP rank timeline, step k (token counts per expert vary every step)
  [fwd chunk][A2A dispatch ....][expert][A2A combine][bwd chunk]
                    ^ idle slot predicted from routing metadata
Dynamic Bubble Optimizer inserts a movable deferred task:
  [fwd chunk][A2A dispatch ....][expert][A2A combine][bwd chunk]
             [deferred task ]"""},
                ],
                "results_html": """<p>Deployed on Alibaba's production clusters for Qwen3 and Qwen3-Next pre-training and compared with an internal production baseline, a Megatron-LM tuned by domain experts. Across five workloads spanning model scales, MoE sparsities and 4,096 to 12,288 GPUs, Tessera raises MFU by <strong>20% to 33%</strong>. A two-week trace of the 8,192-GPU Qwen3-XL job shows the phases: the static planner gave about a 13% immediate throughput gain (about 9% from load balancing, the rest from latency hiding), and enabling the dynamic bubble optimizer lifted MFU to <strong>39%</strong> and reduced throughput variability.</p>
<p>The paper is candid about limits: on Qwen3-Next-L at 8,192 GPUs, 73% of EP communication is hidden and exposed EP is 8.3% of iteration time, but on a 5,120-GPU Qwen3-Next-M run with fewer parameters per expert only 26% is hidden and exposed EP reaches 38.9%, because short GEMMs cannot cover the all-to-all. In controlled runs on 256 GPUs with public models (including Qwen3-235B) against Megatron-Core MoE with public recipes, Tessera reaches up to <strong>1.24x higher MFU</strong>.</p>""",
                "results_chart": {"title": "MFU gains reported for Tessera (abstract and Section 6)", "unit": "x", "note": "Abstract: 20% to 33% over the internal production baseline (upper value shown as 1.33x) and up to 1.24x over Megatron-Core MoE on 256 GPUs.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "vs Megatron-Core MoE (256 GPUs)", "value": 1.24}, {"label": "vs production baseline (best)", "value": 1.33}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Once communication is overlapped, serial per-layer cost is the wrong input to a pipeline partitioner; balance post-overlap cost instead.</li>
<li>Heterogeneous models need an overlap schedule per layer combination, not one global strategy.</li>
<li>MoE routing variance leaves bubbles that only a runtime mechanism can fill.</li>
<li>An operational-systems paper with production evidence at 12K GPUs, extending the planner line of nnScaler (OSDI 2024) and WLB-LLM (OSDI 2025).</li>
<li>Limitation: when experts are small relative to all-to-all volume, much communication stays exposed regardless of scheduling.</li>
</ul>""",
            },
        },
        {
            "slug": "syncopate",
            "title": "Syncopate: Efficient Multi-GPU AI Kernels via Automatic Chunk-Centric Compute-Communication Overlap",
            "authors": "Xinwei Qiang et al. (UC San Diego, George Mason University, OpenAI, Meta)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/qiang",
            "pdf": "https://www.usenix.org/system/files/osdi26-qiang.pdf",
            "topics": ["ML compilers", "collective communication", "GPU kernels"],
            "problem": "Collectives such as AllGather, ReduceScatter and All-to-All dominate the latency of tensor-parallel and expert-parallel layers even on NVLink, and distributed compilers overlap them only at stream level, with whole kernels. That granularity adds kernel launches, forces device-wide synchronization at kernel boundaries, and leaves SMs idle while the slowest tile or the communication tail finishes; hand-fused alternatives like Flux or ThunderKittens are written operator by operator.",
            "solution": "Introduce a communication chunk abstraction that separates how data is split for communication from the kernel's tile structure and from the backend that moves it. Given an ordinary Triton kernel and a chunk-level schedule (ported from a distributed compiler, written by the user or taken from templates), Syncopate's source-to-source compiler fuses them into one distributed kernel whose tiles wait only for the chunks they need, and autotunes chunk size, tile order and communication backend.",
            "key_result": "Average end-to-end speedup of 1.3x and up to 4.7x on multi-GPU workloads (from the abstract).",
            "detail": {
                "problem_html": """<p>In tensor-parallel LLM layers a GEMM is preceded by an AllGather or followed by a ReduceScatter, and in MoE layers by All-to-All. Distributed compilers such as Alpa and Mercury construct a communication plan from these collectives and then map whole compute and communication kernels onto CUDA streams to overlap them.</p>
<p>Kernel-level overlap leaves three inefficiencies, shown in the paper's motivating figure. Splitting computation into several shorter kernels to overlap with pieces of communication adds <strong>kernel launches</strong> and device-wide syncs. Within each launch, compute tiles run in waves on the SMs, so tiles whose input is already available still wait for the slowest tile of the current wave, leaving <strong>idle SMs</strong>. And the communication tail stretches whenever one chunk is late. Fine-grained overlap DSLs (TritonDistributed, ThunderKittens) and libraries (AsyncTP, Flux, FlashOverlap) solve this for specific operators, but each fused kernel is hand-built.</p>""",
                "method_html": """<p><strong>Communication chunks.</strong> A chunk is a unit of data on which a collective operation is applied over a set of ranks with explicit dependency control. A <strong>chunk schedule</strong> lists which chunks move when, independent of the kernel's tiles and of the mechanism used to move them. Schedules can come from existing distributed compilers, be written by users, or be instantiated from templates such as 1D and 2D swizzled AllGather and ReduceScatter.</p>
<p><strong>Kernel transformation.</strong> Syncopate takes a local Triton kernel (for example a GEMM or attention) and the chunk schedule and rewrites the kernel source: tiles are reordered so that computation follows chunk availability, tiles wait on signals for the chunks they read and signal the chunks they produce, and communication is issued from within the same kernel. Everything stays inside one fused kernel, so there are no extra launches or device-wide barriers, and the tile order can track communication progress while preserving cache locality.</p>
<p><strong>Backends and autotuning.</strong> Each chunk transfer can be realized by the copy engine, intra- or inter-SM TMA, or CUDA loads and stores on dedicated or co-located SMs, and the number of communication SMs can vary. The autotuner searches split factors, tile configurations and backends under hardware constraints such as minimum efficient copy-engine transfer sizes and TMA alignment; for instance communication-heavy All-to-All GEMM and GEMM all-reduce prefer intermediate split factors.</p>""",
                "method_diagrams": [
                    {"title": "Stream-level overlap versus chunk-centric fused kernel", "ascii": """stream-level (whole kernels):
 compute stream: [GEMM part 0]  [GEMM part 1]  [GEMM part 2]
 comm stream:          [RS 0]         [RS 1]         [RS 2]
 launches + barriers, idle SMs at wave tails, comm tail exposed

Syncopate (one fused kernel):
 SMs:  tiles ordered by chunk; tile t waits only for its input chunk
       [t0 t4 t8 | t1 t5 t9 | ...]  signal chunk c when its tiles finish
 comm: chunk c sent by copy engine / TMA / SM load-store as soon as ready"""},
                    {"title": "Compiler pipeline", "ascii": """local Triton kernel  +  chunk schedule (compiler / user / template)
            \\                 /
       Syncopate source-to-source compiler
       - reorder tiles to follow chunk availability
       - insert wait/signal on chunks, issue transfers in-kernel
       - autotune split factor, tile config, backend, comm SMs
            |
     fused distributed Triton kernel"""},
                ],
                "results_html": """<p>Evaluated on a server with 8 NVIDIA H100 GPUs connected by NVLink (900 GB/s aggregate), with CUDA 12.9, NVSHMEM 3.3.9 and PyTorch 2.7, on multi-GPU operators that dominate LLM workloads: AllGather-GEMM, GEMM-ReduceScatter, All-to-All-GEMM, GEMM all-reduce and attention patterns, plus end-to-end workloads. Baselines are ThunderKittens and TritonDistributed built-in operators, AsyncTP, Flux, Triton kernels with NCCL collectives, and operators produced by automatic distributed compilers.</p>
<p>Figures 8 and 9 compare Syncopate's generated operators against these hand-engineered and compiler-generated kernels across GEMM-based and irregular attention operators, including settings some baselines do not support (ThunderKittens supports only 8-GPU configurations). End to end it delivers an <strong>average 1.3x speedup and up to 4.7x</strong> on multi-GPU workloads. Sensitivity studies show different operators prefer different split factors and backends, which is why autotuning matters.</p>""",
                "results_chart": {"title": "End-to-end speedup on multi-GPU workloads (abstract)", "unit": "x", "note": "Abstract: average 1.3x, up to 4.7x; per-operator comparisons in Figures 8 and 9.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "Syncopate (average)", "value": 1.3}, {"label": "Syncopate (best)", "value": 4.7}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Compute-communication overlap should be expressed at chunk granularity inside one kernel, not by splitting kernels across streams.</li>
<li>Decoupling the chunk schedule from tile structure and transport backend lets plans be reused across operators and hardware.</li>
<li>Source-to-source transformation of ordinary Triton kernels makes fine-grained overlap automatic instead of hand-written.</li>
<li>Complements MPK in the same program: MPK fuses a whole model into one kernel, Syncopate fuses one operator with its collective.</li>
<li>Limitation: evaluated within one 8-GPU NVLink node; multi-node RDMA behavior is not the focus.</li>
</ul>""",
            },
        },
        {
            "slug": "llm-data-pipelines",
            "title": "Teaching the Old Dog New Tricks: Building Efficient Data Pipelines for Large-Scale LLM Pre-Training",
            "authors": "Luofan Chen et al. (University of Science and Technology of China, ByteDance Seed, ByteDance, Tsinghua University, Hefei Comprehensive National Science Center)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/chen-luofan",
            "pdf": "https://www.usenix.org/system/files/osdi26-chen-luofan.pdf",
            "topics": ["LLM training", "storage for training"],
            "problem": "Pre-training jobs on thousands of GPUs spend surprising amounts of time waiting on storage. Production traces at ByteDance show three underreported bottlenecks: companion evaluation jobs in remote datacenters read fresh checkpoints across datacenters, thousands of ranks restarting together overload the replicas of hot checkpoint files, and CPU-heavy decoding of images and video during data loading cannot keep up with GPUs in multimodal training.",
            "solution": "Keep the existing HDFS-based storage and exploit the fact that training I/O is predictable: replicate new checkpoints to evaluation datacenters ahead of time through a global namespace, raise the replication factor of files that will be hot before a restart begins, and offload data transformation to idle CPUs on storage nodes so decoded samples arrive just in time.",
            "key_result": "Wasted GPU hours per evaluation fall from 16,800 to 4,000, checkpoint loading at each training start is 40.8% shorter, and training stalls from data loading drop by 63.2% (from the abstract). Jay Lepreau Best Paper.",
            "detail": {
                "problem_html": """<p>The storage backbone is HDFS, chosen for cost and exabyte capacity, serving jobs from billion-parameter text models to trillion-parameter multimodal models. Three phenomena dominate the I/O-related waste. First, <strong>companion evaluation</strong>: an out-of-band pipeline periodically loads recent checkpoints and runs benchmarks in parallel with training, often in a remote datacenter because evaluation has different hardware needs, so every evaluation first pulls a large checkpoint across datacenters while its GPUs wait.</p>
<p>Second, <strong>startup contention</strong>: after a failure or reschedule all ranks load the checkpoint at the same time. Metadata and replicated-parameter files are read by thousands of ranks concurrently, so the few replicas of those files saturate their storage nodes and create tail latencies that block the whole job. Reactive replication does not help, because the contention window lasts tens of seconds and new replicas would compete for the already saturated network.</p>
<p>Third, the <strong>transformation wall</strong>: multimodal samples need video and image decoding, resizing, tokenization and packing. Host CPUs on training nodes cannot keep pace with GPU consumption, so the dataloader stalls training.</p>""",
                "method_html": """<p><strong>Predictive checkpoint replication.</strong> Evaluation follows a regular schedule, so as soon as a checkpoint is written the storage layer, using a global namespace that spans datacenters, replicates it to the datacenter where evaluation will run and prioritizes urgent feedback signals. Evaluation then reads locally; this cuts companion-evaluation I/O time by 76.1%.</p>
<p><strong>Proactive hot-file replication.</strong> The training framework passes hints to storage, typically right after a checkpoint is written or before a job is scheduled: global metadata files get a target replication factor proportional to the job's world size, and for replicated tensors the expected concurrency per file is derived from the tensor-to-rank mapping. The target is the expected concurrency divided by the safe load capacity of one replica, rounded up. Replicas are created before recovery starts, so the I/O storm hits many replicas. Production guidelines followed: 64 replicas for 10K-GPU clusters and 128 for 20K-GPU clusters.</p>
<p><strong>Storage-side transformation offloading.</strong> Storage nodes have underused CPUs. Data transformation is moved there and pipelined with training in a just-in-time fashion, built around a deterministic dataloader and on-disk format, so training nodes receive ready-to-use samples. The paper stresses that all three changes are software-defined and apply to legacy and modern storage systems with little engineering intrusion.</p>""",
                "method_diagrams": [
                    {"title": "Three I/O paths and the fixes", "ascii": """training DC                                evaluation DC
 trainer --writes ckpt--> HDFS  ==predictive replication==> local replica
                                  (global namespace)          evaluator reads
 restart: 2,048+ ranks --read--> hot metadata / replicated tensors
                                  proactive replicas (e.g. 128) created
                                  before recovery from scale hints
 dataloader <--decoded samples-- storage-node CPUs (video/image decode,
                                  resize, tokenize), just in time"""},
                    {"title": "Hot-file replication factor", "ascii": """R_target(f) = ceil( omega_f / C_load )
 omega_f : expected concurrent readers of file f
           (metadata: proportional to world size N;
            tensors: aggregated from tensor-to-rank mapping)
 C_load  : safe concurrent load of one replica
hint sent after checkpoint write or before job scheduling"""},
                ],
                "results_html": """<p>Results come from ByteDance's production pre-training environment. Predictive replication reduces wasted GPU hours per evaluation from <strong>16,800 to 4,000</strong> and evaluation I/O time by 76.1%. On a 2,048-GPU job, raising the replication factor of hot metadata and replicated-parameter files to 128 before recovery increases peak aggregate read QPS and lowers average read latency by removing straggler reads, shortening <strong>checkpoint loading at each start by 40.8%</strong>; the benefit grows with scale. Storage-side transformation offloading reduces <strong>training stalls from data loading by 63.2%</strong> for multimodal jobs.</p>
<p>The authors note that the benefit of replica expansion depends on how the parallelism strategy materializes model state: with fully sharded data parallelism parameters are already spread across files, so hot spots are milder.</p>""",
                "results_chart": {"title": "Wasted GPU hours per companion evaluation (abstract)", "unit": "GPU hours", "note": "Abstract: reduced from 16,800 to 4,000 GPU hours per evaluation with predictive checkpoint replication.",
                                  "bars": [{"label": "Before", "value": 16800}, {"label": "With predictive replication", "value": 4000}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Training I/O is deterministic; storage that acts on hints from the training framework beats storage that reacts to observed heat.</li>
<li>Checkpoint and evaluation traffic, not just training data, is a first-order cost at thousands of GPUs.</li>
<li>Idle CPUs on storage nodes are a cheap answer to the multimodal decoding bottleneck.</li>
<li>Best paper for showing that a legacy system like HDFS can serve exabyte-scale LLM training without replacement.</li>
<li>Limitation: numbers are from one company's production environment and storage stack, without public replication.</li>
</ul>""",
            },
        },
        {
            "slug": "weave-rl",
            "title": "Weave: Efficient Co-Scheduling for Disaggregated RL Post-Training",
            "authors": "Tianyuan Wu et al. (Hong Kong University of Science and Technology, UIUC, Alibaba Group)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/wu-tianyuan",
            "pdf": "https://www.usenix.org/system/files/osdi26-wu-tianyuan.pdf",
            "topics": ["RL post-training", "GPU scheduling"],
            "problem": "RL post-training increasingly runs memory-bound rollout on inference-optimized GPUs (such as H20) and compute-bound training on training GPUs (such as H800). On-policy algorithms force the phases to alternate, so whichever cluster is not active idles in a dependency bubble; asynchronous off-policy designs remove the bubbles but give up on-policy guarantees.",
            "solution": "Fill one job's bubbles with another job's active phase. Weave groups jobs into co-execution groups, isolated locality domains whose member jobs time-multiplex both pools: an inter-group scheduler places jobs with conservative stochastic planning, an intra-group scheduler runs a round-robin schedule proved optimal for minimizing bubbles, and group sizing keeps every member's state in host memory for warm-start switching.",
            "key_result": "1.84x better cost efficiency than standard disaggregation and 1.38x better than state-of-the-art co-located baselines with 100% SLO attainment, on a testbed of 328 H20 and 328 H800 GPUs (from the abstract).",
            "detail": {
                "problem_html": """<p>In RL post-training of LLMs each iteration generates responses with the current policy (rollout), then computes rewards and updates the policy (training). <strong>Rollout-training disaggregation</strong> runs rollout on a pool of cost-effective inference GPUs and training on a pool of compute-optimized GPUs, which maximizes hardware efficiency for each phase.</p>
<p>On-policy RL requires training to use data from the current policy, so the phases are strictly sequential within a job: while training runs, the rollout pool waits for new weights; while rollout runs, the training pool waits for data. These <strong>dependency bubbles</strong> idle about half of each pool. Systems like AReaL, StreamRL and AsyncFlow eliminate bubbles by going asynchronous and off-policy, accepting stale samples, which is unacceptable for tasks that demand strict on-policy behavior.</p>
<p>Co-scheduling several jobs is hard: jobs differ in rollout and training durations (finding an interference-free schedule is a job-shop problem, NP-hard), rollout length is long-tailed and stochastic, and switching jobs means moving huge model and optimizer states.</p>""",
                "method_html": """<p><strong>Co-execution groups.</strong> The cluster is partitioned into groups, each a locality domain with a slice of the rollout pool and a slice of the training pool. Jobs in the same group interleave: while job A trains on the training slice, job B rolls out on the rollout slice, and then they swap. A residency constraint sizes each group so that all member jobs' weights, optimizer states and execution contexts fit in each worker's host memory; on a switch the worker loads state from local DRAM instead of across the inter-cluster link or from disk.</p>
<p><strong>Two-tier scheduling.</strong> The inter-group scheduler decides which jobs share a group using conservative stochastic planning over the distribution of phase durations, with admission control so groups meet per-job SLOs (a target slowdown relative to running alone). The intra-group scheduler runs a round-robin order among member jobs, which the paper proves optimal for minimizing dependency bubbles in this setting.</p>
<p><strong>Handling long tails.</strong> Rollout phases end with a few long responses that hold the whole rollout slice. Weave migrates these long-tail responses onto a small subset of GPUs, freeing the rest of the rollout slice for the next job's rollout, which improves throughput by 1.06x to 1.28x without changing training rewards.</p>
<p><strong>Topology-aware model sync.</strong> New weights cross the slow inter-cluster link once, as parallel point-to-point streams, and are then broadcast inside the rollout cluster over NVLink and InfiniBand; this is up to 8.33x faster than veRL's model synchronization.</p>""",
                "method_diagrams": [
                    {"title": "Dependency bubbles and co-execution", "ascii": """single job, disaggregated:
 rollout pool (H20):   [roll A]........[roll A]........
 training pool (H800): ........[train A]........[train A]
                              ^ idle half the time on each pool
co-execution group {A, B}, round-robin:
 rollout pool (H20):   [roll A][roll B][roll A][roll B]
 training pool (H800): [train B][train A][train B][train A]
 states of A and B stay cached in host DRAM -> warm-start switch"""},
                    {"title": "Weave architecture", "ascii": """          +-------------------------------+
 jobs --> | inter-group scheduler         | stochastic planning, admission
          +---------+------------+--------+
                    v            v
           group 1 (H20 slice + H800 slice)   group 2 ...
           intra-group round-robin, long-tail migration,
           topology-aware weight sync (one copy across link, then broadcast)"""},
                ],
                "results_html": """<p>The testbed has 328 H20 GPUs for rollout and 328 H800 GPUs for training. A two-week trace of 200 heterogeneous RL post-training jobs on Qwen-family models from 3B to 32B, with maximum response lengths from 4K to 32K tokens and a mean job duration of 27.9 hours, is replayed with SLOs drawn uniformly between 1x and 2x of solo runtime. Baselines are solo disaggregation (Solo-D, 1:1 rollout and training GPUs) and veRL, a co-located design.</p>
<p>Weave reduces total provisioning cost by <strong>1.84x versus Solo-D</strong> and <strong>1.38x versus veRL</strong> while meeting 100% of SLOs. Large-scale simulation on the Microsoft Philly job-arrival trace with synthesized RL job profiles shows the inter-group scheduler within 1.01x to 1.12x of optimal cost at 100% SLO attainment, where random placement costs 1.72x to 2.00x optimal with only 37% to 58% attainment. Training reward curves with migration match a clean veRL baseline.</p>""",
                "results_chart": {"title": "Cluster provisioning cost on the production trace (Figure 14)", "unit": "relative cost", "note": "Abstract and Figure 14: Weave reduces provisioning cost 1.84x versus Solo-D and 1.38x versus veRL; bars show cost normalized to Weave = 1.0.",
                                  "bars": [{"label": "Solo disaggregation", "value": 1.84}, {"label": "veRL (co-located)", "value": 1.38}, {"label": "Weave", "value": 1.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Disaggregated on-policy RL leaves each pool idle half the time; the fix is cluster-level, by interleaving jobs, not by relaxing the algorithm.</li>
<li>Host-memory residency of grouped jobs is what makes frequent context switches between multi-billion-parameter jobs cheap.</li>
<li>Long-tail rollout migration and one-copy cross-cluster weight sync remove the remaining bubbles.</li>
<li>One of five RL-at-scale papers at OSDI 2026, showing RL post-training has become its own systems workload.</li>
<li>Limitation: benefits depend on having enough concurrent jobs with complementary phase lengths.</li>
</ul>""",
            },
        },
        {
            "slug": "rlinf",
            "title": "RLinf: Flexible and Efficient Large-Scale Reinforcement Learning via Macro-to-Micro Flow Transformation",
            "authors": "Chao Yu et al. (Tsinghua University, Infinigence AI, Peking University, UC Berkeley, Zhongguancun Academy, Beihang University, Shanghai Jiao Tong University)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/yu-chao",
            "pdf": "https://www.usenix.org/system/files/osdi26-yu-chao.pdf",
            "topics": ["RL post-training", "GPU scheduling"],
            "problem": "RL workflows chain heterogeneous components (generation, actor and critic inference and training, reward models, simulators or tools) whose costs change during training, and existing systems hard-wire one execution mode. Co-located designs like veRL swap components on the same GPUs and stall on long-tail generations; fully disaggregated designs waste compute on lightly loaded stages. The paper argues the core problem is lack of flexibility.",
            "solution": "Let users write a high-level, easily composed workflow and have the system transform it (macro-to-micro flow transformation, M2Flow) into an execution plan by splitting work across time and space. Workers with adaptive communication, automatic context switching (offload and reload to share GPUs) and elastic pipelining (tunable pipeline granularity between components) realize the plans, and a profiling-guided scheduler picks temporal, spatial or hybrid modes.",
            "key_result": "1.07x to 2.43x higher end-to-end training throughput than state-of-the-art systems on reasoning and embodied RL tasks (from the abstract).",
            "detail": {
                "problem_html": """<p>RL for LLM reasoning, agentic and embodied intelligence involves several model roles and non-model components. In math reasoning with PPO or GRPO, generation dominates and is long-tailed: in an experiment with a 7B model on 8 nodes of 8 H100s, unfinished responses quickly shrink below 5% yet the remaining long-tail responses stall generation and leave GPUs idle, and scaling out worsens idle time. Embodied RL adds simulators that run on CPUs or use GPUs for rendering.</p>
<p>Existing systems pick one mode. In the co-located mode (veRL), components share all GPUs sequentially by swapping between CPU and GPU memory, which suffers from long-tail stalls. Pipelining across separate GPU sets helps generation but wastes compute if training is fully disaggregated. The best arrangement depends on model size, sequence length and workload, and changes over a run, so a fixed design is inefficient somewhere.</p>""",
                "method_html": """<p><strong>Programming model.</strong> Each RL component is a <strong>worker</strong> implementing its logic; workers communicate through data channels with adaptive communication that works regardless of where the workers are placed. Developers write the logical workflow, the macro flow, without committing to placement or timing.</p>
<p><strong>M2Flow transformation.</strong> The system breaks the macro flow down along two dimensions. Temporally, components can be multiplexed on the same GPUs through <strong>automatic context switching</strong>, offloading one worker's state and onloading another's. Spatially, components can be placed on different GPU sets and connected by <strong>elastic pipelining</strong>, which streams partial results (for example finished responses) downstream at a tunable granularity instead of waiting for the full batch. Hybrid modes combine both, for instance pipelining generation with inference while co-locating training.</p>
<p><strong>Profiling-guided scheduling.</strong> A profiler measures components under candidate configurations and a scheduler searches the space of temporal, spatial and hybrid plans to choose the one with the best predicted throughput, balancing utilization across heterogeneous components. RLinf uses Ray to launch worker processes across nodes.</p>""",
                "method_diagrams": [
                    {"title": "One workflow, several execution modes", "ascii": """macro flow:  generate -> actor/critic inference -> reward -> train

temporal (co-located, context switch):
 all GPUs: [generate][offload][infer][train][generate]...
spatial (elastic pipeline, GPU ratio e.g. 4:1:1:1:1):
 GPUs 0-31:  [generate ............ streaming finished responses]
 GPUs 32-39:     [infer][infer][infer]...
 GPUs 40-47:          [train mb][train mb]...
hybrid: pipeline generate->infer, co-locate training"""},
                    {"title": "RLinf components", "ascii": """ workflow (macro) --> M2Flow transformation + profiling-guided scheduler
                         |                      |
              temporal scheduling       spatial scheduling
              (context switch)          (elastic pipelining)
                         \\                    /
            workers + data channels (adaptive communication), Ray launcher"""},
                ],
                "results_html": """<p>Reasoning RL is evaluated on Qwen2.5 dense models (1.5B, 7B, 32B on 64, 128 and 256 GPUs) with GRPO and PPO, on Qwen3-30B-A3B MoE, and on a Search-R1 agentic workflow; embodied RL uses OpenVLA on ManiSkill and OpenVLA-OFT on LIBERO. Baselines are veRL, the official Search-R1 implementation (built on veRL) and SimpleVLA-RL.</p>
<p>With GRPO, RLinf's temporal mode beats veRL by 1.10x to 1.58x, mainly from faster rollouts with better GPU memory management. For PPO, the spatial mode with a 4:1:1:1:1 GPU split for rollout, actor inference, actor training, critic inference and critic training beats veRL by up to 69.6% on the 1.5B model and 38.7% to 60.7% on 7B, and also beats RLinf's own temporal mode, showing the best mode differs by workload. The Search-R1 workflow runs at 67.3 versus 30.4 requests/s, a 2.2x gain. Across all tasks the end-to-end speedup is <strong>1.07x to 2.43x</strong>, with the top end on embodied RL.</p>""",
                "results_chart": {"title": "Search-R1 agentic RL throughput, Qwen2.5-3B on 8 H100s (Section 5)", "unit": "requests/s", "note": "Section 5.1: RLinf 67.3 requests/s versus 30.4 requests/s for the official Search-R1 implementation on veRL.",
                                  "bars": [{"label": "Search-R1 (veRL)", "value": 30.4}, {"label": "RLinf", "value": 67.3}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>No single RL execution mode wins: GRPO favored the co-located temporal mode, PPO the spatial pipelined mode.</li>
<li>Separating the logical workflow from its execution plan lets the system choose and change modes without user code changes.</li>
<li>Elastic pipelining attacks long-tail generation by streaming finished responses downstream.</li>
<li>Covers reasoning, agentic and embodied RL in one system; contrasts with Weave, which schedules many RL jobs across disaggregated clusters.</li>
<li>Limitation: the profiling-guided search must be rerun as workloads change, and speedups vary widely (1.07x at the low end).</li>
</ul>""",
            },
        },
        {
            "slug": "aegis",
            "title": "Safeguarding LLM Training at Scale: Online SDC Detection and Insights from 35 Million GPU Hours",
            "authors": "Kinman Lei et al. (Tsinghua University, ByteDance)",
            "url": "https://www.usenix.org/conference/osdi26/presentation/lei",
            "pdf": "https://www.usenix.org/system/files/osdi26-lei.pdf",
            "topics": ["training reliability", "LLM training"],
            "problem": "Silent data corruption from faulty GPUs produces wrong numbers without any error, and at the scale of LLM training it quietly damages runs. Offline vendor diagnostics take hours and miss many faulty devices, and online algorithm-based checks such as matrix-multiplication checksums break down in low-precision training, where ordinary floating-point error dominates checksum mismatches and causes false positives or expensive verifications.",
            "solution": "AEGIS splits detection into two stages: a lightweight cSensor runs inline with training, senses suspicious computations (for example with mixed-precision checksums that separate SDCs from rounding error, or fingerprints of self-equivalent segments) and captures the minimal context needed; an off-critical-path cVerifier later confirms them definitively, for instance by replaying the computation and comparing outputs bitwise.",
            "key_result": "Over 3.5 x 10^7 GPU-hours of production deployment AEGIS found 18 real SDC incidents and 13 faulty GPUs with 0.86% performance overhead, and caught all 8 known-faulty machines where vendor offline tests caught 2 (abstract and Section 7).",
            "detail": {
                "problem_html": """<p>Large training runs execute on tens of thousands of GPUs for months, so even rare hardware faults are encountered. SDCs are the worst kind: an execution unit or memory returns a wrong value, nothing crashes, and the corruption propagates into weights. In AEGIS's deployment only 3 of 18 incidents manifested as visible failures such as NaN loss; the rest were silent.</p>
<p>Existing defenses trade overhead for accuracy. <strong>Offline tests</strong> take machines out of service and take hours; on eight machines that had previously shown SDCs, thorough vendor diagnostics detected only 2. <strong>Online algorithm-based detection</strong> checks identities such as (AB)1 = A(B1) for a matrix product, which is cheap, but in BF16 or FP8 training the two sides differ by normal rounding error, so either thresholds are loose and miss real faults or tight and flood the system with false alarms and costly re-verification.</p>""",
                "method_html": """<p><strong>cSensor-cVerifier abstraction.</strong> Detection must be immediate (before the framework frees or overwrites the tensors involved) but confirmation should not slow training. cSensor runs inline on the critical path, performs detector-specific lightweight sensing, records the minimal verification context and emits compact verification tasks (vTasks). cVerifier consumes vTasks off the critical path and performs definitive confirmation. The abstraction turns heterogeneous detectors into one system interface.</p>
<p><strong>Matrix multiplication detector.</strong> AEGIS uses a mixed-precision checksum that distinguishes SDCs from numerical error significantly better than single-precision checks. During cSensor it records checksums and a small slice of inputs and outputs; during cVerifier it lazily replays the highly suspicious computation and compares the two outputs <strong>bitwise</strong>, which gives deterministic detection. Row checksums alone leave weight-gradient matmuls partly uncovered, so a row-and-column configuration covers all matmul categories.</p>
<p><strong>Self-equivalence detector.</strong> For computations that are repeated identically (self-equivalent segments in training), cSensor records compact fingerprints of outputs and cVerifier cross-checks the fingerprints of the two executions, flagging mismatches as SDCs. This extends detection beyond matrix multiplications, consistent with the FlashAttention and RMSNorm faults found in deployment.</p>
<p><strong>Dynamic sampling.</strong> Not every step needs to be checked; a dynamic sampling rate keeps overhead low in production while maintaining coverage over time.</p>""",
                "method_diagrams": [
                    {"title": "Two-stage online SDC detection", "ascii": """training step (critical path)
 [matmul]--cSensor: mixed-precision checksum + small input/output slice
 [attn  ]--cSensor: fingerprint of self-equivalent segment
     |  compact vTasks (before tensors are freed)
     v
 cVerifier (off critical path)
   matmul: lazy replay of suspicious op -> bitwise compare
   segment: cross-check fingerprints of the two executions
     |
     v  confirmed SDC -> isolate faulty GPU"""},
                    {"title": "Why plain checksums fail in low precision", "ascii": """identity: C = A B  ->  C 1  ==  A (B 1)
FP32:  difference ~ 0 unless corrupted        -> easy threshold
BF16:  difference ~ rounding noise, overlaps small corruptions
       -> false positives or missed faults
AEGIS: mixed-precision checksum to sense, then bitwise replay to confirm"""},
                ],
                "results_html": """<p>AEGIS was deployed on ByteDance's in-house LLM training jobs of around 10,000 GPUs. Over <strong>3.5 x 10^7 GPU-hours</strong> it identified <strong>18 SDC incidents involving 13 faulty GPUs</strong> with only <strong>0.86% performance overhead</strong>, using dynamic sampling; faults included RMSNorm, matmul, WMMA and FlashAttention execution faults on specific execution units and single-bit HBM errors. In a capability study on eight machines that had previously shown SDCs, each running training ten times, AEGIS flagged all 8 while vendor diagnostics, taking hours, found 2 of 8.</p>
<p>Overhead experiments on 70B and 268B models scaled to 1,024 GPUs (sequence length 8,192, global batch 768) compare row-only and row-and-column checksum configurations with deterministic detection enabled against training without detection, and show low overhead for both, with the sampling rate trading overhead for coverage. The deployment also yields an empirical characterization of SDCs in LLM training.</p>""",
                "results_chart": {"title": "Known-faulty machines detected out of 8 (Table 2)", "unit": "machines", "note": "Section 7 / Table 2: AEGIS detected 8 of 8 faulty machines; vendor-provided offline diagnostics detected 2 of 8.",
                                  "bars": [{"label": "Vendor offline diagnostics", "value": 2}, {"label": "AEGIS", "value": 8}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Separating cheap inline sensing from definitive off-path verification resolves the overhead-versus-accuracy dilemma of online SDC detection.</li>
<li>In low-precision training, checksums are good sensors but bad judges; bitwise replay makes the verdict deterministic.</li>
<li>Most SDCs in production were silent, and offline diagnostics missed most faulty machines.</li>
<li>Part of OSDI 2026's training-reliability session, following TrainCheck and the straggler study at OSDI 2025.</li>
<li>Limitation: coverage depends on the detectors implemented (matmul and self-equivalent segments), and results come from one operator's fleet.</li>
</ul>""",
            },
        },
    ],
}
