CONF = {
    "conf": "eurosys", "year": 2024, "name": "EuroSys 2024",
    "full_name": "19th European Conference on Computer Systems",
    "dates": "April 22 to 25, 2024, Athens, Greece",
    "url": "https://2024.eurosys.org/accepted-papers.html",
    "status": "held",
    "topics": ["DNN training", "GPU scheduling", "MoE training", "checkpointing", "ML compilers", "model serving"],
    "summary_html": """<p>EuroSys 2024 in Athens was a training-heavy year for ML systems. Of roughly 70 accepted papers, about a dozen were about machine learning infrastructure, and most of those were about making distributed training cheaper: automatic parallelism planning (<strong>Aceso</strong>, <strong>HAP</strong>), pipeline scheduling for variable-length multi-task data (<strong>DynaPipe</strong>), MoE communication scheduling (<strong>ScheMoE</strong>) and failure recovery without periodic checkpoints (<strong>Just-In-Time Checkpointing</strong>). The common message was that the planners and schedulers of 2021 and 2022 assumed homogeneous clusters, uniform micro-batches and dense models, and each of those assumptions had become false.</p>
<p>On the resource side, <strong>Orion</strong> showed that GPU sharing has to happen at the granularity of individual kernels and must know whether a kernel is compute or memory bound, otherwise colocated jobs destroy each other's tail latency. <strong>Blox</strong> argued that cluster-scheduler research needed a common modular toolkit so that policies could be compared on equal footing. Two papers looked at inference and cost models: <strong>GMorph</strong> fused separately trained DNNs into one multi-task network, and <strong>CDMPP</strong> predicted tensor-program latency across models and devices for compilers and device selection.</p>
<p>Compared with the previous year, LLMs had become the default workload in the training papers (GPT and T5 scale models, 1K-layer configurations), but LLM serving was still mostly absent; that shift arrived at EuroSys 2025.</p>""",
    "papers": [
        {
            "slug": "aceso",
            "title": "Aceso: Efficient Parallel DNN Training through Iterative Bottleneck Alleviation",
            "authors": "Guodong Liu et al. (Institute of Computing Technology CAS, Microsoft Research, University of Science and Technology of China, Shanghai Jiao Tong University)",
            "url": "https://dblp.org/rec/conf/eurosys/LiuMLSMYBW24.html",
            "pdf": None,
            "topics": ["DNN training", "GPU scheduling"],
            "problem": "Training a large model means combining data, tensor and pipeline parallelism, and picking the combination for a given model and cluster is NP-hard. Planners based on mathematical programming only search a subspace and still take hours once the model has hundreds of layers and the cluster has many GPUs, while the pruning that makes them tractable can throw away good configurations.",
            "solution": "Aceso searches iteratively: it evaluates the current configuration with a cost model, finds the single stage that is the bottleneck, enumerates the configuration adjustments that could relieve it together with their change in time and memory, applies the most promising one and repeats. Fixing one bottleneck at a time keeps each step cheap, and the stochastic walk covers parts of the space that subspace searches never visit.",
            "key_result": "Up to 1.33x higher training throughput than state-of-the-art systems with less than 5% of their configuration search cost, and the search scales to 1K-layer models (from the abstract).",
            "detail": {
                "problem_html": """<p>Large DNN training stacks the three classic parallel mechanisms. Data parallelism replicates the model and splits the batch, tensor parallelism splits individual operators across GPUs, and pipeline parallelism assigns groups of layers to stages. Each layer can in principle get its own tensor-parallel degree, recomputation choice and stage assignment, so the number of legal configurations explodes with model depth and cluster size.</p>
<p>Systems such as Alpa attack this with integer linear programming and dynamic programming over a restricted subspace, for example by fixing the structure of the pipeline before solving for the intra-stage plan. That keeps the solver tractable but has two costs. The search still runs for hours on big models, and any configuration outside the chosen subspace is invisible, even when it would be faster.</p>
<p>The paper observes that the performance of a 3D-parallel job is almost always dominated by one bottleneck at a time: the slowest pipeline stage, or a stage whose memory does not fit. Optimizing everything jointly is wasteful when only one knob matters at any point.</p>""",
                "method_html": """<p><strong>Profiling and cost model.</strong> Aceso first profiles the model's operators to collect execution times and communication costs, and uses those to estimate, for any candidate configuration, the time and memory of every pipeline stage. The estimate is what the search loop reads instead of running the job.</p>
<p><strong>Bottleneck identification.</strong> Given a configuration, the cost model names the stage that limits iteration time (the longest stage in the pipeline) or that violates the memory budget. That stage becomes the target of the current iteration.</p>
<p><strong>Adjustment primitives and impact inference.</strong> The system summarizes all possible configuration adjustments, for example moving a layer between stages, changing the tensor-parallel degree of a stage or enabling recomputation, together with how much each would change the resource consumption of the bottleneck. From those deltas it infers the effect on the bottleneck without re-evaluating the whole configuration, and picks an adjustment that mitigates it.</p>
<p><strong>Iteration.</strong> The adjusted configuration becomes the new starting point and the loop repeats until it converges on a configuration it cannot improve. Because the search is stochastic and local rather than an exhaustive subspace solve, it can reach configurations that mathematical programming approaches miss, and its cost grows gently with model depth, which is how the paper reaches 1K-layer models.</p>""",
                "method_diagrams": [
                    {"title": "Aceso search loop versus subspace solve", "ascii": """subspace solver (Alpa style)      Aceso
+----------------------------+    +----------+  stage time,  +------------+
| fix pipeline structure     |    | cost     |  memory       | find the   |
| solve ILP/DP in subspace   |    | model    | ------------> | bottleneck |
| hours for deep models      |    | (profile)|               +------------+
+----------------------------+    +----------+                     |
                                       ^      apply best adjustment v
                                  +----------+ <------ +------------------+
                                  | new      |         | enumerate knobs, |
                                  | config   |         | infer impact on  |
                                  +----------+         | the bottleneck   |
                                                       +------------------+
                                  repeat until no adjustment helps"""},
                ],
                "results_html": """<p>Aceso is implemented on top of Megatron-LM style training code (the artifact is released as a branch of Microsoft's SuperScaler repository) and compared against Alpa and Megatron-LM on GPT-3, T5 and Wide-ResNet models. The repository describes small-scale runs on 4 GPUs, larger runs on 32 V100 GPUs across 4 nodes, and scalability runs on configurations of up to 1024 layers.</p>
<p>The abstract reports up to <strong>1.33x</strong> higher throughput than the state-of-the-art systems, achieved with <strong>less than 5%</strong> of their search cost; the repository README lists search times of roughly 45 to 99 seconds for the small-scale models where the baseline planners take hours. The scalability experiment shows the search completing for 1K-layer models where subspace approaches become impractical.</p>""",
                "results_chart": {"title": "Training throughput relative to the best baseline (headline, abstract)", "unit": "x", "note": "Abstract: up to 1.33x throughput improvement over state-of-the-art systems (Alpa and Megatron-LM in the evaluation) with less than 5% of the search cost. Per-model values are in the paper's evaluation section.",
                                  "bars": [{"label": "Best baseline", "value": 1.0}, {"label": "Aceso (best case)", "value": 1.33}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Parallelism planning does not need a global solver: a cost model plus a greedy, bottleneck-driven walk reaches good configurations in seconds to minutes.</li>
<li>Searching the full configuration space stochastically can beat an exact search over a pruned subspace.</li>
<li>Search cost matters because clusters, models and failure-induced reconfigurations change often; a planner that takes hours cannot be rerun.</li>
<li>Limitation: the quality of the result depends on the cost model, and a local search can stop at a local optimum; the paper's claims are up to 1.33x over strong baselines rather than guaranteed optimality.</li>
<li>Later work on heterogeneous and dynamic clusters (HAP at the same conference, Sailor, HARP) kept the fast-planner theme.</li>
</ul>""",
            },
        },
        {
            "slug": "orion-gpu-sharing",
            "title": "Orion: Interference-aware, Fine-grained GPU Sharing for ML Applications",
            "authors": "Foteini Strati et al. (ETH Zurich)",
            "url": "https://anakli.inf.ethz.ch/papers/orion_eurosys24.pdf",
            "pdf": "https://anakli.inf.ethz.ch/papers/orion_eurosys24.pdf",
            "topics": ["GPU scheduling", "model serving"],
            "problem": "A single DNN job rarely saturates a GPU: its kernels run one after another, each for tens to thousands of microseconds, and each saturates either compute units or memory bandwidth while leaving the other idle. Existing sharing mechanisms are either too coarse (time slicing, MIG) or blind to interference (MPS, streams, REEF), so colocating a best-effort job inflates the tail latency of the latency-critical one.",
            "solution": "Orion intercepts every kernel launch from the clients sharing a GPU, profiles each kernel offline as compute- or memory-bound with its SM demand and duration, and only lets a best-effort kernel run alongside the high-priority job when it has the opposite resource profile, is small enough, and the outstanding best-effort work stays below a fraction of the high-priority request latency.",
            "key_result": "Orion keeps p99 latency of a high-priority inference job close to its dedicated-GPU value while raising per-GPU request throughput by up to 7.3x when colocating best-effort inference, and saves up to 1.49x in training cost when colocating training jobs (from the abstract).",
            "detail": {
                "problem_html": """<p>The paper starts from utilization traces. On a V100, popular inference and training workloads keep compute throughput utilization between 18% and 72% and memory bandwidth utilization between 21% and 49%, even with no input or communication stalls. The reason is structural: a DNN is a chain of data-dependent kernels, each short, and a convolution that saturates the SMs leaves memory bandwidth idle while a batch-norm that saturates bandwidth leaves compute idle.</p>
<p>A toy experiment makes the point. Two Conv2d kernels colocated on separate streams run no faster than sequentially (0.98x), two BatchNorm kernels gain 1.08x, but a Conv2d next to a BatchNorm finishes 1.41x faster than running them back to back, because their resource demands are complementary.</p>
<p>Existing sharing does not exploit this. Temporal sharing (Gandiva, Salus, Clockwork, TGS) runs one job at a time and suffers head-of-line blocking when an inference request arrives behind a training iteration. MIG partitions are coarse and slow to reconfigure. MPS and CUDA streams let kernels overlap but with no control over who runs with whom, so the high-priority job's tail latency explodes. REEF schedules by kernel size and priority but ignores compute versus memory intensity, so it either interferes or starves the best-effort job.</p>""",
                "method_html": """<p><strong>Kernel interception.</strong> Orion is a dynamically linked library under PyTorch (about 3000 lines of C++/CUDA) that wraps CUDA runtime, cuDNN and cuBLAS entry points. Each client's kernel launches and memory operations are redirected into a per-client software queue instead of going to the GPU, so a scheduler thread decides the submission order.</p>
<p><strong>Offline profiling.</strong> Before deployment, each workload is run once under Nsight Systems and Nsight Compute. For every kernel Orion records its duration, the number of SMs it needs (from blocks, threads, registers and shared memory), and whether roofline analysis classifies it as compute-bound or memory-bound (a kernel is labeled by whichever utilization exceeds 60%; tiny kernels with neither are marked unknown and allowed to run with anything). It also records the high-priority job's request latency or iteration time on a dedicated GPU.</p>
<p><strong>Scheduling policy.</strong> The scheduler polls the queues. High-priority kernels are submitted immediately on a high-priority CUDA stream. A best-effort kernel is submitted on its own stream only if no high-priority kernel is running, or if it needs fewer SMs than a threshold and has the opposite resource profile to the high-priority kernel currently running. Because GPUs cannot preempt a running kernel, Orion also tracks the expected duration of outstanding best-effort kernels (using CUDA events to poll completion without blocking) and stops submitting when that total exceeds <code>DUR_THRESHOLD</code>, 2.5% of the high-priority request latency by default. Multiple best-effort clients are served round-robin.</p>
<p><strong>Memory operations.</strong> Memory allocations and copies are passed through, preserving blocking and asynchronous semantics; synchronizing operations such as <code>cudaMalloc</code> cause Orion to synchronize all clients to keep memory accesses valid. Orion assumes the colocated jobs fit in GPU memory and leaves swapping to orthogonal mechanisms.</p>""",
                "method_diagrams": [
                    {"title": "Orion architecture and admission test for a best-effort kernel", "ascii": """offline: Nsight profiles -> per kernel {duration, SMs, compute|memory bound}

client HP (inference) --launch--> [queue HP] --always-----> stream HP (prio)
client BE (training)  --launch--> [queue BE] --admit?----->  stream BE
                                                  |                  \\
        Orion scheduler thread (per GPU) ---------+                   GPU
        admit a BE kernel only if:                                   /
          no HP kernel running                                SMs + HBM
          OR (BE.sm_needed < SM_THRESHOLD
              AND BE.profile != HP.profile)   e.g. conv (compute) + BN (mem)
          AND outstanding BE work < DUR_THRESHOLD (2.5% of HP latency)"""},
                ],
                "results_html": """<p>Experiments ran on an NVIDIA V100-16GB (Google Cloud n1-standard-8) with a generalization check on an A100-40GB, using ResNet50, ResNet101, MobileNetV2, BERT and Transformer for three colocation cases: high-priority inference with best-effort training (inf-train), training with training (train-train) and inference with best-effort inference (inf-inf). Inference arrivals follow uniform, Poisson or the Apollo autonomous-driving trace; baselines are temporal sharing, CUDA streams, MPS, REEF-N (the NVIDIA variant of REEF) and Tick-Tock, with dedicated GPUs as the ideal.</p>
<p>For inf-train, REEF's p99 inference latency averaged 3.44x the ideal on the Apollo trace and 2.5x with Poisson arrivals, while Orion stayed within 14% of ideal, 2.3 to 3x lower than REEF, and raised aggregate throughput by up to 1.3x (Apollo) and 2.3x (Poisson) over a dedicated inference GPU. Colocating training with inference on one GPU instead of two saved 1.26x to 1.49x in cost (Table 4). Orion raised the inference job's average compute throughput utilization from 7% to 36% and memory bandwidth utilization from 10% to 47%.</p>
<p>For train-train, Orion kept the high-priority job within 16% of its dedicated throughput and cut makespan and cost by 1.29x versus sequential execution, where MPS managed 1.14x. For inf-inf, p99 stayed within 22% (Apollo) and 15% (Poisson) of ideal while aggregate throughput rose up to 2x and 7.3x. With five inference clients on an A100, MPS was 2.2x over ideal p99 and REEF 21% over, Orion 9%. Interception overhead was under 1%.</p>""",
                "results_chart": {"title": "p99 latency of high-priority inference, inf-train, Apollo trace (relative to dedicated GPU)", "unit": "x ideal", "note": "Section 6.2.1: REEF's inference latency is on average 3.44x the ideal for the Apollo trace; Orion keeps p99 within 14% of ideal on average across colocated training jobs (Figure 6).",
                                  "bars": [{"label": "Dedicated GPU (ideal)", "value": 1.0}, {"label": "Orion", "value": 1.14}, {"label": "REEF-N", "value": 3.44}]},
                "results_ascii": """compute util of ResNet50 inference alone vs. with Orion + BE training (Fig 8)
 alone : |#....|#....|#....|#....|   avg  7%   (bursts, idle between requests)
 Orion : |####.|###..|####.|###..|   avg 36%   (BE kernels fill the gaps,
                                                p99 of inference within 14%)""",
                "takeaways_html": """<ul>
<li>GPU underutilization is a property of the kernel stream, not of batch size: fix it by overlapping kernels with complementary resource profiles from different jobs.</li>
<li>Interference awareness needs three signals per kernel: compute versus memory boundness, SM footprint and expected duration; the ablation shows the first two matter about equally.</li>
<li>Without kernel preemption, throttling outstanding best-effort work (the duration threshold) is what protects tail latency.</li>
<li>Limitations: offline profiling per workload, no modeling of cache or PCIe interference, clients must fit in GPU memory together, and LLMs were out of scope because of their memory footprint.</li>
<li>Later GPU-sharing work (FreeRide, PairSight, Taming GPU underutilization) built on the compute/memory colocation idea.</li>
</ul>""",
            },
        },
        {
            "slug": "hap-spmd",
            "title": "HAP: SPMD DNN Training on Heterogeneous GPU Clusters with Automated Program Synthesis",
            "authors": "Shiwei Zhang et al. (University of Hong Kong, Alibaba Group)",
            "url": "https://arxiv.org/abs/2401.05965",
            "pdf": "https://arxiv.org/pdf/2401.05965",
            "topics": ["DNN training", "collective communication"],
            "problem": "Clusters increasingly mix GPU generations and link speeds, but SPMD training systems (GShard, Megatron style sharding) assume identical devices and even shards. Giving a slow GPU the same shard as a fast one wastes the fast one; giving uneven shards breaks the assumptions of NCCL collectives, which need equal sizes and otherwise pad.",
            "solution": "HAP jointly chooses, for every tensor, the sharding dimension, the per-device sharding ratios and the collective implementation. It synthesizes the distributed program from scratch with an A*-guided syntax-guided search that must be semantically equivalent to the single-device program, solves the ratios as a linear program, and alternates the two until convergence, folding padded all-gather versus grouped broadcast and sufficient factor broadcasting into the same search.",
            "key_result": "Up to 2.41x speedup over existing systems on a heterogeneous 64-GPU cluster, with competitive performance on homogeneous clusters and only seconds of program synthesis time (from the abstract and Section 7).",
            "detail": {
                "problem_html": """<p>SPMD parallelism generalizes data and intra-op model parallelism: every device runs the same program on a shard of each tensor, and collectives (all-gather, reduce-scatter, all-reduce, all-to-all) convert between sharding layouts. It scales well because compilation time does not grow with device count, and it is how MoE and Megatron-style models are trained. Yet almost all SPMD systems were built for homogeneous clusters.</p>
<p>On a heterogeneous cluster three coupled decisions appear. Which dimension to shard each tensor on, how large each device's shard should be, and how to implement each collective. The paper shows the coupling with a Transformer run on two P100s and two A100s: shards proportional to compute speed win when computation dominates, but even shards win when communication dominates, because collective time is set by the largest shard. The best ratio sits between the two and differs per layer.</p>
<p>Communication primitives add their own trap. NCCL all-gather and reduce-scatter require equal shard sizes, so uneven shards must be padded and trimmed, wasting bandwidth; the alternative, a group of broadcasts, avoids padding but pays more launch overhead. Which is faster depends on how skewed the ratios are, so the choice cannot be made before the ratios are known. The same holds for sufficient factor broadcasting, which replaces all-reduce on a gradient by all-gather on its low-rank factors and whose benefit depends on batch size and device speed.</p>""",
                "method_html": """<p><strong>Iterative optimization.</strong> HAP has two components that take turns. The program synthesizer finds the best distributed program Q for fixed sharding ratios B; the load balancer finds the best B for fixed Q. Starting from ratios proportional to device FLOPS, it alternates until the pair stops changing or oscillates, and keeps the best pair seen.</p>
<p><strong>Cost model.</strong> Because collectives synchronize all devices, the program is divided into stages, each a collective followed by computation. Iteration time is the sum over stages of the collective time plus the slowest device's compute time. Compute time is linear in the sharding ratio (from profiled FLOPS); collective time is a fitted linear model of NCCL latency and bandwidth applied to the largest shard. The model correlates with measured time at 0.970.</p>
<p><strong>Program synthesis.</strong> Instead of rewriting the single-device program operator by operator, HAP synthesizes a program on a distributed instruction set (sharded placeholders and parameters, computation, collectives) whose semantics match the original under a background theory of Hoare triples derived automatically from the single-device graph. Syntax-guided synthesis with an A* search explores partial, possibly incorrect programs and validates the result, which lets it discover alternative but equivalent implementations, including where to insert sufficient factor broadcasting and which all-gather variant to use.</p>
<p><strong>Load balancer.</strong> With Q fixed, the per-stage ratios are the variables of a linear program solved with an off-the-shelf solver (CBC); independent segments are solved separately, so this step takes under a millisecond.</p>
<p><strong>Runtime.</strong> HAP is implemented on PyTorch (about 2800 lines of Rust for the synthesizer plus Python glue). A virtual device can be a GPU or a whole machine; inside a machine ordinary data parallelism runs over NVLink, and each cross-machine collective becomes gather or reduce to GPU 0, a global collective, then scatter or broadcast. The user API mirrors PyTorch DDP: pass a single-device model and a cluster spec, get a distributed model back.</p>""",
                "method_diagrams": [
                    {"title": "HAP alternating optimization", "ascii": """single-device program  +  cluster spec (FLOPS per device, NCCL latency/bw)
          |
          v           ratios B fixed
+--------------------+  ------------->  +------------------------------+
| program synthesizer|                  | distributed program Q        |
| syntax-guided A*   |                  | shard dims, all-gather impl, |
| equivalence via    |                  | sufficient factor broadcast  |
| Hoare-triple theory|  <-------------  +------------------------------+
+--------------------+   program Q fixed           |
          ^                                        v
          |                              +----------------------+
    new ratios B                         | load balancer: LP    |
          +----------------------------- | per-stage ratios     |
                                         +----------------------+
cost(Q,B) = sum over stages [ comm(largest shard) + max_j comp_j(B_j) ]"""},
                ],
                "results_html": """<p>The testbed is 8 cloud machines with 64 GPUs: two machines with 8 V100s each (NVLink inside) and six with 8 P100s each, about 10.4 Gbps between machines. Models are VGG19, ViT, BERT-Base and a BERT-MoE with GShard-style expert layers, trained with weak scaling. Baselines are data parallelism with even ratios (DP-EV), with compute-proportional ratios (DP-CP), DeepSpeed (ZeRO plus MoE sharding) and TAG, a heterogeneity-aware system limited to data and inter-op parallelism.</p>
<p>On the heterogeneous cluster HAP reaches <strong>2.41x</strong> speedup on VGG19 at 32 GPUs, where it switches the communication-heavy fully connected layers to model parallelism, and <strong>28%</strong> speedup on BERT-Base at 64 GPUs; on ViT it matches DP-CP and on BERT-MoE it rediscovers a strategy as good as DeepSpeed's hand-designed expert sharding, which the DP baselines cannot even run without going out of memory. On a homogeneous 32-P100 subset it still beats the best baseline by up to 217%, 19%, 22% and 13% on the four models.</p>
<p>The ablation attributes most of the gain to the program synthesizer, with the load balancer second; communication optimization contributes little on this cluster because the GPU speed gap is modest. A case study with 2 A100s and 2 P100s shows uneven expert placement giving up to 64% speedup over DeepSpeed, which must pad experts to a multiple of the device count. Synthesis takes a few seconds for a 24-layer model.</p>""",
                "results_chart": {"title": "Speedup over the best baseline on the heterogeneous 64-GPU cluster", "unit": "x", "note": "Section 7.2 and Figure 13: up to 2.41x on VGG19 (32 GPUs) and 28% on BERT-Base (64 GPUs); ViT roughly matches DP-CP.",
                                  "bars": [{"label": "Best baseline", "value": 1.0}, {"label": "HAP, BERT-Base (64 GPUs)", "value": 1.28}, {"label": "HAP, VGG19 (32 GPUs)", "value": 2.41}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Heterogeneous SPMD training is a joint problem: sharding dimension, sharding ratio and collective implementation cannot be chosen independently.</li>
<li>Program synthesis with an equivalence theory lets the planner find alternative implementations (uneven shards, sufficient factor broadcasting) that rewrite-rule systems never generate.</li>
<li>Alternating a combinatorial search with a linear program is a cheap way to approach a joint optimum; synthesis finishes in seconds.</li>
<li>Limitation: the cost model assumes stage-level synchronization and NCCL-style collectives, the heterogeneous testbed had only two GPU types, and communication optimizations mattered little where the speed gap was small.</li>
<li>Follow-ups on heterogeneous training (HetAuto, HARP, HAPT) at later venues cite HAP as the SPMD baseline.</li>
</ul>""",
            },
        },
        {
            "slug": "dynapipe",
            "title": "DynaPipe: Optimizing Multi-task Training through Dynamic Pipelines",
            "authors": "Chenyu Jiang et al. (University of Hong Kong, Amazon Web Services, Boson AI)",
            "url": "https://arxiv.org/abs/2311.10418",
            "pdf": "https://arxiv.org/pdf/2311.10418",
            "topics": ["DNN training", "LLM training"],
            "problem": "Multi-task and instruction-tuning datasets such as FLANv2 mix 50-token classification prompts with 1000-token summarization inputs. Padding every sample to the longest in the batch wastes over 80% of tokens; packing short samples into long sequences avoids padding but makes attention cost grow quadratically with the packed length and needs masks to stop samples from attending to each other. Pipeline schedules like 1F1B also assume every micro-batch takes the same time.",
            "solution": "DynaPipe builds micro-batches dynamically per iteration: it sorts samples by length and uses dynamic programming over a profiled cost model to split them into variable-size micro-batches that minimize pipeline time under a memory limit. A memory-aware adaptive pipeline schedule injects micro-batches so that each stage keeps a safety stock of ready work, and a planned send/receive order prevents the deadlocks that irregular schedules would otherwise cause.",
            "key_result": "Up to 4.39x higher training throughput for T5 and 3.25x for GPT on FLANv2 compared with packing-based Megatron-LM plus DeepSpeed (from the abstract).",
            "detail": {
                "problem_html": """<p>A single LLM is now routinely fine-tuned on a mixture of tasks. In FLANv2 the average input is about 978 tokens for CNN/Daily Mail summarization but about 52 tokens for MNLI entailment, and the length distribution spans orders of magnitude. GPUs want uniform tensors, so the usual answer is to pad to the longest sequence in each mini-batch, which on FLANv2 makes more than 80% of processed tokens padding, or to pack many short samples into one sequence of a fixed maximum length.</p>
<p>Packing has its own cost. Attention within a packed sequence is computed across unrelated samples, so compute grows super-linearly with the packed length (a T5-11B layer on an A100 shows this clearly), and masks or positional tweaks are needed to avoid cross-contamination. The paper measures more than 50% throughput loss when the maximum packed length grows from 512 to 8192 while the real token count grows only 13.2%.</p>
<p>Making micro-batches variable raises three systems problems. There is no principled way to split a mini-batch into micro-batches of different shapes; fixed micro-batch sizes run out of memory on long sequences and equal-token micro-batches still hit OOM. The 1F1B pipeline schedule keeps zero safety stock in steady state, so any variation in micro-batch time idles devices, and the loss grows with the number of stages. And an irregular schedule breaks the implicit alignment of sends and receives between stages, which can deadlock NCCL since only one transfer can be in flight per device pair.</p>""",
                "method_html": """<p><strong>Planners and executors.</strong> DynaPipe splits work between CPU planners, which produce an execution plan for every training iteration ahead of time, and GPU executors, which fetch plans from a distributed instruction store (Redis) and run pipeline instructions (ForwardPass, BackwardPass, SendAct, RecvGrad and so on, each communication split into a Start and a Wait op). Planning for future iterations overlaps with the current iteration's computation and is parallelized over the many CPU cores of training nodes.</p>
<p><strong>Cost models.</strong> Forward and backward time and activation memory of one layer are profiled for micro-batch sizes and sequence lengths at power-of-two steps and interpolated. The models reach 4.28% (T5) and 11.23% (GPT) mean error for iteration time and under 6% for peak memory, enough to drive the planners.</p>
<p><strong>Micro-batch construction.</strong> Pipeline time is approximated as (c minus 1) times the longest micro-batch plus the sum of all micro-batches, for c stages. Samples are sorted by length (for T5, by input then target length, or by a TSP tour over the length pairs), and dynamic programming finds the partition into consecutive groups that minimizes the objective, considering only groups that fit the per-micro-batch memory limit. With data parallelism the resulting micro-batches are divided across replicas with Karmarkar-Karp partitioning to balance total time.</p>
<p><strong>Memory-aware adaptive schedule.</strong> Instead of 1F1B's fixed order, DynaPipe uses a cyclic schedule in which each device executes one ready forward and one ready backward per cycle, and the planner controls when micro-batches are injected at the first stage. Injecting more at the start raises the safety stock on every device, so later variation does not cause idling; delaying injection when a device's activation memory would exceed its limit bounds peak memory. Micro-batches are clustered by predicted time and the cluster order is permuted to find the best injection order.</p>
<p><strong>Communication planning.</strong> The planner simulates the schedule's timeline and, when a tensor is produced, pushes the matching send Start and receive Start into both stages' queues in the same order, placing Wait ops as late as possible. Consistent ordering on both sides makes the plan deadlock-free while maximizing the window for communication to overlap compute. Tensor shapes are precomputed so stages never exchange metadata at runtime.</p>""",
                "method_diagrams": [
                    {"title": "DynaPipe pipeline: planners feed executors", "ascii": """ CPU planners (per iteration, ahead of time)          GPU executors (stages)
 +-----------------------------------------+     +------------------------+
 | mini-batch -> sort by length            |     | fetch plan from Redis  |
 |  -> DP split into variable micro-batches|     | run instructions:      |
 |  -> adaptive schedule (inject/delay)    | --> |  Fwd(mb), Bwd(mb),     |
 |  -> send/recv order from simulated      |     |  SendAct/RecvGrad Start|
 |     timeline + tensor shapes            |     |  ... Wait as late as   |
 +-----------------------------------------+     |  possible              |
   cost models: time(mb size, seq len),           +------------------------+
                memory(mb size, seq len)
 1F1B:     stage2 |F0|B0|F1|B1|...   zero safety stock -> idles on variation
 adaptive: stage2 |F0|F1|B0|F2|B1|.. one ready op in stock, memory-capped"""},
                ],
                "results_html": """<p>Experiments use 4 Amazon EC2 p4d.24xlarge nodes, 32 A100-40GB GPUs with NVSwitch inside a node and 400 Gbps EFA between nodes. Models are GPT (3.35B to 29B parameters) and T5 (5.5B to 44B) on 4 to 32 GPUs, trained on a 100K-sample down-sample of the zero-shot FLANv2 mixture. The baseline is Megatron-LM with DeepSpeed (MLM+DS) using packing, with its own grid-searched 3D parallelism, micro-batch size and recomputation; DynaPipe reuses Megatron's data and tensor parallelism and replaces the pipeline modules. Throughput counts real tokens only.</p>
<p>As maximum sequence length grows from 512 to 8192 at a fixed 65536-token global batch, the packing baseline's throughput falls steeply while DynaPipe's degrades gently because it is governed by average rather than maximum length. The headline is <strong>up to 4.39x</strong> for T5 and <strong>3.25x</strong> for GPT. On T5 at 16 and 32 GPUs DynaPipe scales to longer sequences than the baselines at all, thanks to the memory-capped schedule.</p>
<p>Ablations show token-based micro-batching already beats packing and the DP split improves on it further; the adaptive schedule adds 10.1% and 7.4% over 1F1B at global batches of 16384 and 65536 tokens. Planning takes under 20 seconds per iteration for small batches, and the worst planning-to-iteration ratio of 12.9x means 13 CPU cores suffice to hide it completely; the authors used 64 cores per machine and saw no slowdown.</p>""",
                "results_chart": {"title": "Training throughput relative to packing (Megatron-LM + DeepSpeed), best case", "unit": "x", "note": "Abstract and Section 8.1 (Figure 13): up to 4.39x for T5 and 3.25x for GPT on FLANv2 across sequence-length settings.",
                                  "bars": [{"label": "MLM+DS packing", "value": 1.0}, {"label": "DynaPipe, GPT (best)", "value": 3.25}, {"label": "DynaPipe, T5 (best)", "value": 4.39}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Sequence-length variance is a scheduling problem, not just a padding problem: group similar lengths within a micro-batch and let micro-batches differ.</li>
<li>1F1B's zero safety stock makes it fragile under non-uniform micro-batches; a cyclic, injection-controlled schedule trades a little memory for robustness.</li>
<li>Any dynamic pipeline needs planned communication ordering; naive send-on-produce can deadlock NCCL.</li>
<li>Planning per iteration is affordable when it runs on CPUs ahead of time and overlaps with GPU work.</li>
<li>Limitation: the cost model ignores data-parallel all-reduce, gains shrink when micro-batches are already uniform, and padding-free attention kernels (FlashAttention varlen) were not benchmarked against; later multimodal pipelines (DIP) extended the idea.</li>
</ul>""",
            },
        },
        {
            "slug": "jit-checkpointing",
            "title": "Just-In-Time Checkpointing: Low Cost Error Recovery from Deep Learning Training Failures",
            "authors": "Tanmaey Gupta et al. (Microsoft Research India)",
            "url": "https://dblp.org/rec/conf/eurosys/GuptaKKVGKRS24.html",
            "pdf": None,
            "topics": ["checkpointing", "LLM training"],
            "problem": "Large training jobs run for weeks on many GPUs and fail often. Periodic checkpointing protects them but costs steady-state time to write large model states, and after a failure every GPU redoes all work since the last checkpoint, which for large models is minutes of lost compute multiplied by thousands of GPUs. Choosing the checkpoint interval is guesswork because failure rates vary widely.",
            "solution": "Checkpoint only when a failure happens. In synchronous data-parallel training the surviving replicas still hold a consistent copy of the model state for the current iteration, so when one GPU fails the healthy ones write a checkpoint just in time, and the job resumes after replaying a single minibatch iteration. The paper shows how to enable this in training code and how to do it transparently without user code changes.",
            "key_result": "Recovery cost drops from several minutes to a few seconds per GPU with nearly zero steady-state overhead, and the analysis shows less wasted GPU work than periodic checkpointing at large GPU counts (from the abstract).",
            "detail": {
                "problem_html": """<p>Training a large DNN or LLM is a long synchronous computation over many GPUs. Hardware or software failures interrupt it, and because the model state lives in GPU memory, a restart loses everything since the last saved checkpoint. Periodic checkpointing is the standard answer, but for large models each checkpoint is large, so saving it frequently adds visible steady-state overhead, and saving it rarely means that after a failure all GPUs redo a long stretch of work.</p>
<p>Both costs scale badly with job size. The wasted work after a failure is the lost interval multiplied by the number of GPUs, and the failure rate itself grows with the number of components, so large jobs fail more often and lose more each time. Operators are left tuning a checkpoint frequency against a failure rate that is unknown and highly variable.</p>
<p>The paper's observation is that periodic checkpointing saves state most of the time for nothing. What is needed is a way to capture state exactly when a failure occurs.</p>""",
                "method_html": """<p><strong>Just-in-time checkpoint.</strong> When a failure is detected, the training job takes a checkpoint at that moment instead of relying on an earlier periodic one. This works because of how synchronous data-parallel training is structured: model parameters and optimizer state change only during the update at the end of an iteration, and every data-parallel replica holds the same copy. A failure of one GPU or node therefore leaves other replicas with a consistent snapshot of the state at the start of the current iteration, which they can save.</p>
<p><strong>Single-iteration replay.</strong> Recovery restarts from that just-in-time checkpoint, so the only work the job has to redo is the minibatch iteration that was in progress when the failure struck. The abstract puts the resulting recovery cost at a few seconds per GPU rather than several minutes, with nearly zero overhead while the job is healthy, and it removes the need to pick a checkpoint interval.</p>
<p><strong>Two ways to enable it.</strong> The paper first describes how a training script can be written to support just-in-time checkpointing, and then designs mechanisms that provide it transparently, without changes to user code, so that existing training jobs on a cluster can benefit.</p>
<p><strong>Analysis and deployment.</strong> The authors model the GPU work wasted under just-in-time versus periodic checkpointing and show that for large numbers of GPUs the just-in-time approach wastes less, since it never pays steady-state checkpoint cost and replays only one iteration. Results come from an implementation in modern AI cluster infrastructure.</p>""",
                "method_diagrams": [
                    {"title": "Periodic versus just-in-time checkpointing on a failure", "ascii": """periodic:   ckpt ....... ckpt ....... X failure
            |<-- interval -->|        redo everything since last ckpt on
            steady-state write cost    ALL GPUs (minutes), interval = guess

just-in-time (synchronous data parallel, replicas hold identical state):
  GPU 0 (replica A) | iter i ... X failed
  GPU 1 (replica B) | iter i ... -> detect -> write JIT checkpoint of
  GPU 2 (replica C) | iter i ... ->           state at start of iter i
                                   restart -> replay iter i only (seconds)
            no checkpoint traffic while healthy"""},
                ],
                "results_html": """<p>The paper evaluates an implementation on a modern AI cluster infrastructure (details of the models and cluster are in the paper, which is not openly accessible; the abstract and the Microsoft Research page were the sources here). The headline, as stated in the abstract, is that error recovery cost falls from <strong>several minutes to a few seconds per GPU</strong>, with <strong>nearly zero steady-state overhead</strong> because no periodic checkpoints are written.</p>
<p>The analytical comparison shows that the GPU work wasted by just-in-time checkpointing is below that of periodic checkpointing once the GPU count is large, which is exactly the regime of LLM training where failures are frequent. The paper gives no single speedup figure in the abstract, so no bar chart is drawn.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>In synchronous data-parallel training the replicas are a free, always-current checkpoint; use them when a failure happens instead of writing state on a timer.</li>
<li>Recovery cost becomes one iteration of replay, independent of any checkpoint interval, and steady-state overhead disappears.</li>
<li>Transparent support matters for adoption: the paper designs mechanisms that need no user code change.</li>
<li>Limitation: the scheme relies on replicated state surviving the failure, so it does not cover failures that take out every replica of a shard at once, and the full paper is behind the ACM paywall (this summary is based on the abstract).</li>
<li>Later systems (ByteCheckpoint, FlashRecovery, PHOENIX, FFTrainer) cite it as the reference point for in-memory, failure-triggered checkpointing.</li>
</ul>""",
            },
        },
        {
            "slug": "schemoe",
            "title": "ScheMoE: An Extensible Mixture-of-Experts Distributed Training System with Tasks Scheduling",
            "authors": "Shaohuai Shi et al. (Harbin Institute of Technology Shenzhen, HKUST, Shenzhen Technology University, Huawei)",
            "url": "https://dblp.org/rec/conf/eurosys/ShiPWLRHYLC24.html",
            "pdf": None,
            "topics": ["MoE training", "collective communication"],
            "problem": "Sparsely activated MoE layers route each token to a few experts that may live on other GPUs, so every MoE layer does an all-to-all before and after expert computation. The routing is data dependent and the all-to-all is expensive, and existing systems such as Tutel and FasterMoE overlap communication with computation in fixed, hand-built ways, so MoE training scales poorly on GPU clusters.",
            "solution": "ScheMoE breaks MoE training into modular computation tasks (expert computation, optional data compression) and communication tasks (the all-to-all collective) and adds a generic scheduler that decides how to pipeline them optimally. It ships a new all-to-all collective that uses intra-node and inter-node bandwidth together, and lets users plug in custom all-to-all or compression implementations that automatically benefit from the scheduler.",
            "key_result": "On a 32-GPU cluster ScheMoE outperforms Tutel and FasterMoE by 9% to 30% (from the abstract).",
            "detail": {
                "problem_html": """<p>Mixture-of-experts layers let a model grow to trillions of parameters while each token only activates a few experts, so compute grows sub-linearly with size. The price is paid in communication: experts are spread over GPUs (expert parallelism), and in every MoE layer the tokens must be dispatched to the GPUs that hold their chosen experts and the results gathered back, two all-to-all operations per layer per step.</p>
<p>Two properties make this hard to hide. The routing is decided by a gate at run time, so the volume sent between each pair of GPUs changes from batch to batch. And all-to-all is bandwidth hungry, especially across nodes where the inter-node links are far slower than NVLink inside a node. Systems such as Tutel and FasterMoE pipeline the all-to-all against expert computation by splitting tokens into chunks, but their overlap strategy is fixed in code, tied to one all-to-all implementation, and does not adapt to the cluster or the model.</p>
<p>The result is low scaling efficiency: as the GPU count grows, the all-to-all share of step time grows with it, and the hand-tuned overlap leaves bandwidth and SMs idle.</p>""",
                "method_html": """<p><strong>Task modularization.</strong> ScheMoE represents one MoE layer's work as independent task types: computation tasks (expert feed-forward computation and, optionally, data compression of the dispatched tokens before transfer) and communication tasks (the all-to-all collective that moves tokens to and from experts). Making the boundaries explicit is what allows a scheduler to reason about them.</p>
<p><strong>Scheduling framework.</strong> On top of these tasks a generic scheduling framework decides how to split and order them so that communication and computation overlap as much as possible. The abstract describes the schedule as optimal for the modularized tasks, which means the framework chooses the pipelining rather than relying on a fixed chunking rule as in Tutel or FasterMoE, and it can take into account the actual cost of each task type on the cluster.</p>
<p><strong>Hierarchy-aware all-to-all.</strong> The system includes a new all-to-all collective designed to use intra-node (NVLink or PCIe) and inter-node bandwidth at the same time instead of letting the slow inter-node links dominate, which lowers the communication task time that the scheduler then overlaps.</p>
<p><strong>Extensibility.</strong> Because all-to-all and compression are plug-in task implementations, a user can add a custom collective or a compression method (for instance to shrink token payloads) and the same scheduling algorithm applies to it without changes. The system is positioned as a platform for MoE training research as much as a single optimization.</p>""",
                "method_diagrams": [
                    {"title": "One MoE layer step in ScheMoE", "ascii": """tokens on GPU g         tasks per MoE layer:
  | gate -> expert ids    C compress (optional), A all-to-all, E expert FFN
  v
split into chunks k=1..K; the scheduler pipelines them:
  comm stream : [A1 ][A2 ][A3 ]..........[A1'][A2'][A3']  dispatch / return
  comp stream :     [C1][E1 ][C2][E2 ][C3][E3 ]...
               overlap chosen by the scheduling algorithm, not fixed chunking
new all-to-all: intra-node (NVLink) and inter-node links used together
plug-ins: custom all-to-all or compression -> same schedule applies"""},
                ],
                "results_html": """<p>The abstract reports extensive experiments on a 32-GPU cluster against the two strongest open MoE training systems of the time, Microsoft's Tutel and FasterMoE. The full paper is behind the ACM paywall and no preprint exists, so model sizes, expert counts and the interconnect are not reproduced here.</p>
<p>The headline is that ScheMoE trains <strong>9% to 30% faster</strong> than Tutel and FasterMoE across the evaluated settings, with the gain coming from the combination of the better all-to-all and the scheduled overlap of communication with expert computation.</p>""",
                "results_chart": {"title": "Training speed relative to Tutel / FasterMoE (range stated in abstract)", "unit": "x", "note": "Abstract: ScheMoE outperforms Tutel and Faster-MoE by 9% to 30% on a 32-GPU cluster; the two ScheMoE bars show the low and high end of that range.",
                                  "bars": [{"label": "Tutel / FasterMoE", "value": 1.0}, {"label": "ScheMoE (low end, +9%)", "value": 1.09}, {"label": "ScheMoE (high end, +30%)", "value": 1.30}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>MoE training time is dominated by all-to-all; the win comes from treating communication and computation as schedulable tasks rather than hard-coding one overlap pattern.</li>
<li>A hierarchy-aware all-to-all that uses intra- and inter-node bandwidth together shortens the critical communication path before any overlap is applied.</li>
<li>Extensibility (plug-in collectives and compression) made ScheMoE a base for later MoE systems from the same group, such as FSMoE.</li>
<li>Limitation: gains of 9% to 30% are incremental, results are from a single 32-GPU cluster, and the paper itself is not openly available (this summary is based on the abstract).</li>
</ul>""",
            },
        },
        {
            "slug": "blox",
            "title": "Blox: A Modular Toolkit for Deep Learning Schedulers",
            "authors": "Saurabh Agarwal et al. (University of Wisconsin-Madison, Microsoft Research)",
            "url": "https://arxiv.org/abs/2312.12621",
            "pdf": "https://arxiv.org/pdf/2312.12621",
            "topics": ["GPU scheduling", "DNN training"],
            "problem": "Every research DL cluster scheduler (Tiresias, Optimus, Themis, Gavel, Pollux, Synergy) ships with its own stack, so policies cannot be compared on the same traces or loads, cannot be composed, and are rarely re-evaluated when models move from CNNs to Transformers or hardware changes. Operators cannot tell which innovation actually helps.",
            "solution": "Blox identifies seven abstractions shared by round-based DL schedulers (admission, cluster management, scheduling policy, placement, launch, preemption, metric collection) with fixed inputs and outputs over two shared data structures, and implements them so the same code runs in simulation and on a real cluster. Existing schedulers become a few hundred lines of policy code, and new ones are compositions.",
            "key_result": "Seven existing schedulers were reimplemented and their published results reproduced (Pollux within 2.4%); the simulator matches a 32-GPU AWS cluster run within about 6.1% average JCT, and composing admission control with LAS cut average JCT by up to 27.3% under bursty load (no single headline number in the abstract).",
            "detail": {
                "problem_html": """<p>Deep learning jobs are long-running, iterate over data, need iteration-granularity preemption and expose application-level metrics (loss, throughput) that general cluster schedulers like YARN or Kubernetes do not use. A long line of research schedulers has added policies for job completion time, fairness, utilization and elasticity, each as a separate system: Gavel is its own stack, HiveD targets Microsoft's PAI, Pollux targets Petuum's AdaptDL.</p>
<p>That fragmentation has consequences. Policies are evaluated on different traces at different loads, so nobody knows how Tiresias compares with Optimus at 8 jobs per hour on the Philly trace. Contributions that target different layers (admission, scheduling, placement) cannot be combined to see whether they add up. And heuristics tuned for one era, such as Tiresias's skew-based consolidation rule designed for P100 servers with 100 Gbps links, are not re-checked on V100 servers with 10 Gbps links or on Transformer models.</p>
<p>Load patterns also shift within a day, with bursts of short jobs during working hours and long jobs at night, which argues for switching policies at run time, something monolithic schedulers make hard.</p>""",
                "method_html": """<p><strong>Seven abstractions.</strong> Analyzing prior systems, the authors find that round-based DL schedulers share a pipeline: a job admission policy gates new arrivals, a scheduling policy ranks runnable jobs each round, a placement policy maps them to specific GPUs and decides which running jobs to suspend, launch and preemption mechanisms act on those decisions, cluster management tracks node churn, and metric collection aggregates cluster- and job-level statistics. Each has a defined input and output (for example the scheduler emits a priority list and the placement module turns it into allocations and preemptions).</p>
<p><strong>Shared state.</strong> All modules read and write two data structures: <code>ClusterState</code>, a data frame with one row per GPU (node, type, free memory, running jobs) plus per-node info, and <code>JobState</code>, a dictionary-like record of every active and finished job with its metrics. A scheduler is a short Python loop that calls the modules in order; a command-line flag switches the same loop between simulation and a real cluster, with only cluster management and launch replaced by skeletons in simulation.</p>
<p><strong>Runtime.</strong> The deployment stack is a <code>CentralScheduler</code>, a <code>WorkerManager</code> per node (launch, preemption, local metric store) and a <code>BloxClientLibrary</code> linked into training jobs, with gRPC between them. The client library wraps the data loader to check a lease every iteration and take a consistent checkpoint when preempted, and lets jobs push arbitrary metrics such as loss. Leases are renewed optimistically (revocation is pushed only when a job must be preempted), which the paper shows is over 50% faster than centralized lease checks and stays flat as GPUs scale; a two-phase exit protocol makes distributed jobs stop at the same iteration to avoid deadlock and inconsistent checkpoints.</p>
<p><strong>Composition and synthesis.</strong> New policies are new module instances: FIFO admission with a resource threshold in front of LAS scheduling, a loss-based termination rule (4 lines), a bandwidth-aware intra-node placement (14 lines). An automatic scheduler synthesizer runs simulations of all admission-times-scheduling combinations every ten rounds on the current cluster state and switches to whichever optimizes the operator's metric.</p>""",
                "method_diagrams": [
                    {"title": "Blox scheduling round", "ascii": """new jobs -> [Job Admission] -> [Job Scheduling] -> [Job Placement] --+
               policy            policy: priority    policy: GPUs,       |
                                 list                preemptions         v
   ClusterState (per GPU) <-- Cluster Mgmt  [Launch / Preempt] -> Worker
   JobState (per job) <-- Metric Collect <-- BloxClientLibrary   Manager
                                            (lease check per     per node
                                             iteration, push loss)
same loop runs in simulation (skeleton launch/cluster modules) or on GPUs"""},
                ],
                "results_html": """<p>Blox is about 8000 lines of Python. The authors implement FIFO, LAS, Tiresias, Optimus, Gavel, Pollux, Themis and Synergy; most need two or three modules and a few hundred lines (Tiresias 295, Optimus 246, Gavel 539, Themis 745), with Pollux and Synergy above 1100 because of custom trace parsing and an optimization-based placement. Fidelity is checked by reproducing published experiments: Pollux's scheduling-interval study matches the authors' code within 2.4%, Tiresias's JCT CDF matches its open-source simulator, and Synergy's Figure 9(b) is reproduced exactly. On a 32-GPU AWS cluster (8 p3.8xlarge), simulated and real JCT distributions differ by 1.7%, 5.8% and 2.2% at the 25th, 50th and 75th percentiles, about 6.1% per job on average.</p>
<p>The case studies on the Philly trace use a simulated 128-GPU cluster of 4-V100 servers. At loads above 7 jobs per hour Tiresias has worse average JCT than FIFO because frequent preemptions hurt long jobs, while Optimus trades responsiveness for JCT; Pollux's advantage disappears above about 20 jobs per hour as it shrinks jobs to single GPUs. Revisiting Tiresias's placement rule on V100 servers with 10 Gbps links, consolidating every job beats the skew heuristic above 4 jobs per hour, and a profile-driven placement (Tiresias+) widens its lead as more workloads become placement sensitive.</p>
<p>Composition experiments: FIFO admission with a 1.2x resource threshold in front of LAS improves average JCT by 15% at 8 jobs per hour and by 27.3% under injected bursts, at the cost of responsiveness; loss-based termination cuts average JCT about 44% in simulation; bandwidth-aware intra-node placement raises observed bandwidth 1.47x (58.7 to 86.5 Gbps). The automatic synthesizer tracks the best static policy on both normal and bursty traces.</p>""",
                "results_chart": {"title": "Lines of code to realize an existing scheduler in Blox", "unit": "lines", "note": "Table 3 of the paper: LAS 12, Optimus 246, Tiresias 295, Gavel 539, Themis 745, Pollux 1157 (Synergy, 1137, omitted to keep six bars).",
                                  "bars": [{"label": "LAS", "value": 12}, {"label": "Optimus", "value": 246}, {"label": "Tiresias", "value": 295}, {"label": "Gavel", "value": 539}, {"label": "Themis", "value": 745}, {"label": "Pollux", "value": 1157}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>DL schedulers differ in policy, not structure; fixing the module interfaces turns each research scheduler into a few hundred lines and makes fair comparison possible.</li>
<li>Re-evaluation changes conclusions: at high load FIFO can beat Tiresias on JCT, and a placement heuristic tuned for one hardware generation flips on the next.</li>
<li>Running the same code in simulation and on the cluster (about 6% JCT gap) is what makes the toolkit trustworthy for research.</li>
<li>Limitation: Blox covers centralized round-based schedulers only; churn-based or decentralized designs and inference schedulers are future work, and several case studies are simulation-only.</li>
<li>The toolkit is open source (msr-fiddle/blox) and later scheduling papers such as PAL used it as their evaluation harness.</li>
</ul>""",
            },
        },
        {
            "slug": "gmorph",
            "title": "GMorph: Accelerating Multi-DNN Inference via Model Fusion",
            "authors": "Qizheng Yang et al. (University of Massachusetts Amherst, Adobe Research)",
            "url": "https://par.nsf.gov/biblio/10534676",
            "pdf": "https://par.nsf.gov/servlets/purl/10534676",
            "topics": ["model serving", "ML compilers"],
            "problem": "Applications such as AR headsets or robots run several DNNs on the same camera frame (age, gender, emotion; objects and saliency), and cost grows linearly with the number of models. Multi-task learning avoids this by training one shared backbone from scratch, but needs a dataset labeled for every task, assumes a common architecture, and over- or under-shares features.",
            "solution": "GMorph fuses separately pre-trained, possibly heterogeneous DNNs into one multi-task model after the fact. It represents them as an abstract graph, applies mutation rules that make a block of one network reuse the input features of a block in another (only between blocks with similar input shapes), explores the space with simulated annealing seeded from promising candidates, and fine-tunes by distilling from the original models' outputs so no task labels are needed, with predictive filtering to skip hopeless candidates.",
            "key_result": "Reduces multi-DNN inference latency by 1.1x to 3x while meeting the target task accuracy and outperforms multi-task learning baselines (from the abstract); 1.11x to 2.23x with no accuracy drop and up to 3.06x on PyTorch and 3.25x on TensorRT with up to 2% drop (Section 6).",
            "detail": {
                "problem_html": """<p>Multi-DNN inference on one input stream is common: a lifelogging app runs an object detector and a saliency predictor, a vision-support app runs age, gender, ethnicity and emotion classifiers on face crops, a language app runs CoLA and SST-2 heads on sentences. Each task has its own pre-trained network, often with a different architecture or depth chosen for its own data, and total compute is the sum.</p>
<p>Multi-task learning (MTL) shares a backbone across tasks but requires every training example to carry labels for all tasks, which is rare since datasets are task specific. Manually designed sharing drops accuracy by over-sharing; automated MTL (TreeMTL) can only share the layers two architectures have in common, which for VGG-16 next to VGG-11 is a single convolution, and it cannot handle entirely different backbones.</p>
<p>Fusing pre-trained models is attractive but hard. A random study of 400 fused variants shows speedups of 1.1 to 1.4x with no accuracy loss are available, but a wrong sharing choice can cost more than 35% accuracy. The search space exceeds 350K variants for three VGG-16s, and each candidate must be fine-tuned to know its accuracy; even weight initialization changes the result by a few percent.</p>""",
                "method_html": """<p><strong>Abstract graph.</strong> The model parser turns the input DNNs (PyTorch checkpoints) into a tree whose root is the shared input tensor and whose nodes are operators or blocks (residual blocks, convolution blocks, transformer layers) tagged with task id, topological order, type, input shape and parameter count, plus a dictionary mapping each feature shape to the nodes that can consume it. Two nodes are input-shareable if their inputs agree in at least one dimension; sharing between dissimilar shapes is excluded because the empirical study shows it rarely recovers accuracy.</p>
<p><strong>Graph mutation.</strong> A mutation makes node m of a guest branch reuse the input tensor of node n in a host branch, deleting the guest nodes before m; a 1x1 convolution and interpolation (or token-length adjustment for transformers) rescale features when shapes differ in some dimension. Five mutation operations cover in-branch (removing layers within one task) and cross-branch cases; a mutation pass applies several to a base graph, and the model generator materializes the result as a PyTorch model initialized from the base graph's trained weights.</p>
<p><strong>Simulated-annealing sampling.</strong> Each iteration picks the base graph either from the elite list of candidates that met the accuracy target (probability p) or from the original graph, then mutates random shareable pairs. p grows with the number of elites and as the temperature cools, so early rounds explore diverse sharing patterns and later rounds exploit promising ones; mutating an elite also inherits its weights, which cuts fine-tuning time.</p>
<p><strong>Performance estimation and predictive filtering.</strong> Latency is measured on the target device, FLOPs are counted, and accuracy requires fine-tuning. Two filters cut that cost: a rule-based filter skips any candidate that shares more aggressively (by four capacity criteria) than one already shown to fail, and predictive early termination fits a convergence rate to four successive test accuracies, extrapolates the final accuracy, and stops fine-tuning if it will not reach the target.</p>
<p><strong>Distillation-based fine-tuning.</strong> Since tasks have separate datasets, the fused model is trained to reproduce the output features of the original task-specific models on representative unlabeled inputs (a weighted sum of per-task L1 losses), stopping as soon as the accuracy target is met.</p>""",
                "method_diagrams": [
                    {"title": "GMorph search loop", "ascii": """pre-trained DNNs (same input) --parse--> abstract graph + weights
                                          |
   +--------------------------------------v------------------------------+
   | Graph Mutator: pick base (elite w.p. p, else original),             |
   |   sample input-shareable node pairs, apply mutation ops             |
   |   host:  in -> n -> ...       guest: in -> [removed] -> m -> ...    |
   |                          \\__ m reuses n's input (rescale if needed) |
   +--------------------------------------|------------------------------+
                                          v
   Model Generator (init from base weights) -> Performance Estimation:
     latency on device, FLOPs, accuracy via distillation fine-tuning
     filters: rule-based (more aggressive than a known failure -> skip),
              predictive early termination (extrapolate learning curve)
   meets target? -> elites.add ; repeat N rounds -> best multi-task model"""},
                ],
                "results_html": """<p>Seven benchmarks of two or three DNNs each cover the three applications: VGG-13/16/11 face classifiers on UTKFace, FER2013 and Adience (B1 to B3), ResNet-34 with ResNet-18 or VGG-16 for object detection and saliency on VOC2007 and SOS (B4, B5), ViT-Large with ViT-Base (B6) and BERT-Large with BERT-Base on CoLA and SST-2 (B7). Everything runs on an NVIDIA Quadro RTX 8000, with 200 search iterations and accuracy-drop budgets of 0%, 1% and 2%. Baselines are the original separate models on PyTorch and TensorRT, an all-shared MTL model and TreeMTL.</p>
<p>With no accuracy drop GMorph cuts latency by <strong>1.11x to 2.23x</strong> across benchmarks; with up to 2% drop by up to <strong>3.06x</strong> on PyTorch (B1: 4.07 ms to 1.33 ms) and <strong>3.25x</strong> on TensorRT (B6: 23.21 ms to 7.14 ms), showing fusion is complementary to compiler optimizations. Against MTL within 1% accuracy drop, GMorph gives 1.38x to 1.91x on heterogeneous CNN pairs where TreeMTL manages 1.08x to 1.16x, and 1.69x to 2.48x on B5 to B7 where MTL finds nothing to share; on B2 TreeMTL over-shares and loses 2.79% accuracy.</p>
<p>The sampling policy converges to better models than random sampling under the same 200-iteration budget (random reaches 1.56x to 2.75x versus 3.06x). Predictive early termination saves 28% to 56% of search time, and adding rule-based filtering saves 68% to 90% (B1 from 29.1 to 3.0 hours at 0% drop), at the cost of occasionally filtering a good candidate.</p>""",
                "results_chart": {"title": "Latency speedup of the fused model over separate DNNs (PyTorch, accuracy drop under 2%)", "unit": "x", "note": "Table 3 of the paper: B1 3.06x, B6 2.88x, B4 2.36x, B7 1.89x, B2 1.5x (B3 1.59x and B5 2.21x omitted to keep the chart to five bars).",
                                  "bars": [{"label": "B2 (3x VGG-16)", "value": 1.5}, {"label": "B7 (BERT-L + BERT-B)", "value": 1.89}, {"label": "B4 (ResNet-34 + ResNet-18)", "value": 2.36}, {"label": "B6 (ViT-L + ViT-B)", "value": 2.88}, {"label": "B1 (3x VGG-13)", "value": 3.06}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Pre-trained task-specific models can be merged after training; sharing input features between blocks of similar shape is the rule that keeps accuracy.</li>
<li>Distillation from the original models' outputs replaces the multi-task labels that MTL needs, which is what makes fusion practical.</li>
<li>Search cost is the real obstacle: seeding from elites, rule-based pruning and learning-curve extrapolation together cut it by up to 90%.</li>
<li>Fusion composes with compilers: speedups hold on TensorRT.</li>
<li>Limitation: search still takes hours on a single GPU, it assumes all models consume the same input, and the user must supply an acceptable accuracy drop; the authors suggest parallel annealing to shorten search.</li>
</ul>""",
            },
        },
        {
            "slug": "cdmpp",
            "title": "CDMPP: A Device-Model Agnostic Framework for Latency Prediction of Tensor Programs",
            "authors": "Hanpeng Hu et al. (University of Hong Kong, ByteDance)",
            "url": "https://arxiv.org/abs/2311.09690",
            "pdf": "https://arxiv.org/pdf/2311.09690",
            "topics": ["ML compilers", "DNN training"],
            "problem": "Compilers, parallelism planners and buyers all need to know how long a tensor program takes on a device without running it, but profiling every program on every device is infeasible. Existing cost models predict relative speedups (AutoTVM, TLP), or whole-graph latency without per-operator numbers (NNLQP), or only GPUs (Habitat), and tree-structured AST features train slowly and generalize poorly across models and devices.",
            "solution": "CDMPP predicts absolute latency of TVM tensor programs across DNN models and devices with one Transformer-based model. It encodes each program as a compact AST (leaf computation vectors plus a pre-order positional encoding), trains with a scale-insensitive MSE-plus-MAPE loss on Box-Cox normalized latencies, regularizes with Central Moment Discrepancy to learn domain-invariant representations, and adapts to a new device by profiling only a KMeans-selected set of representative tasks.",
            "key_result": "14.03% prediction error for cross-model and 10.85% for cross-device tensor-program latency prediction, beating state-of-the-art baselines with an order of magnitude higher training throughput (from the abstract).",
            "detail": {
                "problem_html": """<p>DL compilers such as TVM lower each subgraph of a model into tens of thousands of candidate tensor programs and need a cost model to pick among them; automatic model-parallel planners need per-operator latency on each device of a heterogeneous cluster; and users deciding between a desktop GPU, a V100 or A100 cluster, CPUs and an inference accelerator like Habana HL-100 want to know performance before paying. All of these are the same question: the absolute latency of a tensor program on a device, for programs and devices not profiled before.</p>
<p>Prior predictors each cover part of it. AutoTVM and Ansor use XGBoost to rank candidates by relative throughput within one dataset; TLP predicts relative speedups from schedule primitives; such relative numbers cannot be summed into end-to-end time and must be recomputed when the dataset changes. NNLQP predicts whole-model latency with a GNN but not per-operator latency. Habitat scales operator time between GPUs with a roofline model and per-operator MLPs, which does not extend to new operator types or non-GPU devices.</p>
<p>Two technical obstacles remain. ASTs of tensor programs are irregular (node counts vary widely), so AST-based models like Tiramisu must batch only identical shapes and train slowly. And the distributions of programs shift across models (CNNs are convolution heavy, RNNs recurrent) and across devices in ways that peak FLOPS and bandwidth do not explain, while profiling a new device fully takes days to weeks on the Tenset-scale dataset of over 50 million samples.</p>""",
                "method_html": """<p><strong>Compact AST features.</strong> From the Tiramisu-style AST of a TVM IR program, CDMPP keeps only leaf nodes, each as a fixed-length computation vector that includes the computation and memory-access type plus the loop information above it (nesting depth, loop extents, whether vectorized, unrolled or parallelized). A pre-order traversal with a marker after each leaf yields an ordering vector; because the number of leaves varies much less than the number of AST nodes, the result is a short, regular sequence that batches well without padding.</p>
<p><strong>Positional encoding and predictor.</strong> The ordering vector drives a sinusoidal positional encoding so each leaf's location in the original tree is preserved. A Transformer encoder processes the sequence; a separate linear embedding layer per leaf count maps outputs to a fixed-length embedding without zero padding. Device-dependent features (clock, bandwidth, cores, peak FLOPS, cache sizes) go through an MLP and are concatenated before a regression decoder. Optuna tunes architecture and hyperparameters; the final model has 13.8M parameters.</p>
<p><strong>Training objective.</strong> Latencies span hundreds of microseconds to tens of milliseconds with a long tail, so targets are Box-Cox transformed, and the loss is MSE plus a scaled MAPE term: MSE alone regresses to the mean, MAPE alone under-predicts large values. The ablation shows the hybrid wins on both metrics.</p>
<p><strong>Cross-domain learning.</strong> Treating each model and device as a domain, fine-tuning adds a Central Moment Discrepancy penalty between latent representations of source and target domains, following a generalization bound that ties error gaps to representation distance. For a new device the target programs to profile are chosen by KMeans over device-independent features: one task per cluster, closest to the centroid, so around 50 tasks (about 100K programs) suffice, far fewer than the 500K TLP uses, and adaptation takes 10 to 20 minutes.</p>
<p><strong>End-to-end replayer.</strong> A model is lowered to a TIR data-flow graph, each node's latency is predicted (once per shared kernel), and a topological-order simulator with per-device queues produces iteration time, including device specifics such as HL-100's three GEMM cores running convolutions in parallel.</p>""",
                "method_diagrams": [
                    {"title": "CDMPP pipeline", "ascii": """TVM model --> TIR tensor programs --> Feature Extractor
                                      | compact AST: leaf computation vectors
                                      | + pre-order ordering vector (PE)
                                      | device features: clock, bw, cores
                                      v
  +--------------------------------------------------------------------+
  | Transformer encoder -> per-leaf-count linear -> z_x  \\              |
  | device MLP ------------------------------------> z_v -> decoder -> t|
  | loss: MSE + lambda*MAPE on Box-Cox(latency) + alpha*CMD(z_src,z_tgt)|
  +--------------------------------------------------------------------+
  new device: KMeans over task features -> ~50 tasks to profile -> tune
  replayer: TIR data-flow graph + predicted node times -> end-to-end time"""},
                ],
                "results_html": """<p>The dataset combines Tenset (120 models on T4, K80 and three CPUs) with the authors' own profiles on P100, V100, A100 and a Habana HL-100 inference accelerator, released as an expanded dataset. Cross-model tests hold out ResNet-50, MobileNet-V2 and BERT-tiny per device; cross-device tests pre-train on source devices and fine-tune with sampled programs from the target. Baselines are XGBoost and Tiramisu for cross-model, Habitat and TLP for cross-device; predictors train on V100s.</p>
<p>Pre-trained CDMPP keeps TIR-level error under 16% on most devices and below all baselines; its headline errors are <strong>14.03%</strong> cross-model and <strong>10.85%</strong> cross-device. End-to-end cross-model prediction averages 12.4% error against 63.8% for XGBoost and 293.6% for Tiramisu, and the replayer tracks HL-100 accurately. Cross-device end-to-end error is 15.72% versus 28.01% for Habitat, including GPU-to-CPU and GPU-to-accelerator transfers that Habitat cannot do.</p>
<p>Training throughput is 14241 samples per second versus 1870 for Tiramisu (XGBoost is faster still but far less accurate), so end-to-end training takes one to two hours on a V100 instead of nine. KMeans sampling beats random sampling at equal fine-tuning budget and plateaus at 50 tasks. Plugged into Ansor's auto-tuner for BERT-tiny on T4, CDMPP finds better schedules than the XGBoost cost model, with 2000 search rounds taking 1.5x to 2x as long because inference costs 8 ms versus 0.2 ms.</p>""",
                "results_chart": {"title": "End-to-end cross-model latency prediction error (lower is better)", "unit": "% error", "note": "Section 7.2, Figure 9: average end-to-end prediction error of 12.4% for CDMPP versus 63.8% for XGBoost and 293.6% for Tiramisu.",
                                  "bars": [{"label": "CDMPP", "value": 12.4}, {"label": "XGBoost", "value": 63.8}, {"label": "Tiramisu", "value": 293.6}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Absolute per-program latency across models and devices is learnable with one model if the features are regular (compact ASTs) and the loss respects the latency scale.</li>
<li>Domain-invariant representations (CMD regularization) plus clustering-based sampling make adapting to a new device a matter of minutes and about 100K profiled programs.</li>
<li>The bottom-up replayer turns per-program predictions into end-to-end numbers that relative-speedup models cannot give.</li>
<li>Limitation: an 8 ms inference per query slows auto-tuning search relative to XGBoost, and some targets (MobileNet-V2) remain hard when the distribution shift is too large for adaptation.</li>
<li>Later cross-hardware tuning work (TCL and others) builds on the expanded Tenset-style dataset released here.</li>
</ul>""",
            },
        },
    ],
}
