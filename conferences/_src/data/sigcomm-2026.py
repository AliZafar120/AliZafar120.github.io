CONF = {
    "conf": "sigcomm", "year": 2026, "name": "SIGCOMM 2026",
    "full_name": "ACM SIGCOMM 2026 Conference (40th edition)",
    "dates": "August 17 to 21, 2026, Denver, CO, USA",
    "url": "https://conferences.sigcomm.org/sigcomm/2026/program/papers/",
    "status": "held",
    "topics": ["collective communication", "MoE", "optical interconnects", "KV cache", "LLM training networks"],
    "summary_html": """<p>SIGCOMM 2026 organized AI networking into dedicated sessions: LLM Inference and Serving, Collective Communication Algorithms, In-Network Aggregation for ML, Scale-Up Fabrics, and an experience session on AI datacenter networks. About a quarter of the 110 accepted papers were about AI clusters. Compared with 2025 the center of gravity moved from training fabrics to two new pressures: MoE expert parallelism on scale-up superpods, and disaggregated inference where the KV cache is a network payload.</p>
<p>Standouts: Meta's <strong>Connecting 100K+ GPUs</strong> described the communication stack for a RoCE fabric spanning several buildings; <strong>OptCCL</strong> showed that optimal collective synthesis decouples into a spatial routing problem solvable at hundreds of GPUs; <strong>DualPath</strong> (DeepSeek) loaded KV cache through decode nodes' idle storage NICs; and <strong>UBEP</strong> and Alibaba's <strong>Balancing and Beyond</strong> rebuilt expert-parallel communication on Huawei CloudMatrix384 and in Alibaba's inference fleet. Optics continued with <strong>Opus</strong>, photonic rails reconfigured at parallelism boundaries, and multi-tenant training congestion was attacked by job migration in <strong>MonkeyTree</strong>.</p>
<p>We cover nine papers with <strong>Trivance</strong> (latency-optimal AllReduce) and <strong>PReCCL</strong> (straggler-resilient collectives). Many more are relevant, including Theseus, ZipCCL, DynamiQ, Harvest, EPIC in-network collectives, Odin (congestion control for all-to-all), KVServe, LEVELLER, GeoOrchestra and Pegasus. The best papers (a photonics language and a terabit TCP stack) were not ML specific.</p>""",
    "papers": [
        {
            "slug": "meta-100k-gpus",
            "title": "Connecting 100K+ GPUs: Building the Communication Stack for Large-Scale LLM Training",
            "authors": "Hongyi Zeng et al. (Meta, Harvard University)",
            "url": "http://minlanyu.seas.harvard.edu/writeup/sigcomm26.pdf",
            "pdf": "http://minlanyu.seas.harvard.edu/writeup/sigcomm26.pdf",
            "topics": ["LLM training networks", "collective communication", "RDMA"],
            "problem": "At 100K+ GPUs a single job spans several datacenter buildings, where RTTs are up to 30x those inside a rack, MoE all-to-all creates bursty hotspots, and failures are daily. Operations that used to be cheap break: NCCL initialization with global barriers and O(N^2) topology discovery can take minutes to hours per restart, and the library uses about 10 GB of HBM (12.5% of an H100).",
            "solution": "Meta's CCLX (NCCLX on NVIDIA) adds eager global communicator creation with sub-groups split from it, asynchronous bootstrapping and O(N) topology discovery; lazy channel and buffer allocation with a slab allocator; a custom transport, CTran, with Dynamic Queue Pair Load Balancing that segments zero-copy transfers and sizes outstanding data per path's bandwidth-delay product; and tooling for fault analysis, profiling and CPU emulation of the control plane.",
            "key_result": "Initialization is up to 11x faster, communication memory use is cut about 2x, and DQPLB reduces switch buffer build-up by an order of magnitude while keeping near-peak throughput (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>Meta's backend fabric grew from AI Zones (RTSW leaves, CTSW spines) to up to roughly 32K GPUs per building with ATSWs, and then across buildings to reach 100K+. Cross-building links have high bandwidth-delay products; latencies across separate buildings are 7x, 15x and 30x those of intra-rack traffic, which makes transport behavior vary across the fabric.</p>
<p>MoE models add irregular all-to-all bursts that create transient congestion. Zero-copy collectives, which reduce latency, post large unsegmented RDMA writes and remove the implicit flow control that copy-based communication's small buffers provided, so switch buffers fill.</p>
<p>Reliability dominates at this scale. To keep 90% effective training time, a job can afford only 144 minutes of downtime per day, so restart time matters: NCCL's lazy per-group initialization, global barriers and O(N^2) discovery exceed acceptable restart budgets at 100K ranks. Eager connection and buffer provisioning wastes HBM that the model needs, and finding the faulty machine among thousands of timed-out collectives is slow.</p>""",
                "method_html": """<p><strong>Scalable initialization.</strong> CCLX creates one global communicator over all ranks eagerly at start, and derives sub-groups by splitting it rather than bootstrapping each independently. Bootstrapping uses asynchronous I/O and topology discovery is O(N). Resources for specific algorithms and CTran peers are allocated lazily on first use.</p>
<p><strong>Lazy memory management.</strong> Channels are provisioned lazily (for example 12 of a 16-channel default), buffers are allocated on demand, and metadata comes from a slab allocator, removing over-provisioning that otherwise scales with the number of communicators and ranks.</p>
<p><strong>CTran and DQPLB.</strong> CTran is a host-driven custom transport used for operations NCCL lacks and for zero-copy collectives. Dynamic Queue Pair Load Balancing splits zero-copy transfers into segments spread over several data QPs, with a control QP for coordination, and limits segments in flight per connection according to the path: higher limits for cross-building or cross-zone BDP, lower within a zone. This restores flow control and spreads load across paths.</p>
<p><strong>Operational tooling.</strong> A Fault Analyzer collects per-rank collective state on timeout, checks argument consistency and whether kernels started, and builds a wait-for dependency graph across collectives to separate the root-cause machine from cascading stalls. PerfProfiler correlates algorithm and transport metrics to find slow ranks, timing individual RDMA operations. A distributed CPU emulation environment uses library interposition to test control-plane scalability at 100K ranks without GPUs.</p>""",
                "method_diagrams": [
                    {"title": "Fabric and stack layers", "ascii": """ building A                 building B            building C
 [AI Zone][AI Zone]..       [AI Zone]..           [AI Zone]..
   RTSW -> CTSW -> ATSW ====== cross-building links, RTT up to 30x ====
 -------------------------------------------------------------------
 PyTorch PGs  --split from-->  global communicator (eager, O(N) disc.)
 CCLX: lazy channels, on-demand buffers, slab metadata (HBM / 2)
 CTran: zero-copy + DQPLB  [ctrl QP][data QP0][data QP1]..[QPk]
        outstanding segments sized to path BDP (zone vs building)
 tools: Fault Analyzer (wait-for graph), PerfProfiler, CPU emulation"""},
                ],
                "results_html": """<p>All mechanisms are deployed in production and trained Meta's frontier LLMs on the 100K+ GPU cluster. Initialization with CCLX is up to 11x faster than baseline NCCL at scale (Figure 4). Communication memory overhead falls by nearly 2x across more than ten communicators.</p>
<p>DQPLB, together with network load-balancing improvements, reduces switch buffer build-up by an order of magnitude; measured buffer utilization drops by almost 90% at 32 GPUs and about 75% at 128 GPUs, while bus bandwidth stays near peak. Tuning segment size and QP count gave a 72% decrease in a buffer metric and 13% higher bus bandwidth for 8 MB messages. Case studies show the Fault Analyzer pinpointing faulty nodes among hundreds of timed-out collectives.</p>""",
                "results_chart": {"title": "Headline improvements of the CCLX stack", "unit": "x", "note": "Abstract: initialization up to 11x faster; GPU memory for communication cut by 2x (baseline NCCL = 1).",
                                  "bars": [{"label": "NCCL baseline", "value": 1.0}, {"label": "Init speedup", "value": 11.0}, {"label": "Memory reduction", "value": 2.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>At 100K GPUs, control-plane operations (init, memory, discovery) become the bottleneck that restarts expose.</li>
<li>Zero-copy needs explicit segmentation and BDP-aware in-flight limits; this replaces the implicit flow control of copy-based NCCL that Meta's 2024 paper relied on.</li>
<li>Operational tooling is part of the stack: localizing one bad node among 100K ranks is a dependency-graph problem.</li>
<li>Limitation: an experience paper with few controlled comparisons; numbers are mostly microbenchmarks.</li>
</ul>""",
            },
        },
        {
            "slug": "optccl",
            "title": "OptCCL: Scalable Synthesis of Optimal Collective Communication Algorithms",
            "authors": "Richard Shapley et al. (Cornell University)",
            "url": "https://www.cs.cornell.edu/~ragarwal/pubs/optccl.pdf",
            "pdf": "https://www.cs.cornell.edu/~ragarwal/pubs/optccl.pdf",
            "topics": ["collective communication"],
            "problem": "Existing collective synthesizers give up something: NCCL, TACCL, SyCCL and others are not optimal, SCCL and TE-CCL are optimal but do not scale (TE-CCL could not finish beyond 16 to 32 GPUs within three hours), and many cannot model hardware such as switch multicast or in-network reduction.",
            "solution": "OptCCL proves that for minimizing completion time the problem decouples: choosing the paths data takes (spatial) is the core problem, and scheduling chunks on each link given those paths is easy while preserving optimality. It formulates the spatial problem as a multi-commodity flow LP with one commodity per sender-destination pair, shows the relaxation is exact for a class of ideal topologies, strengthens it by duplicating vertices otherwise, and uses symmetry-based Dantzig-Wolfe decomposition to scale.",
            "key_result": "OptCCL synthesizes optimal algorithms for hundreds of GPUs in tens of minutes; on AllGather its algorithms are 1 to 5x, 1 to 1.6x and 1.2 to 18x faster than TE-CCL, SyCCL and TACCL, with 3 to 60x lower synthesis time than SyCCL and TACCL on large topologies (abstract and Figure 4).",
            "detail": {
                "problem_html": """<p>Optimal collective algorithms depend on host and network hardware, which keeps changing: more GPUs, jobs running several collectives concurrently and sharing links, NVLink domains, switches with or without multicast or reduction. Table 1 of the paper surveys prior synthesizers and finds none that is optimal, scalable and general at once.</p>
<p>Heuristic or decomposed approaches (TACCL, TACOS, SyCCL, Blink, ForestColl) lose optimality; exact MILPs (SCCL, TE-CCL) blow up with GPU count, chunks and time steps.</p>""",
                "method_html": """<p><strong>Spatial-temporal decoupling.</strong> The key theorem: when minimizing completion time, an optimal solution of the spatial subproblem (how much data flows on which paths between which GPUs) can be converted into an optimal end-to-end algorithm by a simple link-level schedule that always serves the chunks furthest behind the LP's routing. For large data relative to chunk size the result is within 1% of optimal completion time.</p>
<p><strong>Per-pair commodities.</strong> Rather than one commodity per sender with modified conservation (as TE-CCL), OptCCL treats each sender-destination pair as a commodity with standard flow conservation, and captures copying through usage variables on edges. This gives an LP (LP(9)) for the spatial problem.</p>
<p><strong>Exactness and strengthening.</strong> For ideal topologies, roughly those where paths between GPU pairs have at most four physical hops, as in NVLink hosts on a multi-rail network, LP-feasible solutions are also algorithm-feasible, so the LP is exact. Otherwise, when the LP optimistically merges flows that carry different data on an edge, OptCCL duplicates the offending vertex and re-solves; since each relaxation is a lower bound, the first algorithm-feasible solution is optimal. Components are modeled by whether they can store, copy or reduce, so hosts, memory and switches with or without in-network capabilities fit.</p>
<p><strong>Scaling.</strong> Variables grow as the cube of GPU count. OptCCL applies Dantzig-Wolfe decomposition with one subproblem per symmetry class of indistinguishable GPUs (Mirrored Dantzig-Wolfe), and generates one representative schedule per class.</p>""",
                "method_diagrams": [
                    {"title": "OptCCL solve loop", "ascii": """topology + collective(s) + component caps (store/copy/reduce)
   v
LP(9): spatial problem, commodity per (sender, destination) pair
   |   Mirrored Dantzig-Wolfe: one subproblem per symmetry class
   v
algorithm-feasible?  -- no --> duplicate vertex where LP merged
   | yes                       distinct data on one edge, re-solve
   v
temporal step: per link, serve chunks furthest behind LP routing
   v
optimal collective algorithm (lower bound met)"""},
                ],
                "results_html": """<p>OptCCL is compared with TE-CCL, SyCCL and TACCL on two topologies with multi-rail inter-host networks: A100 hosts with 8 GPUs and DOE hosts with 4 GPUs, for AllGather and All-to-All. Metrics are algorithmic bandwidth and synthesis time on a 32-core Xeon server, with a three-hour limit per run for baselines.</p>
<p>TE-CCL could not synthesize within three hours beyond 16 to 32 GPUs. For AllGather, OptCCL's algorithms deliver 1 to 5x, 1 to 1.6x and 1.2 to 18x better performance than TE-CCL, SyCCL and TACCL, with 3 to 60x lower synthesis time than SyCCL and TACCL on large topologies. For All-to-All, it is 1 to 1.3x better than TE-CCL and SyCCL with 2 to 500x lower synthesis time. It synthesizes optimal algorithms for hundreds of GPUs within tens of minutes, including for concurrent collectives.</p>""",
                "results_chart": {"title": "AllGather algorithmic bandwidth, OptCCL advantage (upper end of range)", "unit": "x", "note": "Figure 4: OptCCL is 1 to 5x, 1 to 1.6x and 1.2 to 18x better than TE-CCL, SyCCL and TACCL; bars show the upper end.",
                                  "bars": [{"label": "vs TE-CCL", "value": 5.0}, {"label": "vs SyCCL", "value": 1.6}, {"label": "vs TACCL", "value": 18.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Optimal collective synthesis is mainly a routing problem; scheduling follows from the routes.</li>
<li>Per-pair commodities let standard flow LPs model copying, closing the line of work that TE-CCL (2024) opened.</li>
<li>Symmetry is used for decomposition without giving up optimality, unlike SyCCL's heuristic sketch pruning.</li>
<li>Limitation: evaluated in simulation of synthesized algorithms on two topology families; runtime execution efficiency (ResCCL's concern) is a separate problem.</li>
</ul>""",
            },
        },
        {
            "slug": "trivance",
            "title": "Trivance: Latency-Optimal AllReduce by Shortcutting Multiport Networks",
            "authors": "Anton Juerss et al. (Weizenbaum Institut Berlin, Purdue University, TU Berlin)",
            "url": "https://arxiv.org/abs/2602.17254",
            "pdf": "https://arxiv.org/pdf/2602.17254",
            "topics": ["collective communication"],
            "problem": "Small and medium AllReduce in training and inference is latency bound: completion time is set by the number of steps and by how far data travels. Direct-connect topologies such as TPUv4 tori have limited bisection, so latency-optimal algorithms like Recursive Doubling and Swing need log2 n steps with long hops, and Bruck's algorithm congests links.",
            "solution": "Trivance uses both transmission ports of a bidirectional ring in every step to triple the communication distance in both directions at once, performing joint reductions so that AllReduce completes in log3 n steps while staying bandwidth-optimal, and extends the scheme to multidimensional tori.",
            "key_result": "Trivance finishes in log3 n steps, 50% fewer than Swing and Recursive Doubling, with three times less congestion than Bruck, and improves on state-of-the-art algorithms by 5 to 30% for AllReduce sizes up to 8 MiB in packet-level SST simulation (from the abstract).",
            "detail": {
                "problem_html": """<p>AllReduce time has a latency part (steps times per-step overhead and propagation) and a bandwidth part. For the message sizes common in tensor-parallel inference and many training collectives, the latency part dominates. Ring AllReduce is bandwidth-optimal but takes a linear number of steps.</p>
<p>Logarithmic algorithms reduce steps. Recursive Doubling and Swing take log2 n steps, but in a ring or torus their later steps exchange with far-away nodes, and distance costs both latency and, through shared links, bandwidth. Bruck's algorithm needs fewer steps but congests links. Direct-connect topologies like TPUv4's 3D torus are especially exposed because bisection bandwidth is limited.</p>""",
                "method_html": """<p><strong>Using both ports.</strong> In a bidirectional ring each node can send on its left and right port simultaneously. Trivance, in each step, sends to the node at distance d to the left and at distance d to the right, and the step after that triples d. After k steps a node has combined contributions from 3^k nodes, so log3 n steps suffice.</p>
<p><strong>Joint reductions.</strong> Data received from both sides is reduced together before forwarding, so each step forwards partial sums rather than separate pieces; this is what cuts the congestion relative to Bruck by a factor of three and keeps the total bytes sent bandwidth-optimal.</p>
<p><strong>Multidimensional tori.</strong> On a torus, Trivance runs per dimension, keeping the latency advantage, and for large messages it performs comparably to bandwidth-optimal algorithms.</p>""",
                "method_diagrams": [
                    {"title": "Distance tripling on a bidirectional ring (node 0's view)", "ascii": """ step 1: send to -1 and +1     -> 0 covers nodes [-1 .. +1]      (3)
 step 2: send to -3 and +3     -> 0 covers nodes [-4 .. +4]      (9)
 step 3: send to -9 and +9     -> 0 covers nodes [-13 .. +13]    (27)
   ... <---- left port ---- [0] ---- right port ----> ...
 steps = log3 n   vs  log2 n for Recursive Doubling / Swing
 joint reduce of left+right data before forwarding -> 1/3 Bruck's load"""},
                ],
                "results_html": """<p>Evaluation uses packet-level SST simulation on rings and tori, comparing with Swing, Recursive Doubling, Bruck and bandwidth-optimal algorithms.</p>
<p>Trivance improves on state-of-the-art approaches by 5 to 30% for AllReduce sizes up to 8 MiB, up to 32 MiB in high-bandwidth settings, and up to 128 MiB on 3D tori. Throughout the evaluation it remains the best-performing latency-optimal algorithm.</p>""",
                "results_chart": {"title": "Communication steps for n = 729 nodes", "unit": "steps", "note": "Abstract: Trivance completes in log3 n steps, versus log2 n for Swing and Recursive Doubling; values computed for n = 729 (ceil(log2 729) = 10, log3 729 = 6).",
                                  "bars": [{"label": "Recursive Doubling / Swing", "value": 10}, {"label": "Trivance", "value": 6}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Multiport hardware changes the step-count lower bound; algorithms designed for one port per step leave capacity unused.</li>
<li>Latency-optimal and bandwidth-efficient are not exclusive when reductions are combined across ports.</li>
<li>Limitation: results are simulated; real direct-connect systems add per-step software overheads.</li>
</ul>""",
            },
        },
        {
            "slug": "preccl",
            "title": "PReCCL: Performant and Resilient Collective Communication via Integrated Inband Telemetry and Workload Reallocation",
            "authors": "Zhiyong Chen et al. (Tsinghua University, Zhongguancun Laboratory, Alibaba Cloud)",
            "url": "https://everythinginsigcomm.group/t/preccl-performant-and-resilient-collective-communication-via-integrated-inband-telemetry-and-workload-reallocation/505",
            "pdf": None,
            "topics": ["collective communication", "training fault tolerance"],
            "problem": "Collective libraries split each collective task into sub-tasks mapped to virtual topologies (VTs), rings or trees of GPUs, to use links in parallel. In large clusters congestion and failures are unavoidable, and one straggling VT delays the whole collective; transport-layer fixes lack a cross-sub-task view and static CCL scheduling cannot adapt.",
            "solution": "PReCCL is a drop-in NCCL replacement that measures stall counts per VT inside the library and piggybacks this telemetry on existing collective traffic, then shifts work from straggling VTs to healthy ones. Reallocation happens only at collective-task boundaries through an epoch-based deterministic protocol, so all ranks agree on the split without races.",
            "key_result": "On a 32-GPU testbed collectives finish up to 2.1x sooner and whole training runs 1.21x sooner with PReCCL, and its overhead stays small once messages exceed a tuned size; it was also evaluated in large-scale simulation and on a 1,024-GPU production cluster (from the abstract).",
            "detail": {
                "problem_html": """<p>NCCL executes a collective task (CCT) such as AllReduce by decomposing it into sub-tasks, each on a VT: an ordered graph of GPUs such as a ring over a particular set of channels and NICs. Running many VTs in parallel maximizes link utilization, but the CCT completes only when the slowest VT does.</p>
<p>At scale, some path will be congested or a link will flap. Transport-level remedies (congestion control, load balancing) act per flow and cannot see that one VT lags its siblings. Static CCL scheduling splits work evenly among VTs regardless of their health. Hardware telemetry such as P4 INT needs switch support and still lacks the library's view of sub-tasks.</p>""",
                "method_html": """<p><strong>Software in-band telemetry.</strong> PReCCL instruments the library itself to count stalls per VT, which exposes congestion and faults on that VT's path regardless of the switch hardware. The metadata travels inside existing collective messages, so there is no extra probe traffic.</p>
<p><strong>Cross-VT workload reallocation.</strong> With per-VT visibility, PReCCL moves data from straggler VTs to healthy ones so that all VTs finish as close together as possible, converting network anomalies into observable VT-stall signals and acting on them.</p>
<p><strong>Epoch-based deterministic protocol.</strong> Changing the split mid-collective would risk ranks disagreeing on who sends what. PReCCL only applies new splits at CCT boundaries, using epochs so every rank deterministically computes the same allocation from the same telemetry.</p>""",
                "method_diagrams": [
                    {"title": "Per-VT telemetry and reallocation", "ascii": """CCT (AllReduce) split across virtual topologies:
  VT0 ring  |=========|            healthy
  VT1 ring  |=========|            healthy
  VT2 ring  |=================|    congested path -> stall count high
telemetry: stall counts piggybacked on collective messages
epoch e+1 (at CCT boundary, same on all ranks):
  VT0 |===========|  VT1 |===========|  VT2 |=====|   finish together"""},
                ],
                "results_html": """<p>PReCCL is implemented in NCCL and evaluated on a 32-GPU testbed, in large-scale simulation and on a 1,024-GPU production cluster. On the testbed under congestion and link faults, collectives complete up to 2.1x faster and training 1.21x faster, and the overhead is small for messages past a tuned size.</p>
<p>We could read only the abstract and a summary page, not the full paper, so detailed breakdowns are not reported here.</p>""",
                "results_chart": {"title": "PReCCL gains on the 32-GPU testbed", "unit": "x", "note": "Abstract: up to 2.1x collective task completion and 1.21x end-to-end training versus NCCL.",
                                  "bars": [{"label": "NCCL", "value": 1.0}, {"label": "Collective completion", "value": 2.1}, {"label": "End-to-end training", "value": 1.21}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The collective library is the right place to see stragglers, because it knows which sub-tasks belong together.</li>
<li>Rebalancing at task boundaries with a deterministic protocol avoids cross-rank consistency problems.</li>
<li>Complements Theseus (same session), which hot-swaps whole schedules rather than reweighting VTs.</li>
<li>Caveat: written from the abstract and summary; the ACM DL PDF was not accessible to us.</li>
</ul>""",
            },
        },
        {
            "slug": "dualpath",
            "title": "DualPath: Accelerating Agentic LLM Inference by Harvesting Disaggregated KV-Cache Storage I/O",
            "authors": "Yongtong Wu et al. (Peking University, Tsinghua University, DeepSeek-AI)",
            "url": "https://arxiv.org/abs/2602.21548",
            "pdf": "https://arxiv.org/pdf/2602.21548",
            "topics": ["KV cache", "LLM serving"],
            "problem": "Multi-turn agentic workloads reuse 95% or more of their context, so prefill-decode disaggregated serving spends its time loading KV cache from external storage. Only prefill engines load it, so their storage NICs saturate while decode engines' storage NICs sit idle, and throughput is capped by prefill-side storage bandwidth.",
            "solution": "Add a second path: KV cache can also be loaded from storage into a decode engine and then sent to the prefill engine over the compute network with RDMA. A NIC-centric traffic manager keeps this KV traffic from interfering with latency-critical model communication, and a global scheduler balances load across prefill and decode engines and their NICs.",
            "key_result": "On three models with production agentic workloads DualPath improves offline inference throughput by up to 1.87x and online serving throughput by 1.96x on average without violating SLOs (from the abstract).",
            "detail": {
                "problem_html": """<p>Agentic LLM use runs long loops: the model plans, calls tools, receives results and continues, so context accumulates and each turn's prompt is mostly previous context. In the authors' traces KV cache hit rates are typically at least 95%, so compute shrinks and KV I/O dominates.</p>
<p>In DeepSeek's PD-disaggregated design each GPU has a 400 Gbps compute NIC for the east-west fabric and each node a storage NIC up to 400 Gbps. Prefill engines load hit tokens' KV cache from distributed storage (3FS), prefill, then send KV to decode engines over RDMA; decode engines write new KV back. Storage NICs on prefill nodes saturate while those on decode nodes are mostly idle. Hardware trends make it worse: from Ampere to Blackwell, the I/O-to-compute ratio dropped 14.4x.</p>""",
                "method_html": """<p><strong>Dual-path loading.</strong> Besides storage-to-prefill, DualPath adds storage-to-decode: a decode engine reads hit KV cache through its own storage NIC into host DRAM, then transfers it to the prefill engine via RDMA over the compute network. By choosing per request which path to use, the system aggregates storage bandwidth of all nodes.</p>
<p><strong>Traffic isolation.</strong> The compute network also carries latency-critical collectives for model execution. DualPath uses a compute-NIC-centric approach with traffic classes so KV transfers do not interfere, and routes data paths to avoid congestion. Layerwise prefill avoids HBM bottlenecks.</p>
<p><strong>Global scheduler.</strong> The scheduler balances requests across prefill and decode engines considering GPU load and NIC load, with thresholds such as the tokens readable in a few seconds and a compute quota per engine.</p>""",
                "method_diagrams": [
                    {"title": "Two paths for KV cache into the prefill engine", "ascii": """            distributed KV storage (3FS)
              |                       |
   storage NIC (saturated)    storage NIC (idle before DualPath)
              v                       v
      +---------------+  RDMA  +---------------+
      | prefill engine|<=======| decode engine |  path 2: storage ->
      +---------------+ compute+---------------+  decode -> prefill
        path 1:            NIC       ^
        storage -> prefill           | KV of new tokens after prefill
 global scheduler: pick path, balance GPUs and both NIC types"""},
                ],
                "results_html": """<p>Evaluation uses DeepSeek-V3.2 660B (2 prefill and 4 decode nodes), a DeepSeek 27B model (1P1D) and Qwen 32B (1P2D) on DeepSeek's in-house inference system with 3FS storage, against a basic PD system without the second path, SGLang with Mooncake, and an Oracle with zero I/O cost.</p>
<p>Offline, DualPath improves job completion by up to 1.87x on DS 660B, approaching Oracle, and up to 1.78x on DS 27B, where limited 1P1D storage bandwidth leaves it 1.09 to 1.85x short of Oracle. Online, with SLOs of TTFT under 4 s and TPOT under 50 ms, it raises agent throughput by 1.96x on average while TTST and TPOT stay comparable.</p>""",
                "results_chart": {"title": "Offline throughput relative to the basic PD system", "unit": "x", "note": "Section 7: up to 1.87x on DeepSeek 660B and up to 1.78x on DeepSeek 27B.",
                                  "bars": [{"label": "Basic PD", "value": 1.0}, {"label": "DualPath, DS 27B", "value": 1.78}, {"label": "DualPath, DS 660B", "value": 1.87}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>With high cache hit rates, serving is storage-I/O bound, and every NIC in the cluster is a resource to schedule.</li>
<li>The fast compute fabric can relay storage data; isolating that traffic from collectives is the price.</li>
<li>Limitation: gains depend on hit rate and storage bandwidth per node; small deployments benefit less.</li>
</ul>""",
            },
        },
        {
            "slug": "alibaba-epic-moe",
            "title": "Balancing and Beyond: Communication-Centric Optimizations in Expert Parallelism",
            "authors": "Jiamin Cao et al. (Alibaba Cloud)",
            "url": "https://ennanzhai.github.io/pub/sigcomm26-acclep.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm26-acclep.pdf",
            "topics": ["MoE", "collective communication", "LLM serving"],
            "problem": "In production MoE inference with expert parallelism, gating sends far more tokens to hot experts (the busiest received 74x the layer average; imbalance ratios ranged 2.5 to 10.6), creating compute and communication stragglers. Periodic expert rebalancing (EPLB) goes stale within 200 steps and is topology-blind, and even balanced, DeepEP's dispatch and combine waste inter-host bandwidth and its two-batch overlap hurts GEMM efficiency.",
            "solution": "EPIC, Alibaba's EP inference system, first balances (performance-aware expert migration with topology-aware placement plus runtime expert activation at per-step timescale) and then optimizes communication beyond balance: topology-adaptive transport kernels with de-duplication of redundant inter-host transfers, and per-expert fine-grained overlap of computation and communication that does not shrink GEMMs.",
            "key_result": "Deployed across O(10K) GPUs serving Qwen3-Coder, DeepSeek-R1 and internal models, EPIC reduces communication time by up to 40% and per-token latency by up to 21%, with up to 27% higher tokens per second (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>Most of Alibaba's inference capacity serves MoE models with expert parallelism, from 8 GPUs in a node to multi-node deployments. Each layer dispatches tokens to their top-k experts' GPUs and combines results back. The production study shows large, shifting skew: in DeepSeek-R1 traces the busiest expert gets 74x the average, and per-layer imbalance ratios are between 2.5 and 10.6.</p>
<p>On 16 H20 GPUs with EP16, the hot GPU's dispatch plus combine path grows from 273.3 to 450.3 microseconds under real skew versus balanced routing, and cold GPUs idle at the combine barrier. EPLB reshuffles experts every few minutes from historical statistics; imbalance right after a rebalance is still 1.6 to 2.9x and the statistics go stale within 200 steps. EPLB also ignores topology, so it can place hot experts on GPUs that share a NIC.</p>
<p>DeepEP, the de facto EP library, uses NVLink within hosts and RDMA across, but sends duplicate copies of a token to multiple experts on the same remote host, creating fabric hot spots, and its two-batch overlap halves the batch per GEMM, reducing compute efficiency.</p>""",
                "method_html": """<p><strong>Imbalance mitigation.</strong> Performance-aware expert migration moves experts based on measured compute and communication cost and places them with topology awareness (spreading hot experts across NICs and hosts), using low-cost migration. Runtime expert activation adjusts at per-step granularity which replicas are active, covering the gaps between migrations.</p>
<p><strong>Topology-adaptive transport.</strong> Dispatch kernels adapt to the topology and remove redundant inter-host transmissions: a token destined for several experts on the same host crosses the network once and is fanned out locally.</p>
<p><strong>Fine-grained overlap.</strong> Instead of two-batch overlap, EPIC overlaps communication with computation per expert, starting each expert's GEMM as its tokens arrive, which hides communication without splitting batches.</p>
<p><strong>Policy selection.</strong> Which optimizations help depends on model, batch size and hardware, so EPIC selects the combination per deployment.</p>""",
                "method_diagrams": [
                    {"title": "EP dispatch/combine and where EPIC intervenes", "ascii": """ GPU0: attn+gate --dispatch--> experts on GPU0..GPUn --combine--> GPU0
 problem 1: hot expert  [E3 #######]  [E1 #]  [E2 ##]  -> stragglers
   fix: perf-aware migration + topology-aware placement (per minutes)
        runtime expert activation (per step)
 problem 2: token to E5 and E6 on host B sent twice across network
   fix: send once to host B, fan out over NVLink (de-redundancy)
 problem 3: two-batch overlap halves GEMM batch
   fix: per-expert overlap, start expert GEMM as its tokens land"""},
                ],
                "results_html": """<p>EPIC has been deployed at scale across O(10K) GPUs in Alibaba's online inference service, serving open-source models (Qwen3-Coder, DeepSeek-R1) and internal models on hardware including H20.</p>
<p>In production it reduces communication time by up to 40% and per-token latency (TPOT) by up to 21%, and increases tokens per second by up to 27%, while maintaining service stability.</p>""",
                "results_chart": {"title": "Production improvements of EPIC (maximum)", "unit": "%", "note": "Abstract and introduction: up to 40% lower communication time, 21% lower TPOT, 27% higher TPS.",
                                  "bars": [{"label": "Communication time reduction", "value": 40.0}, {"label": "TPOT reduction", "value": 21.0}, {"label": "TPS increase", "value": 27.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>EP performance is limited first by imbalance; communication optimizations only pay after balance.</li>
<li>Rebalancing must be topology-aware and fast; periodic historical rebalancing goes stale in seconds.</li>
<li>Overlap should not reduce GEMM efficiency; per-expert overlap beats batch splitting.</li>
<li>Note: EPIC here is distinct from the EPIC in-network collectives paper in the same conference.</li>
</ul>""",
            },
        },
        {
            "slug": "ubep",
            "title": "UBEP: Re-architecting Expert Parallelism Communication Library for Production Superpods",
            "authors": "Yipeng Liu et al. (Nanjing University, Huawei)",
            "url": "https://arxiv.org/abs/2607.06202",
            "pdf": "https://arxiv.org/pdf/2607.06202",
            "topics": ["MoE", "collective communication"],
            "problem": "On superpods such as NVL72/576 and Huawei CloudMatrix384, MoE all-to-all runs over a unified-bus memory fabric, but EP libraries built for scale-out clusters use bulk-synchronous phases separated by global barriers, pay synchronization costs that do not shrink with faster links, and schedule irregular token traffic without regard to distance across switch tiers, leaving bandwidth idle.",
            "solution": "UBEP replaces the BSP model with dependency-driven execution that splits all-to-all into fine-grained tasks triggered by data availability, embeds synchronization flags in data payloads through the fabric's 512-byte atomic writes (Data-as-Flag), and uses a hierarchical token-level scheduler that maps tokens to cores by load and by physical distance (intra-NPU, one hop, two hops).",
            "key_result": "On up to 256 NPU dies of a production CloudMatrix384 superpod, UBEP reduces all-to-all latency by up to 52.4% versus the baseline CANN EP library and MoE inference TPOT by up to 11.1% for DeepSeek-R1-scale models (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>Superpods connect hundreds of accelerators through scale-up fabrics (NVLink, Huawei's Unified Bus) that expose a global address space with high bandwidth and low latency. CloudMatrix384 removes redundant network layers so NPUs access each other's HBM through one or two switch tiers.</p>
<p>EP libraries such as DeepEP and UCCL-EP were designed for hybrid clusters with NICs and follow a bulk synchronous parallel (BSP) pattern: metadata exchange, transmission, global synchronization, offset calculation and reordering, separated by barriers. On a low-latency superpod this stop-and-wait serialization dominates. Synchronization primitives (flags, barriers) become a relatively larger tax as bandwidth grows. And token scheduling ignores that intra-NPU, one-hop and two-hop accesses have very different latencies (Table 2), creating stragglers.</p>""",
                "method_html": """<p><strong>Dependency-driven execution.</strong> The monolithic all-to-all is decomposed into fine-grained tasks (metadata exchange, token dispatch, reordering) that run as soon as their inputs are available, so phases overlap instead of waiting on global barriers.</p>
<p><strong>Data-as-Flag.</strong> The UB fabric guarantees atomicity of 512-byte writes and orders subsequent reads. UBEP embeds a synchronization signal in each data payload, so the arrival of the data is itself the signal, removing separate flag writes and polling.</p>
<p><strong>Hierarchical token-level scheduler.</strong> Tokens are assigned to AI vector cores considering both load and fabric distance across switch tiers, minimizing stragglers and tail latency.</p>
<p>UBEP is implemented on Huawei's CANN stack.</p>""",
                "method_diagrams": [
                    {"title": "BSP all-to-all versus UBEP", "ascii": """BSP (CANN EP / DeepEP style):
  [meta xchg] |barrier| [send tokens] |barrier| [offsets] |barrier| [reorder]
UBEP (dependency-driven, Data-as-Flag):
  meta ===>
     send =====>          each task fires when its data lands;
        reorder ====>     flag bit rides in the 512B atomic write
scheduler: token -> core by load and distance (intra-NPU | 1 hop | 2 hop)"""},
                ],
                "results_html": """<p>UBEP is evaluated on up to 256 NPU dies allocated from a production CloudMatrix384 superpod against the baseline CANN EP library, Huawei's existing EP library on the CANN stack.</p>
<p>It reduces all-to-all latency by up to 52.4%, which translates into an 11.1% improvement in end-to-end TPOT for models at the scale of DeepSeek-R1.</p>""",
                "results_chart": {"title": "UBEP improvement over CANN EP", "unit": "%", "note": "Abstract: up to 52.4% lower all-to-all latency and up to 11.1% lower TPOT.",
                                  "bars": [{"label": "All-to-all latency reduction", "value": 52.4}, {"label": "TPOT reduction", "value": 11.1}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>On memory-semantic scale-up fabrics, software synchronization, not bandwidth, limits EP communication.</li>
<li>Hardware atomicity lets data double as the completion signal.</li>
<li>Distance-aware scheduling matters even inside one superpod.</li>
<li>Limitation: tied to Ascend NPUs and the UB fabric; portability to NVL72 is argued, not shown.</li>
</ul>""",
            },
        },
        {
            "slug": "opus-photonic-rails",
            "title": "Opus: Photonic Rail-Optimized Fabric in ML Datacenters",
            "authors": "Eric Ding et al. (Cornell University, University of Michigan)",
            "url": "https://arxiv.org/abs/2602.12521",
            "pdf": "https://arxiv.org/pdf/2602.12521",
            "topics": ["optical interconnects", "LLM training networks"],
            "problem": "Rail-optimized fabrics are the standard scale-out network for ML training, but each rail needs high-radix electrical switches with optical-electrical conversions that consume substantial power and cost. Optical circuit switches use orders of magnitude less power but only provide one-to-one circuits, while hybrid parallelism needs each GPU to talk to several neighbors per iteration.",
            "solution": "Keep the rail abstraction but realize each rail with an OCS, and reconfigure it inside a job at parallelism phase boundaries: the communication phases of DP, PP, CP and EP within an iteration do not overlap, so one set of physical ports can be time-multiplexed across circuit configurations tailored to each phase. The Opus control plane orchestrates these reconfigurations safely and provisions circuits ahead to hide latency in idle windows.",
            "key_result": "On a physical OCS testbed, the Perlmutter supercomputer and simulation up to 2,048 GPUs, photonic rails cut network power more than 23x and cost about 4x (up to 4.27x) with under 6.7% iteration-time overhead at OCS reconfiguration latencies of 100 ms or less (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>A rail-optimized fabric connects the GPUs with the same local index across scale-up domains to a rail switch, giving each parallelism's scale-out traffic a dedicated, congestion-free path. Every GPU's fiber terminates in electrical switch ASICs with transceiver conversions, whose power grows with GPU count and link speed.</p>
<p>Replacing rail switches with OCSes removes ASICs and conversions from the datapath while keeping the cabling and GPU-to-rail mapping. But an OCS provides only a matching between ports. With 3D parallelism each GPU needs two ring neighbors in each of several dimensions, a degree of six, while a GPU may have one to four NIC ports to the rail. A static circuit configuration forces parallelisms to share few links or relay through intermediate GPUs, and adding another scale-out dimension like CP becomes impossible.</p>""",
                "method_html": """<p><strong>Parallelism-driven rail reconfiguration.</strong> Within a training iteration, parallelisms communicate in a strict, known order dictated by data dependencies (for example PP sends between microbatches, DP gradient sync after backward). Opus reconfigures the rail OCS at these phase boundaries so that, during each phase, the GPU's ports form the circuits that phase needs. A single set of ports is time-multiplexed across parallelisms.</p>
<p><strong>Control plane.</strong> Opus tracks the job's communication phases, decides the circuit configuration for each, and reconfigures the OCS. It makes reconfiguration safe, ensuring circuits are in place before traffic is sent and no traffic is in flight during switching, and provisions circuits early to hide reconfiguration latency within natural idle windows between phases.</p>
<p><strong>Hardware.</strong> Mature MEMS-based OCSes with millisecond reconfiguration already meet the requirements; the control plane remains electrical, and scale-up traffic continues over NVLink.</p>""",
                "method_diagrams": [
                    {"title": "Electrical rail versus photonic rail time-multiplexed by phase", "ascii": """ electrical rail k: packet switch, GPU_k of every node <-> any other
 photonic rail k:   OCS, one circuit per port at a time
 iteration timeline (one GPU, 2 rail ports):
   phase:   [ PP fwd ]  [ PP bwd ]  [ DP AllReduce ]  [ EP A2A ]
   circuit: prev/next   prev/next   ring neighbors     peer set
            ^ reconfigure at boundary, pre-provision in idle gap
 Opus control plane: phase detection -> circuit plan -> OCS program"""},
                ],
                "results_html": """<p>Opus is evaluated on a physical OCS hardware testbed, by emulation on the Perlmutter supercomputer with up to 64 GPUs, and in simulation up to 2,048 GPUs, against electrical rail-optimized fabrics.</p>
<p>At production-relevant OCS reconfiguration latencies of 100 ms or less, iteration time increases by less than 6.7%, while networking infrastructure cost drops by up to 4.27x and network power consumption by more than 23x.</p>""",
                "results_chart": {"title": "Photonic rails versus electrical rails", "unit": "x", "note": "Introduction: up to 4.27x lower network cost and over 23x lower network power; iteration-time overhead under 6.7%.",
                                  "bars": [{"label": "Electrical rails", "value": 1.0}, {"label": "Cost reduction", "value": 4.27}, {"label": "Power reduction", "value": 23.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The sequencing of parallelism phases is a schedule the network can exploit, turning a low-degree circuit fabric into the illusion of full rail connectivity.</li>
<li>Network power is becoming an operational limit, not just a cost line.</li>
<li>Limitation: EP's data-dependent all-to-all and multi-job sharing of a rail are harder than the structured phases evaluated.</li>
</ul>""",
            },
        },
        {
            "slug": "monkeytree",
            "title": "MonkeyTree: Near-Minimal Congestion for Multi-tenant Training via Migration",
            "authors": "Anton A. Zabreyko et al. (MIT)",
            "url": "https://arxiv.org/abs/2602.08296",
            "pdf": "https://arxiv.org/pdf/2602.08296",
            "topics": ["GPU scheduling", "LLM training networks"],
            "problem": "In shared, oversubscribed GPU clusters, jobs fragmented across racks push more traffic through ToR uplinks than they can carry, degrading throughput for over a third of jobs. Routing and flow scheduling (such as Crux) cannot fix congestion when demand exceeds capacity, and full-bisection fabrics with packet spraying are expensive.",
            "solution": "Remove the cause instead: migrate workers so jobs are less fragmented. Ring collectives create exactly one cross-rack flow per rack a job spans, so a ToR is congestion-free if it hosts few fragmented jobs. MonkeyTree solves an integer program for the fewest migrations that bound fragments per ToR (any placement can be reduced to at most two), and migrates via in-memory checkpoint and restore over RDMA.",
            "key_result": "On a simulated 1,024-GPU cluster with 4:1 oversubscription MonkeyTree improves average job completion time by 14% over the next best baseline, keeps p99 JCT within 5% of ideal at 16:1 with 2,048 GPUs, and migrates a worker with 9.02 s of system overhead (from the abstract).",
            "detail": {
                "problem_html": """<p>Operators co-locate training jobs on oversubscribed networks to save cost. When a job's workers span several racks, its traffic crosses ToR-to-spine links; when too many fragmented jobs share a rack, uplink demand exceeds capacity. Even with a locality-aware scheduler, up to 93% of ToRs carry more uplink demand than capacity in the paper's study, since optimal placement is NP-hard and online arrivals rule out optimality. With Crux as an example network-layer scheme, the authors still observe a 26% average slowdown under oversubscription.</p>
<p>Migration-based defragmentation was impractical for CPU workloads: diverse traffic makes good placements rare and reaching them needs many migrations (11 in the paper's example, with congestion remaining). The question is whether GPU training is different.</p>""",
                "method_html": """<p><strong>Why migration is tractable here.</strong> Ring collectives, bandwidth-optimal and the sparsest pattern, put exactly one flow per ToR per fragmented job. If each ToR has at most as many fragmented jobs as its uplink capacity allows, the cluster is congestion-free. Worker order and placement within racks do not matter, so many valid configurations exist and are reachable with few migrations; once reached, new arrivals disturb only a few racks, so low fragmentation is self-reinforcing.</p>
<p><strong>Migration solver.</strong> When a ToR's fragmentation exceeds the bound, an ILP finds a new placement that satisfies per-rack fragmentation bounds while minimizing worker movements. The paper proves a tight bound: no matter how jobs are initially scattered, migrations can always leave each ToR with no more than two job fragments spanning racks. The formulation extends to hybrid parallelism with multiple rings per server. Solve time averages 0.89 s in practice.</p>
<p><strong>Migration mechanism.</strong> Daemons on each server checkpoint worker state in memory using PyTorch Distributed Checkpointing and restore it on the destination over RDMA.</p>""",
                "method_diagrams": [
                    {"title": "Fragmentation and uplink demand", "ascii": """ ToR uplink capacity = 2 units; each fragmented ring job = 1 unit/ToR
 before:  rack1 [A A B C]  rack2 [A B C D]  rack3 [B C D D]
          rack2 hosts fragments of A,B,C,D -> demand 4 > 2 (congested)
 ILP: min #moves s.t. fragments per ToR <= bound (always <= 2 possible)
 after:   rack1 [A A A C]  rack2 [B B B C]  rack3 [C D D D]
          each ToR <= 2 fragmented jobs -> congestion-free
 migrate: in-memory checkpoint -> RDMA -> restore (9.02 s/worker)"""},
                ],
                "results_html": """<p>A Rust simulator models clusters of up to 2,048 H200 GPUs on a 400 Gbps network with variants of GPT-3, GPT-OSS and other models; a five-node A100 testbed with 100 Gbps RDMA NICs validates migration.</p>
<p>On 1,024 GPUs with 4:1 oversubscription, average JCT improves 14% over the next best baseline. At 16:1 oversubscription with 2,048 GPUs, p99 JCT stays within 5% of ideal. Migration takes 9.02 s of system overhead from start to resumed training, and typically fewer than two migrations are needed per event.</p>""",
                "results_chart": None,
                "results_ascii": """p99 job-completion slowdown vs ideal, 2,048 GPUs, 16:1 oversubscription
 MonkeyTree   |#      <= 5%
 (baselines are worse; exact values per baseline are in Section 6.3)""",
                "takeaways_html": """<ul>
<li>When traffic exceeds capacity, scheduling flows cannot help; reducing traffic entering the core can.</li>
<li>The regularity of ring collectives makes congestion-free placements abundant and cheap to reach.</li>
<li>Existing checkpointing infrastructure makes migration cheap enough to use routinely.</li>
<li>Limitation: assumes ring-based collectives; all-to-all heavy MoE jobs do not fit the one-flow-per-ToR model.</li>
</ul>""",
            },
        },
    ],
}
