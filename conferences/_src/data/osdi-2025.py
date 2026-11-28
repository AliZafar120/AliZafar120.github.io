CONF = {
    "conf": "osdi", "year": 2025, "name": "OSDI 2025",
    "full_name": "19th USENIX Symposium on Operating Systems Design and Implementation",
    "dates": "July 7 to 9, 2025, Boston, MA",
    "url": "https://www.usenix.org/conference/osdi25/technical-sessions",
    "status": "held",
    "topics": ["LLM serving", "ML compilers", "LLM training", "training reliability", "GPU scheduling", "collective communication"],
    "summary_html": """<p>OSDI 2025 ran three "AI + Systems" sessions and scattered more ML papers through the distributed-systems and OS tracks. The emphasis moved down the stack compared with 2024: instead of request schedulers for serving, the program was full of kernel- and compiler-level work (Mirage's superoptimizer, NanoFlow's intra-device overlap of compute, memory and network, KPerfIR and Neutrino for GPU profiling, PipeThreader and QiMeng-Xpiler for tensor programs) and of papers about keeping large training runs healthy.</p>
<p>Standouts: <strong>NanoFlow</strong> argued that LLM serving is compute bound end to end and recovered idle resources by overlapping nano-batches inside one GPU; <strong>Mirage</strong> searched jointly over algebraic, schedule and custom-kernel transformations with a probabilistic equivalence check and rediscovered FlashAttention; <strong>BlitzScale</strong> made model autoscaling live by streaming parameters over the GPU network layer by layer. <strong>WaferLLM</strong> was the first LLM inference system for a wafer-scale chip.</p>
<p>On the training side, ByteDance's five-month straggler study and <strong>TrainCheck</strong>'s inferred invariants for silent errors reflected a new concern with reliability at thousands of GPUs, <strong>WLB-LLM</strong> balanced variable-length documents across pipeline and context parallelism, and <strong>FuseLink</strong> and ZEN worked on communication. <strong>XSched</strong> brought preemptive scheduling to GPUs, NPUs and other accelerators with one abstraction. The year's theme was efficiency within a device and robustness across thousands of them.</p>""",
    "papers": [
        {
            "slug": "nanoflow",
            "title": "NanoFlow: Towards Optimal Large Language Model Serving Throughput",
            "authors": "Kan Zhu et al. (University of Washington, Tsinghua University, UC Berkeley, University of Michigan)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/zhu-kan",
            "pdf": "https://www.usenix.org/system/files/osdi25-zhu-kan.pdf",
            "topics": ["LLM serving", "GPU kernels"],
            "problem": "LLM serving is usually treated as memory bound, but with the large batches a throughput-oriented deployment can hold, the paper's cost model shows end-to-end serving is compute bound for common models. Existing engines still run the compute-heavy GEMMs, the memory-heavy attention and the network-heavy all-reduces one after another on a device, so whichever resource an operation does not use sits idle and engines reach only a fraction of the compute roofline.",
            "solution": "Split each batch into nano-batches, duplicate the operations so they run on each nano-batch independently, and overlap operations with different resource profiles inside one GPU: a GEMM on one nano-batch runs while attention or an all-reduce runs on another. An auto-search picks the number, size, order and SM allocation of nano-batches using profiled interference.",
            "key_result": "1.91x higher throughput than state-of-the-art serving systems on practical workloads and 50% to 72% of the theoretically optimal throughput across models (from the abstract).",
            "detail": {
                "problem_html": """<p>At planet scale throughput per GPU is cost, so the question is how close an engine gets to the hardware's limit. The authors build a cost model for one serving iteration at the largest batch that memory allows (for LLaMA-2-70B on 8 A100s, decode batches on the order of 1024 requests). Under that assumption the GEMMs over all those tokens dominate, and the iteration is <strong>compute bound</strong> for most models and workloads, even though attention is memory bound and tensor-parallel all-reduces are network bound.</p>
<p>The gap to optimal comes from sequential execution. A transformer layer is a chain: attention (reads the KV cache, low arithmetic intensity), then projection GEMMs (compute), then all-reduce (network), then the MLP GEMMs. Engines issue these kernels back to back, so during attention the tensor cores idle and during all-reduce both idle. Across the layer the busiest resource, compute, is used only part of the time, which is why measured utilization is far from the FLOP roofline even with perfect kernels.</p>
<p>Pipelining across devices does not help this: the idleness is <em>within</em> a device, between operations of the same layer.</p>""",
                "method_html": """<p><strong>Nano-batches.</strong> NanoFlow takes the dense batch of an iteration (for example 2048 tokens: one prefill chunk plus hundreds of decode tokens, formed with chunked prefill as in Sarathi-Serve) and splits it into nano-batches, say tokens 0 to 768 and 768 to 2048. Every operation of the layer is duplicated per nano-batch. Dependencies exist only within a nano-batch, so the GEMM of nano-batch 0 can run concurrently with the attention of nano-batch 1, and the all-reduce of one with the MLP GEMM of the other.</p>
<p><strong>Intra-device parallelism.</strong> Concurrent kernels are launched on separate CUDA streams with ordering enforced by CUDA events. To keep them from fighting over the whole GPU, NanoFlow assigns each kernel a share of the streaming multiprocessors, using kernels that accept a resource cap, so a network-bound all-reduce gets a few SMs while a GEMM gets most of them.</p>
<p><strong>Auto-search.</strong> The space of nano-batch counts, split points, operation orderings and SM allocations is large and the operations interfere (two memory-heavy kernels slow each other). NanoFlow profiles kernels alone and in combination, then runs a two-stage search that first fixes the pipeline structure and then tunes allocations to minimize iteration time. Figure 6 of the paper shows the generated LLaMA-2-70B pipeline with compute, memory and network operations overlapping.</p>
<p><strong>Runtime.</strong> Batch formation runs asynchronously on the CPU so the GPU never waits for scheduling; decodes are prioritized and prefills chunked to exactly fill a pre-selected dense batch size, which keeps iteration time stable. KV cache for multi-round conversations is offloaded to SSD right after the KQV projection, where the vectors are contiguous. The implementation is about 10K lines of CUDA and 6K lines of Python; MoE models are handled with grouped GEMMs in the same framework.</p>""",
                "method_diagrams": [
                    {"title": "Sequential execution versus nano-batch overlap in one layer", "ascii": """baseline, one batch: [ attn (mem) ][ GEMM (compute) ][ allreduce (net) ][MLP]
                       compute idle   net idle          compute+mem idle

NanoFlow, 2 nano-batches (NB0, NB1), SMs partitioned per kernel:
 compute SMs: ........[ GEMM NB0 ][ GEMM NB1 ][ MLP NB0 ][ MLP NB1 ]
 memory:      [attn NB0][attn NB1]..........................................
 network:     ....................[ar NB0]....[ar NB1]......................
 iteration time ~ compute time, other resources hidden underneath"""},
                    {"title": "Auto-search over the pipeline", "ascii": """inputs: model, GPU, dense batch size, profiled kernel times
        + measured interference when kernels co-run
stage 1: choose number of nano-batches and split points, operation order
stage 2: tune SM allocation per kernel to minimize iteration time
output: static pipeline executed every iteration on CUDA streams + events"""},
                ],
                "results_html": """<p>Main evaluation: LLaMA-2-70B on one NVIDIA DGX node with 8 A100 80GB GPUs, with additional models including LLaMA-3-8B, Mixtral 8x7B and others. Workloads replay ShareGPT, LMSys and Splitwise request-length distributions. Baselines are vLLM, DeepSpeed-FastGen and TensorRT-LLM, and the paper also reports the theoretical optimal throughput derived from its cost model.</p>
<p>On the practical workloads NanoFlow reaches on average <strong>1.91x the throughput of the best baseline</strong> and 68.5% of the derived optimum for LLaMA-2-70B; across the model set the pipelines hit 50% to 72% of optimal, which averages 2.66x the throughput of vLLM. Latency at low request rates matches TensorRT-LLM, the strongest baseline, while NanoFlow sustains up to 1.64x higher request rates within SLO. The ablation in Figure 9 compares a non-overlapped engine, nano-batching without overlap, NanoFlow and NanoFlow with KV offload: nano-batching alone costs a little throughput, and the gain comes from overlapping, with offloading adding a small overhead. Resource-usage traces show compute, memory and network busy simultaneously.</p>""",
                "results_chart": {"title": "Throughput normalized to vLLM (Section 6)", "unit": "x", "note": "Section 6: NanoFlow pipelines reach 50% to 72% of optimal, which averages 2.66x vLLM; 1.91x over the best baseline on practical workloads (abstract).",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "NanoFlow (average)", "value": 2.66}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>At large batch sizes LLM serving is compute bound; the lost throughput is idle tensor cores during attention and communication, not memory bandwidth.</li>
<li>Overlap within a device needs independent work, which nano-batches create by duplicating operations over slices of the batch.</li>
<li>The optimal-throughput cost model is a useful yardstick: it tells how far an engine is from the hardware, not just from another engine.</li>
<li>Later engines adopted similar intra-device overlap (for example dual-batch overlap for MoE in DeepSeek's inference stack).</li>
<li>Limitation: needs abundant requests to form large dense batches, static pipelines per model and GPU, and custom kernels that accept SM caps.</li>
</ul>""",
            },
        },
        {
            "slug": "blitzscale",
            "title": "BlitzScale: Fast and Live Large Model Autoscaling with O(1) Host Caching",
            "authors": "Dingyan Zhang et al. (Shanghai Jiao Tong University, Huawei Cloud)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/zhang-dingyan",
            "pdf": "https://www.usenix.org/system/files/osdi25-zhang-dingyan.pdf",
            "topics": ["LLM serving", "model loading"],
            "problem": "Autoscaling a model-serving instance means loading its parameters into new GPUs, and that data plane is slow: SSDs deliver a few Gbps per GPU (12.8 s for Llama3-8B at 10 Gbps) and host-memory caches, as in ServerlessLLM, need a copy of the model on every host and are still bounded by PCIe. Meanwhile the new instance does nothing until every parameter has arrived, so bursts are served late or the operator over-provisions.",
            "solution": "Load parameters over the GPU compute network (RDMA and NVLink) from instances that already hold them, using network-optimized multicast so scaling many instances needs no or constant host caching, and make scaling live by lowering the unit from an instance to a layer: an overloaded instance offloads the computation of layers that have already arrived to the new instance while the rest are still loading.",
            "key_result": "Up to 94% lower tail latency than ServerlessLLM and 49% less GPU time than non-autoscaling serving with DistServe and vLLM at the same SLA (from the abstract).",
            "detail": {
                "problem_html": """<p>Model-as-a-service clusters host many models and must add serving instances when a model's load spikes. For LLMs the parameters are tens to hundreds of GB and inference latency targets are under a second, so the time to bring up an instance decides whether the SLO is met. From SSD the load takes tens of seconds; ServerlessLLM caches checkpoints in host DRAM, which helps when the cache hits but requires O(n) copies across hosts, misses often when scaling to several hosts at once, and is still limited by the 256 Gbps PCIe link per GPU.</p>
<p>The authors note the cluster already contains a faster path: the inter-GPU fabric (100 to 400 Gbps RDMA per NIC, NVLink inside a server) is comparable to or faster than PCIe and is lightly used by inference traffic. Running instances also already hold the parameters in GPU memory, so a source is always available.</p>
<p>Even a fast load leaves a second problem: during loading the scaled instance is idle and the overloaded one keeps queuing requests. With prefill-decode disaggregation both pools must scale, and a decode instance's parameters are not needed until its first request arrives.</p>""",
                "method_html": """<p><strong>Network-based parameter loading.</strong> A new instance pulls parameters from the GPUs of a running instance over RDMA or NVLink, layer by layer. When several instances scale at once, BlitzScale builds a multicast plan: sources forward to a few targets, which forward on, so the aggregate bandwidth grows with the number of instances rather than being limited by one source NIC. Only when no live source exists does it fall back to an O(1) host cache or SSD.</p>
<p><strong>Live, layer-level scaling.</strong> Instead of waiting for the full model, the overloaded instance treats the scaled instance as an extra pipeline stage: once layers 0 to k have landed, requests run those layers on the new instance and the rest on the old one, shifting more layers as they arrive. The schedule is formulated with constraints on where each layer can execute and the paper derives when offloading helps given per-layer compute and transfer times.</p>
<p><strong>LLM specializations.</strong> Prefill time per layer is roughly linear in batched tokens, so the live-scheduling formulas are adjusted with profiled regulation parameters per batch. For prefill-decode disaggregation, BlitzScale <strong>pre-scales decode instances</strong> whenever it scales prefill, since demand for decode capacity follows prefill demand, which hides the decode scaling cost entirely.</p>
<p>The system is 24K lines of Rust and C++, reuses FlashInfer kernels, and supports continuous batching and disaggregation like a standard engine, with autoscaling policy driven by request rate and SLO.</p>""",
                "method_diagrams": [
                    {"title": "Parameter data plane: SSD, host cache and BlitzScale", "ascii": """SSD -> GPU            host cache -> GPU (PCIe)      running instance GPU
2-10 Gbps/GPU         ~256 Gbps, needs a copy      --RDMA/NVLink--> new GPU 0
tens of seconds       per host (O(n) caching)      --> new GPU 1 --> GPU 2
                                                     multicast chain/tree,
                                                     no or O(1) host cache"""},
                    {"title": "Live scaling at layer granularity", "ascii": """time ->          t0            t1              t2
new instance:    [L0..L7 loaded][L0..L15 loaded ][all layers loaded]
old (overloaded) runs L8..L31   runs L16..L31    ... requests
request path: new L0-7, old L8-31 | new L0-15, old L16-31 | new only
the scaled instance serves useful work before loading finishes"""},
                ],
                "results_html": """<p>Two testbeds (Table 1): Cluster A with 4 hosts of 8 A800 80GB GPUs connected by NVLink and 100 Gbps RDMA, and Cluster B with 2 hosts of 8 A100 80GB PCIe GPUs and 100 Gbps RDMA. Models are Llama3-8B, Mistral-24B and Qwen2.5-72B (four GPUs per instance), driven by the BurstGPT, AzureCode and AzureConv traces with TTFT and TBT SLOs such as 450 ms and 150 ms for Llama3-8B. Baselines are ServerlessLLM, an idealized ServerlessLLM that always hits its host cache, and DistServe and vLLM provisioned for peak load.</p>
<p>Against ServerlessLLM, BlitzScale shortens time-to-first-token by 47% to 75% and time-between-tokens by <strong>up to 94%</strong>, with the gap largest when several hosts must scale together and the host cache misses. Against peak-provisioned DistServe and vLLM, it uses <strong>49% less GPU time</strong> for a model with no SLO violations. Microbenchmarks show network loading approaching the fabric bandwidth and multicast scaling with the number of targets; ablations isolate the contribution of live layer-level scheduling and of decode pre-scaling.</p>""",
                "results_chart": {"title": "GPU time to serve a model at the same SLA (abstract)", "unit": "% of peak-provisioned", "note": "Abstract: 49% less GPU time than DistServe and vLLM provisioned for the maximum request rate; tail-latency comparison against ServerlessLLM in Figure 17.",
                                  "bars": [{"label": "DistServe / vLLM, peak provisioned", "value": 100}, {"label": "BlitzScale autoscaling", "value": 51}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The fastest copy of a model's parameters is in another GPU, and the GPU fabric is already there to move them.</li>
<li>Multicast turns scaling to many instances from an O(n)-cache problem into a bandwidth-amplifying one.</li>
<li>Making the scaling unit a layer lets a half-loaded instance contribute immediately; the model is a pipeline, so use it as one.</li>
<li>Builds directly on ServerlessLLM (OSDI 2024) and DistServe; later serverless-LLM systems adopted GPU-to-GPU parameter transfer.</li>
<li>Limitation: requires at least one live source instance and RDMA-connected GPUs; a cold model still loads from storage.</li>
</ul>""",
            },
        },
        {
            "slug": "wlb-llm",
            "title": "WLB-LLM: Workload-Balanced 4D Parallelism for Large Language Model Training",
            "authors": "Zheng Wang et al. (UC San Diego, Meta)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/wang-zheng",
            "pdf": "https://www.usenix.org/system/files/osdi25-wang-zheng.pdf",
            "topics": ["LLM training", "training parallelism"],
            "problem": "Training data is packed from documents of very different lengths, and attention cost grows with the square of document length, so micro-batches of equal token count carry unequal work. Under 4D parallelism this shows up as pipeline stages waiting on the slowest micro-batch and context-parallel ranks waiting on the one holding the longest document; in an 8K-GPU 405B job the slowest GPU's compute latency was 1.44x the others.",
            "solution": "Balance work rather than tokens. At the pipeline level, pack documents into variable-length micro-batches so that modeled attention plus linear cost is equal across them; at the context-parallel level, shard each document across the CP ranks so every rank attends to the same amount, switching back to per-sequence sharding when many short documents would make the kernel inefficient.",
            "key_result": "An average 1.23x speedup when applied in Meta's internal LLM training framework across model sizes and parallelism configurations (from the abstract).",
            "detail": {
                "problem_html": """<p>Modern pre-training uses <strong>4D parallelism</strong>: data parallelism (FSDP), tensor parallelism, pipeline parallelism (PP) and context parallelism (CP) for long sequences. Input is produced by packing documents into fixed-length sequences. Because causal attention is quadratic in document length, a sequence made of one 128K document costs far more attention than one made of a hundred short ones, even though both have the same number of tokens and the same linear-layer cost.</p>
<p>At the <strong>PP level</strong>, micro-batches in a 1F1B schedule must finish in lockstep, so the stage that received the heavy micro-batch delays everyone. The paper's profile of a 405B model on 8K H100s with a 128K context shows up to a 1.44x spread in per-GPU compute latency. A natural fix, shuffling and repacking documents into fixed-length micro-batches of equal size, barely helps (about 1.03x) because one extremely long document cannot be balanced by rearranging the others.</p>
<p>At the <strong>CP level</strong>, the usual per-sequence sharding splits the packed sequence into equal token ranges across CP ranks. With causal masks the rank holding the later part of a long document attends over many more keys than the rank holding its start, so CP ranks are imbalanced within every micro-batch.</p>""",
                "method_html": """<p><strong>Workload-aware variable-length packing.</strong> WLB-LLM models the cost of a micro-batch as the sum over its documents of an attention term, which scales with the square of document length, and a linear term proportional to tokens, with coefficients profiled on the target hardware. Documents from the global batch are then packed into micro-batches so as to minimize the maximum modeled cost, which naturally gives micro-batches of different token counts. A variable-length pipeline implementation lets each micro-batch carry its own sequence length through the interleaved 1F1B schedule.</p>
<p><strong>Per-document sharding for CP.</strong> Instead of cutting the packed sequence into contiguous chunks, each document is itself split across the CP ranks so that every rank receives an equal share of every document's attention work. Communication stays the AllGather-based scheme used in Llama 3 training.</p>
<p><strong>Adaptive sharding choice.</strong> Fine-grained sharding has a cost: attention kernels pad short query blocks to 128 tokens and only reach high TFLOPs with longer blocks, where the Hopper TMA multicast path is used. So for micro-batches of many short documents per-document sharding would be balanced but slow. After the CP AllGather, WLB-LLM computes the kernel's input shapes under both strategies, estimates their latency and picks the faster one per micro-batch at runtime.</p>
<p>Because packing only changes how documents are grouped and sharded, not which documents are trained on, the paper verifies that loss curves match the unbalanced baseline.</p>""",
                "method_diagrams": [
                    {"title": "Fixed-length versus workload-balanced packing across pipeline micro-batches", "ascii": """documents: D1 (long), D2..D9 (short)      cost ~ sum(len^2) + sum(len)
fixed-length packing (equal tokens):
  MB0: [D1 .................]  cost 9    <- stage waits on this one
  MB1: [D2][D3][D4][D5][D6][D7][D8][D9]  cost 2
workload-aware variable-length packing (equal cost):
  MB0: [D1 .................]            cost 9 (fewer tokens)
  MB1: [D2][D3]...[D9][D10][D11][D12]..  cost 9 (more tokens)"""},
                    {"title": "Context-parallel sharding of one long document (causal attention)", "ascii": """per-sequence: rank0 [0-4k] rank1 [4k-8k] rank2 [8k-12k] rank3 [12k-16k]
              keys attended: 4k   8k   12k   16k   (imbalanced)
per-document:  every rank gets interleaved pieces of the document
              keys attended: ~10k ~10k ~10k  ~10k
adaptive: use per-document unless the pieces are too short for the kernel"""},
                ],
                "results_html": """<p>Evaluated on a 32-node cluster with 8 NVIDIA H100 SXM 80GB GPUs per node (NVLink inside, RoCE between nodes), on models from 550M to 70B parameters under several 4D configurations, built on Meta's internal framework with FSDP, interleaved 1F1B and AllGather-based CP. Baselines are Plain-4D (standard fixed-length packing) and Fixed-4D (the shuffle-and-repack baseline).</p>
<p>Fixed-4D gives only about 1.03x over Plain-4D. WLB-LLM improves consistently across sizes and configurations with an <strong>average speedup of 1.23x</strong>, somewhat lower on the largest models where other costs dilute attention imbalance. The breakdown attributes most of the gain to the PP-level packing, with the CP-level adaptive sharding adding on top; training loss curves with and without WLB-LLM coincide, showing convergence is unaffected.</p>""",
                "results_chart": {"title": "Training speedup over Plain-4D (Section 7)", "unit": "x", "note": "Section 7 / Figure 12: Fixed-4D about 1.03x on average, WLB-LLM 1.23x on average across model sizes and 4D configurations.",
                                  "bars": [{"label": "Plain-4D", "value": 1.0}, {"label": "Fixed-4D (repacking)", "value": 1.03}, {"label": "WLB-LLM", "value": 1.23}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Equal token counts are not equal work once attention is quadratic in document length; balance the modeled cost instead.</li>
<li>Imbalance appears at two levels, between pipeline micro-batches and between context-parallel ranks, and each needs its own fix.</li>
<li>Fine-grained sharding interacts with kernel efficiency, so the right strategy depends on the data in each micro-batch.</li>
<li>Later long-context training systems and the OSDI 2025 straggler study point to the same sequence-length imbalance as a major source of slowdowns.</li>
<li>Limitation: results are from an internal framework; packing decisions need a cost model calibrated per hardware and model.</li>
</ul>""",
            },
        },
        {
            "slug": "mirage",
            "title": "Mirage: A Multi-Level Superoptimizer for Tensor Programs",
            "authors": "Mengdi Wu et al. (Carnegie Mellon University, Peking University, Pennsylvania State University, Purdue University, Weizmann Institute of Science)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/wu-mengdi",
            "pdf": "https://www.usenix.org/system/files/osdi25-wu-mengdi.pdf",
            "topics": ["ML compilers", "GPU kernels"],
            "problem": "Tensor program optimizers each work at one level: graph superoptimizers like TASO and PET rewrite operator algebra, schedulers like TVM and Triton tune loop structure within a kernel, and the best kernels such as FlashAttention are written by hand because their trick crosses levels (reorganize the math so that a fusion becomes possible). No automatic tool explores algebraic, schedule and custom-kernel transformations together.",
            "solution": "Represent a program as a µGraph with kernel-, thread-block- and thread-level graphs in one structure, search over µGraphs with a pruning technique based on abstract expressions that keeps an optimality guarantee, check that candidates are equivalent to the input with a probabilistic test over random inputs in finite fields, and generate CUDA kernels for the winner.",
            "key_result": "Up to 3.3x faster than the best existing approaches on common DNN benchmarks, and it rediscovers FlashAttention and FlashDecoding while finding variants up to 2.2x faster for some cases (Section 1 and Section 8).",
            "detail": {
                "problem_html": """<p>A GPU program has three levels: kernels launched on the device, thread blocks that cooperate through shared memory, and threads with registers. Optimizations live at all three. <strong>Algebraic transformations</strong> (reassociating matrix products, fusing normalizations) change what is computed at the kernel level. <strong>Schedule transformations</strong> (tiling, loop order, memory placement) change how a block computes it. And some of the biggest wins come from <strong>custom kernels</strong> that do both, such as FlashAttention, which restructures softmax so attention never materializes the score matrix in device memory.</p>
<p>Existing optimizers specialize. TASO and PET only rewrite the operator graph and hand each operator to a library; Triton, TVM and Ansor only schedule a given operator; TensorRT and FlashAttention ship hand-tuned kernels. An optimization like fusing RMSNorm into the following matmul by reordering the division and the product, or fusing QKNorm into attention, needs an algebraic change plus a new block-level schedule plus a new kernel, and no single tool can express that search.</p>
<p>Searching a multi-level space has two hard parts: it is enormous, and because the candidates change the arithmetic, they are not obviously equivalent to the input, so a verifier is needed that handles non-linear operators like exponentials and divisions.</p>""",
                "method_html": """<p><strong>µGraphs.</strong> A µGraph nests three graphs. The kernel graph has operators over device-memory tensors; a kernel operator can be a <em>graph-defined</em> operator whose body is a block graph over shared-memory tensors with explicit tile mapping from device tensors to blocks, plus for-loop structure; block operators can in turn be defined by thread graphs over registers. Standard kernels (matmul, elementwise, reductions, exp, division) and tensor layout operations exist at each level. FlashAttention, RMSNorm-matmul fusion and LoRA adapter folding are all single µGraphs.</p>
<p><strong>Search with abstraction-based pruning.</strong> Mirage generates candidate µGraphs incrementally, level by level. To prune, it associates each tensor with an <strong>abstract expression</strong> summarizing how it was computed, and discards partial graphs whose expressions cannot lead to the target's expression. The paper shows that under this abstraction the search still finds the optimal µGraph within the considered operator set, so pruning does not lose the best candidate. Multi-threading speeds up generation, and an ILP solver (Z3) picks tensor layouts for the final kernels.</p>
<p><strong>Probabilistic equivalence verification.</strong> A candidate must equal the input program for all inputs. Mirage restricts programs to a fragment called LAX (linear algebra plus a limited use of division and exponentiation) and evaluates both µGraphs on random inputs drawn from two finite fields Z_p and Z_q, two because of exponentiation. A theorem extending polynomial identity testing shows that for LAX programs the probability of accepting a non-equivalent µGraph can be made arbitrarily small, and finite fields avoid floating-point error in the comparison.</p>
<p><strong>Code generation.</strong> The best verified µGraph is lowered to CUDA, choosing grid dimensions to fill all SMs (108 on A100, 132 on H100). Mirage is open source and later became the base of the MPK mega-kernel compiler (OSDI 2026).</p>""",
                "method_diagrams": [
                    {"title": "A µGraph spans the GPU hierarchy", "ascii": """kernel graph (device memory)
   X --+--> [ graph-defined kernel K ] --> Y
        \\         |
         \\        v  block graph (shared memory), for-loop over tiles
          \\     tile(X) -> matmul -> exp -> sum -> div -> tile(Y)
                               |
                               v  thread graph (registers): per-element ops
one representation holds algebra + schedule + custom-kernel structure"""},
                    {"title": "Superoptimization loop", "ascii": """input program (LAX)
   |  generate candidate µGraphs level by level
   v
abstract-expression pruning  (drop partial graphs that cannot match)
   |
   v
probabilistic equivalence check (random inputs in a finite field)
   |  equivalent candidates
   v
profile on GPU -> best µGraph -> layout ILP -> CUDA kernel"""},
                ],
                "results_html": """<p>Evaluated on NVIDIA A100 and H100 GPUs (40 GB) with six benchmarks drawn from current models: RMSNorm followed by matmul, grouped-query attention from LLaMA-2-70B (tensor parallel across four GPUs), LoRA, an MLP, QKNorm attention from nGPT and Chameleon, and more; end-to-end runs cover Chameleon, nGPT, LLaMA-3 and LoRA. Baselines are PyTorch with torch.compile and FlashAttention kernels, TASO/PET, TensorRT and TensorRT-LLM, FlashAttention and FlashDecoding, and Triton, all in half precision.</p>
<p>Mirage beats the best existing approach by <strong>up to 3.3x</strong> across the benchmarks. For RMSNorm plus matmul the discovered fused µGraph is 1.5x faster on A100 and 1.9x on H100 than hand-written kernels; for attention it rediscovers FlashAttention and FlashDecoding and finds variants up to 2.2x faster in some settings because it also searches grid dimensions and parallelization axes; QKNorm fusion saves up to 1.4x of kernel time; for LoRA it merges the two low-rank products with the base matmul. An ablation (Table 5) measures how multi-threading and abstract expressions reduce search time for RMSNorm.</p>""",
                "results_chart": {"title": "Speedup over the best existing approach (Section 8)", "unit": "x", "note": "Section 8: RMSNorm+MatMul 1.5x on A100 and 1.9x on H100, attention variants up to 2.2x over FlashAttention/FlashDecoding, up to 3.3x across benchmarks (Figure 7).",
                                  "bars": [{"label": "Best existing kernel", "value": 1.0}, {"label": "RMSNorm+MatMul (A100)", "value": 1.5}, {"label": "RMSNorm+MatMul (H100)", "value": 1.9}, {"label": "Attention (best case)", "value": 2.2}, {"label": "Best benchmark", "value": 3.3}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The best GPU kernels combine algebraic and schedule changes; a search that sees only one level cannot find them.</li>
<li>Probabilistic equivalence over finite fields makes it practical to verify candidates that change the arithmetic, including divisions and exponentials.</li>
<li>Abstract expressions turn an intractable search into one with an optimality guarantee under the abstraction.</li>
<li>Mirage is the foundation of MPK (OSDI 2026), which fuses whole models into one persistent kernel.</li>
<li>Limitation: restricted to LAX programs and operators in its library; search is offline and per shape.</li>
</ul>""",
            },
        },
        {
            "slug": "waferllm",
            "title": "WaferLLM: Large Language Model Inference at Wafer Scale",
            "authors": "Congjie He et al. (University of Edinburgh, Microsoft Research)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/he",
            "pdf": "https://www.usenix.org/system/files/osdi25-he.pdf",
            "topics": ["LLM serving", "accelerators"],
            "problem": "Wafer-scale accelerators put hundreds of thousands of cores on a mesh, each with a small local SRAM, for tens of GB of on-chip memory and tens of PB/s of aggregate bandwidth. LLM inference systems and compilers assume a GPU-style shared memory, so on this hardware they leave most cores idle, pay for long-distance transfers across the mesh and run out of per-core memory.",
            "solution": "Model the hardware with PLMR (massive Parallelism, non-uniform Latency, constrained local Memory, limited Routing resources) and design for it: a wafer-scale parallelism policy for prefill and decode, MeshGEMM using cyclic shifting and interleaving for prefill, MeshGEMV with a K-tree all-reduce for decode, transpose-free tensor placement and shift-based KV cache management.",
            "key_result": "Up to 200x higher accelerator utilization than state-of-the-art methods, GEMV 606x faster and 16x more energy-efficient than on an A100, and 10x to 20x end-to-end speedup over A100 clusters running SGLang and vLLM (from the abstract).",
            "detail": {
                "problem_html": """<p>A wafer-scale chip such as the Cerebras WSE-2 has 850,000 cores, each with 48 KB of SRAM and a router to its four neighbours, 40 GB of SRAM in total. Wafer-level die-to-die links offer far more bandwidth and lower latency than NVLink or PCIe. Decoding is dominated by GEMV, which is memory-bandwidth bound on GPUs, so in principle a chip whose memory bandwidth is on-chip SRAM everywhere should decode much faster.</p>
<p>In practice software built for GPUs does not use it. GPU kernels assume any thread can read any address at uniform cost; on a mesh a value far away costs many hops and routing slots are scarce. Distributed GEMM algorithms designed for clusters assume few nodes with large memories, not a million nodes with 48 KB each, and matrix transposes, routine on GPUs, become expensive data movements across the mesh. The authors compare against T10, a compiler for accelerators with distributed on-chip memory, and Ladder, a compiler for shared-memory architectures, both of which fail to scale throughput as more cores are added.</p>""",
                "method_html": """<p><strong>PLMR device model.</strong> The paper captures four properties: <strong>P</strong>, millions of parallel cores that must all receive work; <strong>L</strong>, latency that grows with distance on the mesh, so communication should be between neighbours; <strong>M</strong>, tiny per-core memory, so data must be finely partitioned and not replicated; <strong>R</strong>, limited routing resources, so each core can sustain only a few concurrent communication paths. Every design choice is justified against these four.</p>
<p><strong>Wafer-scale parallelism.</strong> Weights, activations and KV cache are partitioned across a two-dimensional grid of cores at a much finer granularity than GPU tensor parallelism, with different core-grid sizes for prefill and decode (for LLaMA3-8B, 660 x 660 cores for prefill and 360 x 360 for decode). Tensor placement is chosen so that no transposes are needed between layers.</p>
<p><strong>MeshGEMM for prefill.</strong> A distributed GEMM in the spirit of Cannon's algorithm where tiles move by <strong>cyclic shifting</strong> between neighbouring cores; an <strong>interleaving</strong> of the logical ring onto the physical mesh keeps every shift a short hop, satisfying L and R.</p>
<p><strong>MeshGEMV for decode.</strong> Each core computes a local partial product, and results are combined with a <strong>K-tree all-reduce</strong> whose fan-in balances hop count against routing pressure. The same primitive serves RMSNorm and softmax, which also need all-reduces.</p>
<p><strong>Shift-based KV cache.</strong> New KV entries are appended by shifting existing entries along cores rather than concentrating them on the cores of the latest tokens, which spreads memory use evenly and gives 360x to 385x more token capacity than naive placement.</p>""",
                "method_diagrams": [
                    {"title": "MeshGEMV with K-tree all-reduce on a core mesh", "ascii": """weight tiles W[i][j] spread over an R x C grid of cores (48 KB SRAM each)
input vector x broadcast along rows

  core(0,0) core(0,1) core(0,2) ... core(0,C)   each: partial y = W_ij x_j
      \\        |        /
       K-tree reduce (fan-in K, neighbour hops only)
               |
          partial sums per row -> next level -> y
choose K: small K = more levels, large K = more routing pressure"""},
                    {"title": "MeshGEMM: cyclic shifting with interleaved placement", "ascii": """logical ring of tiles:  t0 t1 t2 t3 t4 t5 t6 t7
naive mesh placement:   t0 t1 t2 t3 t4 t5 t6 t7   shift t7->t0 crosses mesh
interleaved placement:  t0 t2 t4 t6 t7 t5 t3 t1   every shift is <= 2 hops
each step: multiply local A and B tiles, shift A left and B up"""},
                ],
                "results_html": """<p>Evaluated on a Cerebras WSE-2 server with LLaMA3-8B and LLaMA2-13B (CodeLLaMA-34B and Qwen2-72B do not fit a single WSE-2 for end-to-end runs), against T10 and Ladder implemented on the WSE-2, and against SGLang and vLLM on A100 GPU clusters. End-to-end throughput is measured over several input and output lengths.</p>
<p>WaferLLM is on average 160x faster than T10 (up to about 180x) for end-to-end inference and far faster than Ladder, and it keeps scaling as cores are added (1.6x for Qwen2-72B layers and 1.4x for LLaMA3-8B from 480 x 480 to 720 x 720 cores) while the baselines decline. Against GPUs, a single WSE-2 reaches a <strong>10x to 20x end-to-end speedup</strong> over the best SGLang configuration on an A100 cluster, about 30x to 40x over one A100, and about 2.5x better energy efficiency; GEMV alone is 606x faster and 16x more energy-efficient than on an A100.</p>""",
                "results_chart": {"title": "Speedups reported for WSE-2 with WaferLLM", "unit": "x", "note": "Section 7 and abstract: about 160x average over T10 on WSE-2; 10x to 20x over SGLang on an A100 cluster (upper value shown); 30x to 40x over a single A100 (upper value shown).",
                                  "bars": [{"label": "vs T10 on WSE-2 (avg)", "value": 160}, {"label": "vs single A100 (up to)", "value": 40}, {"label": "vs A100 cluster, SGLang (up to)", "value": 20}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Hardware with distributed on-chip memory needs a different device model; PLMR names the four constraints that GPU software silently violates.</li>
<li>On a mesh, communication patterns matter more than FLOPs: cyclic shifts and trees between neighbours beat algorithms that assume uniform access.</li>
<li>Decode, the memory-bound phase on GPUs, is where wafer-scale SRAM bandwidth pays off most.</li>
<li>Limitation: single-chip memory caps model size (larger models need multiple wafers), and the results are on one vendor's hardware.</li>
</ul>""",
            },
        },
        {
            "slug": "traincheck",
            "title": "Training with Confidence: Catching Silent Errors in Deep Learning Training with Automated Proactive Checks",
            "authors": "Yuxuan Jiang et al. (University of Michigan)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/jiang",
            "pdf": "https://www.usenix.org/system/files/osdi25-jiang.pdf",
            "topics": ["training reliability", "LLM training"],
            "problem": "Many training bugs do not crash: a wrong API call, a missed gradient sync or a corrupted state update just makes the model train worse, and the only signals people watch, loss and accuracy curves, fluctuate too much to reveal it until much compute is wasted. Generic invariant miners like Daikon capture low-level variable relations, not the semantics of training.",
            "solution": "TrainCheck instruments training programs, infers training invariants from traces of known-good runs using generic relation templates with preconditions (for example that parameters are identical across data-parallel ranks after each step, or that an API call is followed by a particular state change), and then checks only the relevant invariants continuously on a new training job, pointing to the violated invariant for debugging.",
            "key_result": "Detects 18 of 20 reproduced real-world silent training errors within a single training iteration and uncovered 6 previously unknown bugs in popular training libraries (from the abstract).",
            "detail": {
                "problem_html": """<p>Training pipelines combine user code, frameworks (PyTorch, DeepSpeed, Accelerate, Transformers), compilers, drivers and hardware, all evolving quickly. The authors study real silent errors and find root causes across all of these layers: API misuse, wrong assumptions about framework behavior, incorrect state updates, concurrency, hardware and driver faults. The common symptom is that training continues but the model is subtly wrong.</p>
<p>Current practice detects such errors with signal-based monitors on loss and accuracy: spike detectors, trend detectors and anomaly detection. Those signals are noisy by nature, so thresholds are either loose (miss errors) or tight (false alarms), and they react only after the damage shows up in the metrics. Research tools like PyTea and NeuRI check tensor shape constraints on APIs, which catches crashes rather than silent numerical or state errors. Handwritten checks cannot keep up with fast-changing frameworks.</p>""",
                "method_html": """<p><strong>Instrumentation.</strong> TrainCheck monkey-patches framework APIs to record invocations and uses proxy objects to intercept updates to model and optimizer state, which avoids the 200x to 550x slowdown the authors measured when serializing full model states. Traces record API calls, arguments, and changes of tracked variables.</p>
<p><strong>Invariant inference.</strong> A set of generic <strong>relation templates</strong> describes the kinds of rules that matter for training, such as consistency of a value across ranks or steps, an event always following another, or an API call always changing a given state. For each template, TrainCheck generates hypotheses from the traces of reference training programs and keeps those that hold. Each invariant carries a <strong>precondition</strong> describing when it applies; preconditions improve accuracy, reduce false positives, explain where a violation arises, and limit checking to relevant cases. The key design insight is to observe behavior at the level between model metrics and raw variables, where invariants are both simple and precise.</p>
<p><strong>Proactive checking.</strong> For a new training pipeline TrainCheck selects the invariants whose preconditions apply, instruments only what they need, and a verifier checks traces online. A violation is reported with the invariant and the relevant trace, which localizes the bug (for instance which API or which rank diverged).</p>""",
                "method_diagrams": [
                    {"title": "TrainCheck workflow", "ascii": """reference training programs (known good)
     | instrument: monkey-patch APIs, proxy state updates
     v
traces --> hypotheses from relation templates --> validated invariants
                                                  (with preconditions)
new training job
     | selective instrumentation (only what invariants need)
     v
online verifier --violation--> report: invariant + trace (debug hint)"""},
                    {"title": "Example invariant and the silent error it catches", "ascii": """invariant: after optimizer.step(), parameter p is identical on all DP ranks
           precondition: data-parallel training, p not sharded
bug:       a library skips gradient all-reduce for some parameters
signal monitors: loss still decreases, slightly slower -> nothing flagged
TrainCheck: rank 0 p != rank 3 p after step 1 -> violation in iteration 1"""},
                ],
                "results_html": """<p>Experiments ran on a server with one NVIDIA A40 (and one with 8 A2 GPUs for distributed traces), Python 3.10 and PyTorch 2.2.2. The authors reproduced 20 real-world silent training errors from GitHub issues, StackOverflow, social media and their own study, spanning user code, frameworks, compilers and hardware. Baselines are spike, trend and anomaly-detection monitors on loss and accuracy, plus PyTea and NeuRI.</p>
<p>TrainCheck detected <strong>18 of the 20 errors</strong>, all within a single training iteration of the fault, and its violated invariants pointed at or near the root cause; the signal-based detectors together caught only 2 extreme cases where the model stopped learning, and the shape-constraint tools caught none of the silent ones. The two misses involve state that TrainCheck does not track (Python primitive variables and a corrupted state dict inside a checkpoint function). Applied to real libraries it found <strong>6 new bugs</strong> in DeepSpeed, Accelerate and others. False positives were measured on 63 bug-free training programs split into inference and validation sets.</p>""",
                "results_chart": {"title": "Silent errors detected out of 20 reproduced (Section 5)", "unit": "errors", "note": "Section 5: TrainCheck 18 of 20; the spike, trend and anomaly signal detectors together detected 2.",
                                  "bars": [{"label": "Signal-based detectors (combined)", "value": 2}, {"label": "TrainCheck", "value": 18}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Loss curves are a poor bug detector; invariants about training semantics catch silent errors immediately and explain them.</li>
<li>The right observation level is API calls and state updates, above raw variables and below model metrics.</li>
<li>Invariants learned from correct runs transfer to new pipelines when guarded by preconditions.</li>
<li>Part of a broader 2025 and 2026 OSDI trend on training reliability, alongside straggler analysis and SDC detection.</li>
<li>Limitation: evaluated on small-scale reproductions; overhead and coverage at thousands of GPUs remain open.</li>
</ul>""",
            },
        },
        {
            "slug": "llm-stragglers",
            "title": "Understanding Stragglers in Large Model Training Using What-if Analysis",
            "authors": "Jinkun Lin et al. (New York University, ByteDance Seed, Zhejiang University, ByteDance)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/lin-jinkun",
            "pdf": "https://www.usenix.org/system/files/osdi25-lin-jinkun.pdf",
            "topics": ["training reliability", "LLM training"],
            "problem": "LLM training synchronizes thousands of GPUs every step, so one slow worker slows everyone, but stragglers are usually blamed on bad hardware without measurement. Classic straggler mitigation with backup workers assumes infrequent synchronization and does not fit LLM training, and nobody had quantified how often stragglers occur in production or what really causes them.",
            "solution": "Collect operation-level traces of LLM training jobs from a ByteDance cluster over five months, rebuild each job's dependency model, and use trace-based what-if simulation: replay the job with straggling operations replaced by their peers' typical duration and compare completion time with reality, then attribute slowdown to workers, pipeline stages, operation types and root causes.",
            "key_result": "42.5% of jobs are at least 10% slower because of stragglers and at the tail jobs waste 45% of their allocated resources; most stragglers come from computation imbalance (pipeline stage partitioning, sequence-length variance) and garbage-collection pauses rather than faulty hardware (Section 1).",
            "detail": {
                "problem_html": """<p>Hybrid-parallel training with data, tensor, pipeline and context parallelism makes every step a chain of collective operations. If one worker is slow, all its peers wait at the next collective. The usual mental model is that stragglers are a hardware problem: a degraded GPU, a slow NIC, a bad link, to be found and drained.</p>
<p>The authors argue that this is untested. Stragglers can also come from unpredictable stalls affecting workers at different times (such as garbage collection), from data skew, or from poor partitioning of work across pipeline stages. Distinguishing these requires knowing what a job <em>would</em> have taken without the slow operations, which raw step times cannot tell. The cluster studied has DGX-like servers with eight GPUs, several high-bandwidth NICs, overprovisioned networking, and jobs running customized Megatron-LM with exclusive GPUs.</p>""",
                "method_html": """<p><strong>Traces.</strong> For five months, training jobs in the cluster recorded operation-level traces (compute kernels and communication operations with timing per worker). The study covers jobs using data, tensor and pipeline parallelism; expert parallelism was not used in the analyzed jobs.</p>
<p><strong>What-if analysis.</strong> From each job's trace the authors build its dependency model: which operations wait on which, within a worker and across collectives. A simulator then re-executes the job with chosen operations set to their non-straggling durations, giving an ideal completion time T_ideal. Slowdown is T / T_ideal. By fixing only subsets (operations on one worker, only the last pipeline stage, only compute or only communication) they attribute the slowdown: for example the share recovered by fixing the slowest 3% of workers indicates whether a few bad machines are to blame.</p>
<p><strong>Root-cause analysis.</strong> Combining simulation with manual inspection they identify recurring causes. <strong>Last-stage imbalance</strong>: the final pipeline stage also computes the loss and logits, so its forward and backward compute were 2.07x and 1.41x an average stage in one job. <strong>Sequence-length imbalance</strong>: long-context datasets have long-tailed lengths and microbatch time tracks the sum of squared sequence lengths, so random data-parallel ranks straggle each step. <strong>Garbage-collection pauses</strong> in the Python process stall individual workers.</p>
<p><strong>SMon.</strong> Parts of the pipeline were turned into a monitoring system, SMon, deployed at ByteDance and used by on-call engineers to detect stragglers in important jobs.</p>""",
                "method_diagrams": [
                    {"title": "What-if analysis on a job trace", "ascii": """job trace: ops per worker with timings + dependencies (collectives)
        |
        v
dependency graph  ----simulate with selected ops 'fixed'---->  T_ideal(S)
                  (fixed op time = typical peer duration)
slowdown = T_actual / T_ideal(all)
attribution: fix only {slowest 3% workers} / {last PP stage} /
             {compute ops} / {comm ops} -> share of slowdown recovered"""},
                    {"title": "Why a slow rank stalls everyone", "ascii": """DP rank 0: [F&B microbatch, short seqs   ]....wait....[allreduce]
DP rank 1: [F&B microbatch, one 32K seq ...................][allreduce]
DP rank 2: [F&B, short seqs ]..........wait.............[allreduce]
step time = slowest rank; the slow rank changes every step
(sequence-length variance, not a faulty GPU)"""},
                ],
                "results_html": """<p>The study uses a five-month trace from ByteDance's LLM training cluster. Key findings: stragglers are widespread, with <strong>42.5% of jobs at least 10% slower</strong> because of them; at the tail, stragglers make jobs waste <strong>45% of their allocated resources</strong>. Within a straggling job most steps are slowed similarly, so the problems are persistent rather than transient. Stragglers are more often caused by slow <strong>computation</strong> than slow communication, and job size does not correlate positively with straggler slowdown.</p>
<p>Slow workers due to hardware explain only a minority of cases. Pipeline-stage imbalance, especially the last stage (still 1.55x the other stages in forward compute even after manual tuning in one job), sequence-length imbalance in long-context jobs, and garbage-collection pauses account for many of the observed stragglers. These point to software fixes (balanced partitioning, length-aware packing, controlled GC) rather than hardware replacement.</p>""",
                "results_chart": None,
                "results_ascii": """share of jobs by straggler slowdown (Section 4.1)
 >= 10% slower :  ##########################  42.5% of jobs
 tail jobs     :  up to 45% of allocated GPU resources wasted""",
                "takeaways_html": """<ul>
<li>In production LLM training, stragglers are mostly a software and workload-balance problem, not a hardware one.</li>
<li>What-if simulation on dependency-aware traces turns "the job is slow" into attributable causes.</li>
<li>Three practical culprits: loss computation on the last pipeline stage, long-tailed sequence lengths, and garbage collection.</li>
<li>Complements WLB-LLM in the same program, which fixes the sequence-length imbalance this study measures.</li>
<li>Limitation: one company's cluster and Megatron-based stack, without expert parallelism; causes may differ elsewhere.</li>
</ul>""",
            },
        },
        {
            "slug": "fuselink",
            "title": "Enabling Efficient GPU Communication over Multiple NICs with FuseLink",
            "authors": "Zhenghang Ren et al. (Hong Kong University of Science and Technology, USTC, MetaX, MIT, Peking University, Meta)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/ren",
            "pdf": "https://www.usenix.org/system/files/osdi25-ren.pdf",
            "topics": ["collective communication", "GPU networking"],
            "problem": "ML servers have one NIC per GPU, and libraries like NCCL statically bind each GPU to its nearest NIC. When traffic is imbalanced, as with expert-parallel all-to-all, uneven KV or activation transfers in LLM serving, or skewed embedding exchange in recommendation training, a few NICs saturate while the others sit idle, and a single GPU can never use more than one NIC's bandwidth.",
            "solution": "Fuse the intra-server and inter-server networks: FuseLink relays a GPU's traffic over NVLink to peer GPUs whose NICs are idle, which send it through their PCIe-attached NIC with GPUDirect RDMA, and does the reverse on the receiver. A scheduler monitors NIC load and remaps traffic, and the whole thing plugs into NCCL as a network module with no application changes.",
            "key_result": "Up to 212 GB/s between two GPUs on different servers, 1.04x to 2.73x lower time-to-first-token in LLM serving, up to 1.3x MoE training throughput and up to 1.2x DLRM training speed compared with NCCL (from the abstract).",
            "detail": {
                "problem_html": """<p>A modern GPU server pairs each of its eight GPUs with a dedicated 400 Gbps NIC through a PCIe switch, and connects the GPUs with NVLink and NVSwitch. NCCL and similar libraries assign each GPU's inter-server traffic to its directly attached NIC. That is ideal when all GPUs send equal amounts, as in a ring all-reduce, but many ML workloads are imbalanced.</p>
<p>Examples: LLM serving instances on different GPUs have different communication demands; expert-parallel training sends tokens to whichever experts the router picked, so all-to-all volumes vary per GPU; recommendation models exchange embeddings whose volume varies across GPUs. Under static binding the busiest GPU's NIC becomes the bottleneck while the others are idle, and a single GPU is limited to about 50 GB/s. Existing tricks route around suboptimal PCIe paths using NVLink but cannot combine NICs for one GPU, because the intra- and inter-server networks are managed separately.</p>""",
                "method_html": """<p><strong>GPU relays.</strong> To send through an idle NIC attached to GPU k, the sender copies data over NVLink into a buffer on GPU k; GPU k's NIC then reads it with GPUDirect RDMA and sends it. On the receiver the data can land on a different GPU and be forwarded over NVLink to the destination. Because NVLink bandwidth far exceeds a NIC's, relaying adds little latency and lets one GPU drive several NICs at once.</p>
<p><strong>Scheduling.</strong> A FuseLink scheduler daemon monitors per-NIC load and decides, per communication operation, which direct and indirect NICs to use and which relay GPUs serve them. It exploits the fact that ML traffic patterns change slowly relative to individual operations, so decisions can be cached. On the receiver side the mapping may give an indirect NIC a suboptimal data path to its relay GPU; FuseLink bounds this suboptimality by sender remapping on subsequent sends.</p>
<p><strong>Low control overhead.</strong> NIC status checks, relay buffer management and work-request posting are optimized so the control plane does not erase the bandwidth gain; the paper reports per-operation processing overheads in Table 3.</p>
<p><strong>NCCL integration.</strong> FuseLink is about 3000 lines of C++ implemented as a network plugin that replaces NCCL's default InfiniBand module: NCCL proxy threads call FuseLink instead of posting RDMA work requests directly, so applications need no code changes.</p>""",
                "method_diagrams": [
                    {"title": "Static GPU-NIC binding versus FuseLink relays", "ascii": """server A                                server B
 GPU0 --PCIe-- NIC0 ===== busy =====>  NIC0 --PCIe-- GPU0
 GPU1 --PCIe-- NIC1        idle        NIC1          GPU1
 GPU2 --PCIe-- NIC2        idle        NIC2          GPU2
static: GPU0 -> GPU0 limited to one NIC (~50 GB/s)

FuseLink: GPU0 --NVLink--> GPU1 buffer --NIC1==> NIC1 -> GPU1 --NVLink--> GPU0
          GPU0 --NVLink--> GPU2 buffer --NIC2==> NIC2 -> GPU2 --NVLink--> GPU0
          one GPU pair uses several NICs in parallel"""},
                    {"title": "Integration into NCCL", "ascii": """ML app (PyTorch, SGLang, ...)  -- unchanged
   |
 NCCL collectives -> proxy threads
   |  network plugin API
 FuseLink module: pick direct/indirect NICs, relay GPUs, post RDMA
   |                         ^
 NICs + NVLink               | NIC load
 FuseLink scheduler daemon --+"""},
                ],
                "results_html": """<p>Testbed: servers with an Intel 8480C CPU, eight NVIDIA Hopper GPUs on NVLink and NVSwitch (up to 200 GB/s intra-server), and eight ConnectX-7 400 Gbps NICs, each attached to one GPU through a PCIe bridge. FuseLink runs as a scheduler daemon and an NCCL plugin; the baseline is NCCL with its default static binding.</p>
<p>Between two GPUs on different servers, FuseLink reaches <strong>212 GB/s using six NICs</strong> versus about 50 GB/s through a single NIC. In applications with imbalanced traffic it reduces time-to-first-token in LLM serving by 1.04x to 2.73x, improves mixture-of-experts training throughput by up to 1.3x, and speeds up DLRM training by up to 1.2x. The control-plane overhead per network operation is small relative to transfer times.</p>""",
                "results_chart": {"title": "Inter-server bandwidth for one GPU pair (Figure 9)", "unit": "GB/s", "note": "Figure 9 and Section 6: default single-NIC binding about 50 GB/s; FuseLink up to 212 GB/s with six NICs.",
                                  "bars": [{"label": "NCCL, one NIC", "value": 50}, {"label": "FuseLink, six NICs", "value": 212}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>One-NIC-per-GPU binding wastes bandwidth whenever traffic is imbalanced, which is the normal case for MoE and serving.</li>
<li>NVLink is fast enough to act as a relay fabric, so idle NICs on other GPUs can be borrowed.</li>
<li>A transparent NCCL plugin gets the benefit without touching applications.</li>
<li>Limitation: relaying consumes NVLink bandwidth and GPU memory for buffers that the workload might also need; gains vanish for balanced traffic.</li>
</ul>""",
            },
        },
        {
            "slug": "xsched",
            "title": "XSched: Preemptive Scheduling for Diverse XPUs",
            "authors": "Weihang Shen et al. (Shanghai Jiao Tong University)",
            "url": "https://www.usenix.org/conference/osdi25/presentation/shen-weihang",
            "pdf": "https://www.usenix.org/system/files/osdi25-shen-weihang.pdf",
            "topics": ["GPU scheduling", "accelerators"],
            "problem": "GPUs, NPUs, ASICs and FPGAs mostly run submitted commands in order through hardware queues with little or no preemption, so a high-priority task waits behind whatever a background task has already queued, and policies like priority or fair bandwidth sharing cannot be enforced. Existing preemptive GPU schedulers are tied to specific hardware or drivers and do not carry over to other accelerators.",
            "solution": "Expose a preemptible command queue abstraction, XQueue, analogous to a CPU thread, and implement it over a multi-level hardware model: level 1 preempts commands not yet launched, level 2 preempts launched but not yet executing commands, level 3 preempts running commands. Each XPU implements the highest level it can, and hardware-agnostic policies run on top.",
            "key_result": "Adapted to ten XPUs across seven software platforms; reduces P99 latency of high-priority tasks by up to 2.10x, cuts P99 frame latency in a video-conferencing case by 9.26x, and lowers P99 inference latency in Triton by 30.0% (Section 1).",
            "detail": {
                "problem_html": """<p>Accelerators are increasingly shared: several inference models on one GPU, a foreground and a background job on a laptop NPU, mixed workloads on an SoC with GPU and NPU. Applications need priorities and fairness, but XPU hardware schedulers typically consume commands from hardware queues in submission order. Once many commands are in flight, a newly arrived urgent task must wait for all of them.</p>
<p>Prior GPU schedulers rely on vendor-specific mechanisms (driver-level time slicing, kernel instrumentation, specific GPU generations), and there are many XPUs with different capabilities and fast-moving software stacks. The challenge is a single abstraction and policy layer that runs well on advanced devices while still working on "wimpy" ones that offer almost no scheduling support.</p>""",
                "method_html": """<p><strong>XQueue.</strong> Each XPU task is a sequence of commands (kernels, memory copies, tensor operators). XSched intercepts the task's submissions into an XQueue, which it controls, and forwards commands into the hardware queue (hwQueue) only as policy allows. Preemption means suspending an XQueue and resuming another; policies such as fixed priority and bandwidth partition are written against XQueues, independent of hardware.</p>
<p><strong>Level 1: pending command preemption.</strong> Works on any XPU: XSched keeps only a bounded number of commands in flight (a threshold tuned per device, 2 to 16 in the evaluation) and holds the rest in the XQueue. Preempting means stopping forwarding; latency is the time to drain in-flight commands, about threshold times the command duration.</p>
<p><strong>Level 2: in-flight command preemption.</strong> If the device or driver allows deactivating or flushing submitted commands, XSched removes in-flight but not-yet-running commands, so latency drops to roughly one command duration.</p>
<p><strong>Level 3: running command preemption.</strong> On devices that can interrupt and save a running kernel's context, XSched preempts immediately. The paper implements Lv3 on an NVIDIA GV100 using an undocumented driver interface, Lv2 on a K40m and on an Intel NPU3720 with new firmware, and Lv1 elsewhere, and shows the model lets support be upgraded incrementally as hardware evolves.</p>""",
                "method_diagrams": [
                    {"title": "XQueue between applications and the hardware queue", "ascii": """app A (high prio) -> XQueue A --+
app B (background) -> XQueue B --+--> XSched policy (priority, bandwidth)
                                 |        forwards <= threshold commands
                                 v
                           hwQueue on the XPU  -> executes in order
preempt B: stop forwarding B (Lv1), flush B's in-flight cmds (Lv2),
           interrupt B's running kernel (Lv3)"""},
                    {"title": "Preemption latency by hardware level", "ascii": """in-flight threshold = 8, command time = T
Lv1 pending only      : wait for 8 in-flight commands      ~ 8T
Lv2 in-flight         : wait for the running command only   ~ 1T
Lv3 running           : interrupt and save context          << T"""},
                ],
                "results_html": """<p>XSched was adapted to ten XPUs: NVIDIA (Kepler, Volta, Ampere), AMD and Intel GPUs, Ascend, Intel and NVIDIA NPUs, NVIDIA PVA and OFA ASICs, and Xilinx FPGAs, across seven software platforms. Experiments run a latency-sensitive foreground task against a background task under fixed-priority and bandwidth-partition policies, and three case studies.</p>
<p>With fixed priority XSched lowers the foreground task's P99 latency by <strong>up to 2.10x</strong> versus native hardware scheduling; on XPUs with Lv2 or Lv3 support (GV100, K40m, NPU3720) the foreground task stays close to standalone, while Lv1-only devices degrade 7.3% to 29.6%. Cooperative scheduling of NPU and GPU on an SoC cuts foreground P99 by up to 2.63x. Case studies: a video-conferencing app with two tasks on an Intel NPU sees <strong>9.26x</strong> lower P99 frame latency; multi-model inference in Triton sees <strong>30.0%</strong> lower P99 latency, comparable to the hardware-specific Paella.</p>""",
                "results_chart": {"title": "P99 latency reduction for the latency-critical task (Section 1)", "unit": "x", "note": "Section 1 and Section 7: fixed priority up to 2.10x; GPU+NPU cooperative scheduling up to 2.63x; NPU video conferencing 9.26x.",
                                  "bars": [{"label": "Fixed priority (best XPU)", "value": 2.10}, {"label": "NPU+GPU cooperative", "value": 2.63}, {"label": "Video conferencing (NPU)", "value": 9.26}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>A preemptible command queue is to accelerators what a thread is to CPUs: a unit that policies can schedule regardless of hardware.</li>
<li>Even devices with no preemption support can be scheduled by bounding in-flight commands; better hardware just lowers latency.</li>
<li>A layered hardware model lets one framework span from GPUs to FPGAs and track evolving drivers.</li>
<li>Limitation: Lv1 overhead and latency depend on command granularity, and Lv3 relied on an undocumented, potentially unstable driver interface.</li>
</ul>""",
            },
        },
    ],
}
