CONF = {
    "conf": "sigcomm", "year": 2025, "name": "SIGCOMM 2025",
    "full_name": "ACM SIGCOMM 2025 Conference (39th edition)",
    "dates": "September 8 to 11, 2025, Coimbra, Portugal",
    "url": "https://conferences.sigcomm.org/sigcomm/2025/program/papers-info/",
    "status": "held",
    "topics": ["optical interconnects", "collective communication", "RDMA", "MoE", "training fault tolerance"],
    "summary_html": """<p>By 2025 networking for AI had spread across most of the SIGCOMM program: roughly half of the 74 full papers touched AI clusters, RDMA or LLM workloads. What changed from 2024 is the layer of the stack under attack. Instead of whole-fabric redesigns, papers went after the scale-up domain with optics (<strong>InfiniteHBD</strong> put an optical circuit switch inside every transceiver; <strong>MixNet</strong> reconfigured OCS regions during MoE training), the RDMA NIC itself (<strong>Alibaba Stellar</strong> dropped SR-IOV and sprayed packets over 128 paths; <strong>DCP</strong>, a best student paper honorable mention, rebuilt RDMA loss recovery for lossy fabrics), and the execution engine of collective libraries (<strong>SyCCL</strong> used symmetry to make schedule synthesis scale; <strong>ResCCL</strong> rescheduled NCCL's thread blocks).</p>
<p>MoE and long context drove the workload papers: <strong>MegaScale-Infer</strong> split attention and expert layers onto separate GPU pools with an M2N communication library, and <strong>ByteScale</strong> replaced static data/context-parallel meshes with a dynamic one for 2M-token training. Operations got a dedicated paper in <strong>SkeletonHunter</strong>, which localizes container network failures in training clusters from the traffic skeleton of collectives. We cover these nine; other relevant papers include Astral and ZCube (topologies), SGLB (load balancing), DistTrain, HACK (KV compression) and the Coflow Scheduling for LLM Training short paper. The best paper award went to Mosaic, a MicroLED optical link, not covered here because it is not ML specific.</p>""",
    "papers": [
        {
            "slug": "mixnet",
            "title": "MixNet: A Runtime Reconfigurable Optical-Electrical Fabric for Distributed Mixture-of-Experts Training",
            "authors": "Xudong Liao et al. (HKUST, USTC, MIT, Peking University, Meta, EmbedWay, Xiamen University)",
            "url": "https://arxiv.org/abs/2501.03905",
            "pdf": "https://arxiv.org/pdf/2501.03905",
            "topics": ["optical interconnects", "MoE"],
            "problem": "MoE expert-parallel all-to-all traffic depends on the gate's per-token routing and changes from layer to layer and iteration to iteration, while GPU interconnects are static. Non-blocking fat-trees or rail-optimized fabrics provision for the worst case at high cost, and prior optical designs reconfigure once per job, which cannot follow MoE dynamics; fast OCSes exist but have only a few hundred ports.",
            "solution": "A production measurement shows MoE all-to-all has strong locality within groups of servers, so MixNet adds regional optical circuit switches: each server splits its NICs between the electrical packet fabric and a millisecond-scale OCS shared by a region of servers. A controller predicts each region's expert traffic, computes a topology, and reconfigures the OCS during the attention computation that precedes each all-to-all, while a custom collective runtime routes expert traffic over OCS and EPS together.",
            "key_result": "On a 32-A100 prototype and in packet-level simulation MixNet trains as fast as a non-blocking fat-tree while improving networking cost-efficiency by 1.2x to 1.5x at 100 Gbps and 1.9x to 2.3x at 400 Gbps (from the abstract).",
            "detail": {
                "problem_html": """<p>In expert parallelism each GPU holds some experts, and in every MoE layer tokens are dispatched to their chosen experts and combined back with two all-to-alls. The traffic matrix is set by the gate, so it is not known before training and shifts across layers and iterations. Dense parallelisms (TP, DP, PP) have fixed patterns and need at most a one-shot topology choice; EP does not.</p>
<p>Electrical fabrics handle this by brute force: a non-blocking fat-tree or rail-optimized network supports any traffic matrix, at high switch and transceiver cost that grows with link speed. Earlier optical proposals (TopoOpt-style) configure the OCS topology once for a job's stable spatial pattern. Commodity OCS technologies trade reconfiguration speed against port count (Table 2 of the paper): microsecond-scale silicon photonics and PLZT have few ports, while large MEMS switches take tens of milliseconds, so a single global OCS can neither scale to tens of thousands of GPUs nor reconfigure in time.</p>
<p>The measurement study supplies the way out: in production MoE training the all-to-all traffic is highly local, concentrated among GPUs of a few servers, because only expert layers communicate across servers and experts within a group exchange most tokens. Global reconfiguration is therefore unnecessary.</p>""",
                "method_html": """<p><strong>Regionally reconfigurable high-bandwidth domain.</strong> Servers are grouped into regions. Each server keeps some NICs on the existing electrical packet-switched (EPS) fabric and connects the others (two to six of its eight) to a regional OCS. Since millisecond OCSes support up to about 500 ports, a region spans roughly 80 to 250 servers. The OCS is sliced so each slice forms the regional topology among its servers.</p>
<p><strong>When to reconfigure.</strong> An OCS carries no packets while reconfiguring, so the change must finish before the all-to-all starts. MixNet triggers reconfiguration at the start of the attention computation of each layer; the attention time is larger than the millisecond reconfiguration latency, so the cost is hidden.</p>
<p><strong>How to reconfigure.</strong> A runtime monitor tracks regional expert-traffic demand; a topology algorithm turns the predicted demand matrix into circuit assignments for each regional OCS; and the controller programs the switch. Dense-parallel traffic stays on the EPS fabric, which also carries whatever expert traffic the circuits cannot.</p>
<p><strong>Collective runtime.</strong> A customized communication library splits each EP all-to-all between circuits and the packet fabric according to the installed topology, so the application keeps a normal all-to-all interface.</p>""",
                "method_diagrams": [
                    {"title": "MixNet fabric: EPS for everything, regional OCS for expert traffic", "ascii": """            electrical packet fabric (fat-tree / rail, all traffic)
         +-------------------------------------------------------+
           |      |      |      |               |      |      |
       +-[NIC]--[NIC]--[NIC]-+          +-[NIC]--[NIC]--[NIC]-+
       | server 1..k (8 NICs)|   ...    | server ...          |
       +-[NIC]--[NIC]--[NIC]-+          +-[NIC]--[NIC]--[NIC]-+
           |      |      |                  |      |      |
        +--------------------+           +--------------------+
        | regional OCS (ms)  |           | regional OCS (ms)  |
        | ~500 ports, region |           | 80-250 servers     |
        +--------------------+           +--------------------+
 controller: predict EP demand -> circuits -> program OCS per region"""},
                    {"title": "Hiding reconfiguration inside each MoE layer", "ascii": """layer l:  [attention ............][A2A dispatch][experts][A2A combine]
OCS:      [reconfigure (ms)]-ready->| circuits match this layer's demand
dense TP/DP/PP traffic stays on EPS; leftover EP traffic falls back to EPS"""},
                ],
                "results_html": """<p>The prototype has 32 NVIDIA A100 GPUs, 16 Mellanox NICs, a Polatis millisecond OCS and an Ethernet switch, and trains state-of-the-art MoE models with in-training reconfiguration. Large-scale results come from an htsim packet-level simulator calibrated against the testbed, comparing MixNet with a 1:1 fat-tree, a 3:1 oversubscribed fat-tree and NVIDIA's rail-optimized fabric on four representative MoE models.</p>
<p>MixNet matches the iteration time of the non-blocking fat-tree and rail-optimized fabrics and beats the oversubscribed fat-tree, at much lower network cost. Cost-efficiency (performance per dollar) improves by 1.2x to 1.5x over fat-tree at 100 Gbps and 1.9x to 2.3x at 400 Gbps, and by 1.4x to 1.5x (2.3x to 2.4x) over rail-optimized; on average the fabric costs 2.3x less than a fat-tree at 400 Gbps. The advantage grows with link speed because optical ports avoid the cost of high-speed electrical switching.</p>""",
                "results_chart": {"title": "Networking cost-efficiency of MixNet relative to fat-tree (upper end of range)", "unit": "x", "note": "Abstract and Section 1: 1.2x to 1.5x at 100 Gbps and 1.9x to 2.3x at 400 Gbps versus non-blocking fat-tree; bars show the upper end of each range.",
                                  "bars": [{"label": "Fat-tree", "value": 1.0}, {"label": "MixNet, 100 Gbps", "value": 1.5}, {"label": "MixNet, 400 Gbps", "value": 2.3}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>MoE traffic is dynamic but local; regional reconfiguration sidesteps the OCS port-count versus speed trade-off.</li>
<li>The attention phase is a natural window to hide millisecond reconfiguration before each all-to-all.</li>
<li>Keeping an electrical fabric for dense parallelism and fallback makes the optical part an accelerator rather than a single point of failure.</li>
<li>Limitation: large-scale results are simulated; reconfiguration depends on predicting expert demand a layer ahead.</li>
</ul>""",
            },
        },
        {
            "slug": "infinitehbd",
            "title": "InfiniteHBD: Building Datacenter-Scale High-Bandwidth Domain for LLM with Optical Circuit Switching Transceivers",
            "authors": "Chenchen Shou et al. (Peking University, StepFun, Lightelligence)",
            "url": "https://arxiv.org/abs/2502.03885",
            "pdf": "https://arxiv.org/pdf/2502.03885",
            "topics": ["optical interconnects", "LLM training networks"],
            "problem": "Tensor parallelism needs a high-bandwidth domain (HBD), but existing HBDs trade off badly: switch-centric ones like NVL-72 are expensive to scale, GPU-centric rings and meshes (TPUv3, Dojo, SiP-Ring) let one GPU failure break a whole ring, and hybrids like TPUv4 still lose a 64-chip cube per fault. Small fixed HBDs also fragment, wasting over 10% of GPUs when jobs and failures do not fit.",
            "solution": "Move switching into the optical transceiver: an OCSTrx silicon-photonics transceiver can steer its light to one of several neighbors or loop back inside the node. Nodes are wired in a reconfigurable K-hop ring where each node reaches every node within K hops, so rings of any size can be formed and faulty nodes bypassed, and an orchestration algorithm places TP rings to keep data-parallel traffic off congested cross-ToR links.",
            "key_result": "Against a 348-day fault trace from a 3K-GPU cluster, InfiniteHBD costs 31% of NVL-72, wastes almost no GPUs (an order of magnitude fewer than NVL-72 or TPUv4), and even with 7% of nodes faulty almost no traffic has to cross ToR switches, and gives 3.37x higher MFU than 8-GPU DGX nodes (from the abstract).",
            "detail": {
                "problem_html": """<p>LLM training uses TP inside a high-bandwidth domain and DP/PP over the datacenter network. The bigger the HBD, the larger the TP group and the better the MFU, but each design hits a wall. <strong>Switch-centric</strong> HBDs (NVL-72) give full connectivity through NVSwitch trays; cost grows steeply beyond a rack and a switch-chip failure degrades many GPUs. <strong>GPU-centric</strong> HBDs connect GPUs directly into rings or tori; they are cheap but a single GPU failure breaks the ring for its neighbors, a large fault explosion radius. <strong>Hybrids</strong> such as TPUv4 connect 64-chip cubes through OCSes, isolating faults to a cube but still losing 64 chips per fault and requiring expensive large OCSes.</p>
<p>Fragmentation adds waste: when HBDs are small and fixed, each fragments independently, and the paper computes GPU waste ratios above 11% for small HBDs. With faults included, NVL-72 wastes 10.04% and TPUv4 7.56% of GPUs on the production trace.</p>
<p>Production experience training a 1T-parameter MoE showed that TP with ring AllReduce dominates HBD traffic, so an HBD optimized for rings, if it can be large, flexible and fault-isolating, is sufficient for mainstream training.</p>""",
                "method_html": """<p><strong>OCSTrx.</strong> A silicon-photonics transceiver with a built-in optical switch. Each OCSTrx can direct its link to one of several remote nodes or loop back to the local node, with microsecond reconfiguration and no extra switch hop on the data path. Connectivity and switching are thus distributed across the transceivers rather than centralized in a switch.</p>
<p><strong>Reconfigurable K-hop ring.</strong> Nodes are cabled so that each connects through its OCSTrx to all nodes within K hops. Intra-node loopback closes a ring at any point, so rings of arbitrary size can be built from consecutive nodes. When a node fails, its neighbors reconfigure their transceivers to skip it over a backup link, shrinking the fault explosion radius to one node.</p>
<p><strong>HBD-DCN orchestration.</strong> TP rings live in the HBD while DP traffic crosses the datacenter network. The orchestration algorithm assigns TP groups to node ranges so that DP peers sit under the same ToR where possible, minimizing cross-ToR traffic, the traffic that congests, even as faulty nodes are removed.</p>""",
                "method_diagrams": [
                    {"title": "K-hop ring with OCS transceivers (K=2)", "ascii": """ node:   N1      N2      N3      N4      N5      N6
        [Trx]   [Trx]   [Trx]   [Trx]   [Trx]   [Trx]   each Trx can point
          \\______/ \\_____/ \\______/ \\_____/ \\_____/      to +1 or +2 hop
          \\______________/ \\______________/             or loop back
 ring of 3 = N1-N2-N3 closed by loopback in N1 and N3
 N4 fails:  N3 --(+2 backup)--> N5   ring continues, only N4 lost
 orchestrator: place TP rings so DP peers share a ToR (cross-ToR ~ 0)"""},
                ],
                "results_html": """<p>Evaluation replays a real 348-day fault trace from the authors' 3K-GPU cluster and compares cost, waste and performance against NVIDIA NVL-72, Google TPUv4 and DGX nodes with 8 GPUs.</p>
<p>Running TP32 jobs on the trace, InfiniteHBD's GPU waste ratio is 0.53%, against 10.04% for NVL-72 and 7.56% for TPUv4 (20x and 14x lower). Cost is 3.24x lower than NVL-72 (31% of its cost) and 1.59x lower than TPUv4. The orchestration keeps cross-ToR traffic near zero up to a 7% node failure ratio, and because rings can be formed at any size, MFU is 3.37x higher than on DGX nodes whose TP is limited to 8 GPUs.</p>""",
                "results_chart": {"title": "GPU waste ratio on the 348-day fault trace (TP32 jobs)", "unit": "%", "note": "Introduction: 0.53% for InfiniteHBD versus 10.04% for NVL-72 and 7.56% for TPUv4.",
                                  "bars": [{"label": "NVL-72", "value": 10.04}, {"label": "TPUv4", "value": 7.56}, {"label": "InfiniteHBD", "value": 0.53}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Putting the switch in the transceiver gives node-level fault isolation without paying for a central switch fabric.</li>
<li>Ring-only connectivity is a deliberate bet that TP ring AllReduce is what the HBD must serve; EP all-to-all is not its target.</li>
<li>HBD and DCN must be co-scheduled; where TP rings are placed decides how much DP traffic crosses ToRs.</li>
<li>Limitation: the OCSTrx is new hardware and results are trace-driven and modeled rather than a deployed cluster.</li>
</ul>""",
            },
        },
        {
            "slug": "syccl",
            "title": "SyCCL: Exploiting Symmetry for Efficient Collective Communication Scheduling",
            "authors": "Jiamin Cao et al. (Alibaba Cloud, Tsinghua University)",
            "url": "https://ennanzhai.github.io/pub/sigcomm25-syccl.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm25-syccl.pdf",
            "topics": ["collective communication"],
            "problem": "NCCL's fixed ring and tree schedules waste 10.6% of bandwidth on large messages and inflate latency 4x on small ones in Alibaba's clusters, but MILP-based synthesizers that tailor schedules to the topology do not scale: TACCL cannot produce a 128-GPU AllGather in eight hours and TECCL struggles with heterogeneous links.",
            "solution": "GPU clusters are built from symmetric pieces (multi-rail networks, identical servers), and collectives are symmetric too (AllGather is many isomorphic broadcasts). SyCCL decomposes a collective into stages of sub-demands over small groups of GPUs, called a sketch, prunes sketches that are isomorphic under symmetry, solves a small MILP only once per class of isomorphic sub-demand, and merges the sub-schedules into a full schedule.",
            "key_result": "On a 32-A100 testbed and in production-scale H800 simulation SyCCL improves collective performance by up to 127% while cutting synthesis time by 2 to 4 orders of magnitude versus state-of-the-art synthesizers (from the abstract).",
            "detail": {
                "problem_html": """<p>Collective schedules decide which GPU sends which chunk over which link at which step. The best schedule depends on message size (latency-bound below about 10 MB, bandwidth-bound above 1 GB) and on topology (NVLink, PCIe, multi-rail RoCE). NCCL uses the same rings and double binary trees everywhere; in one of Alibaba's production clusters that cost 10.6% bandwidth for large sizes and a 4x latency increase for small ones.</p>
<p>Synthesizers model the problem as a MILP. SCCL needed hours for a 16-GPU AllGather; TACCL splits routing from scheduling with heuristics yet still fails on 128 GPUs within eight hours; TECCL divides time into intervals solved separately but struggles to model diverse interconnects. The core difficulty is the search space, which grows with GPUs, chunks and time steps.</p>""",
                "method_html": """<p><strong>Two symmetries.</strong> <em>Topology symmetry</em>: in a multi-rail cluster, GPUs with the same local index on different servers are connected identically, so groups of GPUs are isomorphic. <em>Collective symmetry</em>: one-to-all and all-to-one collectives give every participant the same demand, and all-to-all collectives such as AllGather decompose into isomorphic broadcasts. Isomorphic groups with consistent demands should get identical sub-schedules.</p>
<p><strong>Sketches.</strong> A sketch splits the collective into K stages; at each stage and each topology dimension, GPUs are partitioned into groups with a sub-demand. SyCCL searches the space of sketches, pruning ones that are isomorphic to sketches already seen and ones whose sub-demands are inconsistent across isomorphic groups. For all-to-all collectives it searches sketches for one decomposed broadcast and replicates them by symmetry.</p>
<p><strong>Sub-schedule synthesis and merge.</strong> For each sub-demand class it solves a small MILP to get candidate sub-schedules with their costs, reusing the result for every isomorphic group. It then picks the best combination per sketch, maps sub-schedules onto concrete GPUs, merges them into a complete schedule and selects the best sketch.</p>""",
                "method_diagrams": [
                    {"title": "SyCCL pipeline", "ascii": """collective demand (e.g. AllGather on 2 servers x 4 GPUs, multi-rail)
   | sketch search: stage 0: rail groups {0,4} {1,5} {2,6} {3,7}
   |                stage 1: server groups {0..3} {4..7}
   | prune isomorphic sketches (topology + collective symmetry)
   v
sub-demand classes:  [rail pair]  [intra-server 4-GPU]
   | small MILP per class -> candidate sub-schedules (solve once)
   v
replicate to isomorphic groups -> merge -> complete schedule -> best one"""},
                ],
                "results_html": """<p>The testbed has 32 NVIDIA A100 GPUs; production-scale experiments simulate H800 clusters. Baselines are NCCL and the synthesizers TECCL and TACCL.</p>
<p>On the testbed SyCCL's schedules improve collective performance by up to 91% over TECCL and 108% over NCCL. In production-scale simulation the improvement reaches 127% while synthesis time drops by 2 to 4 orders of magnitude relative to TECCL, bringing synthesis to tens of minutes for production jobs. End-to-end training improves by up to 6.3% on the 32-A100 testbed over NCCL.</p>""",
                "results_chart": {"title": "Maximum collective performance improvement of SyCCL", "unit": "%", "note": "Introduction: up to 91% over TECCL and 108% over NCCL on 32 A100s; up to 127% in production-scale H800 simulation.",
                                  "bars": [{"label": "vs TECCL, testbed", "value": 91.0}, {"label": "vs NCCL, testbed", "value": 108.0}, {"label": "Production-scale simulation", "value": 127.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Datacenter GPU topologies are highly symmetric; exploiting that turns one huge MILP into a few small ones.</li>
<li>Schedule synthesis becomes practical per job (tens of minutes) rather than an offline research exercise.</li>
<li>Limitation: gains rely on symmetry; heavily degraded or irregular topologies reduce the pruning benefit.</li>
<li>OptCCL (SIGCOMM 2026) compares against SyCCL and reports further gains with an optimality guarantee.</li>
</ul>""",
            },
        },
        {
            "slug": "resccl",
            "title": "ResCCL: Resource-Efficient Scheduling for Collective Communication",
            "authors": "Tongrui Liu et al. (Northeastern University, Alibaba Cloud, SIAT CAS)",
            "url": "https://ennanzhai.github.io/pub/sigcomm25-resccl.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm25-resccl.pdf",
            "topics": ["collective communication", "GPU scheduling"],
            "problem": "Better collective algorithms (from TACCL, TECCL or experts) run on NCCL-derived backends that statically assign one GPU thread block per peer link and execute algorithms micro-batch by micro-batch. Most thread blocks sit idle, pipelines fill with bubbles, and a TACCL AllReduce on two 8-A100 servers used only 31.8% of active link bandwidth.",
            "solution": "ResCCL is a new backend that schedules at the level of transmission primitives (send, recvReduceCopy) across all micro-batches at once, using a hierarchical priority-based dynamic scheduler that respects data dependencies and avoids link contention, allocates thread blocks by state rather than one per connection, and compiles the result into lightweight communication kernels.",
            "key_result": "ResCCL delivers up to 2.5x higher bandwidth than NCCL and MSCCL running the same algorithms, uses 77.8% fewer SM resources with 41.6% higher thread-block utilization, and raises Megatron training throughput by up to 39% (from the abstract).",
            "detail": {
                "problem_html": """<p>A collective library has two parts: an algorithm (the data transfer plan) and a backend that turns it into GPU kernels, assigning thread blocks (TBs) on streaming multiprocessors (SMs) and CPU threads to drive NVLink and RDMA. Research has focused on algorithms; ResCCL argues the backend wastes much of their benefit. Communication already costs 17% to 43% of iteration time when training GPT-3-13B on DGX-H100 with 400 Gb/s InfiniBand.</p>
<p>NCCL, RCCL and MSCCL statically assign one TB per GPU peer link. Since only some links are active at any step, many TBs idle; extra channels added for pipelining sat idle 98.2% of the time in the paper's measurements. Execution proceeds lazily by micro-batch, re-running the algorithm several times per synchronization and leaving bubbles. Uncoordinated TBs create false dependencies and contention. Every TB on communication is an SM taken from computation.</p>""",
                "method_html": """<p><strong>Primitive-level task graph.</strong> ResCCL lowers an algorithm into transmission tasks (send, recv, recvReduceCopy on chunks) with a DAG of data dependencies, and models link contention when tasks share a link, plus per-task time from link latency and bandwidth.</p>
<p><strong>Global scheduling (HPDS).</strong> Instead of looping the algorithm per micro-batch, a hierarchical priority-based dynamic scheduler builds sub-pipelines: it repeatedly selects ready tasks without dependencies or link conflicts, by priority, and appends them to a global pipeline where each scheduled task executes its invocations for all micro-batches. This fills bubbles and keeps every link busy.</p>
<p><strong>State-based TB allocation.</strong> Tasks whose execution does not overlap in time share a TB, so the number of TBs follows actual concurrency rather than the number of connections, cutting SM use.</p>
<p><strong>Lightweight kernels.</strong> The schedule is compiled into compact communication kernels that avoid runtime interpretation of the algorithm. Integrating with Megatron needs only a relink.</p>""",
                "method_diagrams": [
                    {"title": "NCCL-style backend versus ResCCL", "ascii": """NCCL/MSCCL: one TB per peer link, micro-batch by micro-batch
  TB(link A) |##..##....##..|   idle most of the time
  TB(link B) |..##....##....|   bubbles between micro-batches
ResCCL: algorithm -> task DAG (send/recvReduceCopy) -> HPDS scheduler
  TB 1 |A0 A1 A2 B0 B1 B2|  tasks that never overlap share a TB
  TB 2 |C0 C1 C2 D0 D1 D2|  each task runs all micro-batches
  -> fewer SMs for comms, links busy, compiled lightweight kernels"""},
                ],
                "results_html": """<p>The testbed has four nodes with 8 NVIDIA A100 80GB GPUs each (32 GPUs) over RoCE, with extra experiments on V100 clusters with 100G RoCE. Algorithms come from NCCL, MSCCLang experts, TACCL and TECCL; baselines are NCCL and MSCCL running the same algorithms. End-to-end training uses Megatron-LM with GPT-3 and T5 of various sizes.</p>
<p>ResCCL improves bandwidth by 6.7% to 2.5x over NCCL and 10.7% to 2.5x over MSCCL. Compared with MSCCL it reduces thread consumption by up to 77.8% and idle time by 41.6%. In Megatron, training throughput rises 18% to 39% over native Megatron and 7.1% to 1.8x over Megatron with MSCCL, with up to 11% to 20% for larger GPT-3 models (6.7B to 45B).</p>""",
                "results_chart": {"title": "Peak improvements of ResCCL", "unit": "x", "note": "Abstract: up to 2.5x bandwidth over NCCL and MSCCL; up to 39% (1.39x) Megatron throughput over native Megatron.",
                                  "bars": [{"label": "Baseline (NCCL)", "value": 1.0}, {"label": "Collective bandwidth", "value": 2.5}, {"label": "Megatron throughput", "value": 1.39}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Collective performance is algorithm plus execution; a synthesized schedule run on a static backend leaves most of its gain unused.</li>
<li>SMs spent on communication are taken from compute, so resource efficiency is a first-class goal for overlap-heavy training.</li>
<li>Limitation: evaluated at 32 GPUs; how the global scheduler scales to thousands of ranks and dynamic MoE traffic is open.</li>
</ul>""",
            },
        },
        {
            "slug": "alibaba-stellar",
            "title": "Alibaba Stellar: A New Generation RDMA Network for Cloud AI",
            "authors": "Jie Lu et al. (Alibaba Cloud)",
            "url": "https://ennanzhai.github.io/pub/sigcomm25-stellar.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm25-stellar.pdf",
            "topics": ["RDMA", "LLM training networks"],
            "problem": "Alibaba's serverless AI platform virtualized RDMA with SR-IOV, which fixes the number of virtual functions at host boot, forces secure containers to pin all memory before any RDMA call (minute-level startup), runs out of PCIe switch lookup-table entries for GPU Direct RDMA, mixes RDMA and TCP in one hardware steering pipeline, and leaves the network's many equal-cost paths underused because ECMP hashes each connection to one path.",
            "solution": "Stellar drops SR-IOV for a para-virtualized RDMA device (vStellar) whose data path maps doorbells and memory directly, adds PVDMA to pin memory on demand at first DMA, extends the NIC's memory translation table (eMTT) to mark GPU addresses so GDR bypasses the PCIe root complex and switch LUT, and sprays RDMA packets over 128 paths with an oblivious spraying algorithm that tolerates reordering.",
            "key_result": "Deployed on an FPGA-based 400G RNIC for over a year, Stellar creates virtual devices in seconds, cuts container initialization time 15x, reduces switch queue length 90% and improves LLM training speed by up to 14% (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>Cloud AI customers run training and inference in RunD secure containers that need RDMA at bare-metal speed. The previous design gave each container an SR-IOV virtual function (VF). The paper lists six problems across three levels. At the <strong>host</strong> level, the NIC's VF count can only be set at boot, between zero and a fixed maximum, and a VF inside a secure container requires pinning all container memory before the first RDMA operation, a minute-level delay. At the <strong>PCIe</strong> level, GDR requires each VF to be registered in the PCIe switch's lookup table, which is small; on some servers enabling GDR forced a trade against non-RDMA traffic. At the <strong>NIC</strong> level, TCP and RDMA share a hardware flow-steering pipeline, so rule updates for TCP degrade RDMA, and RDMA between two NICs on the same host had to hairpin through the ToR.</p>
<p>Finally, ECMP pinned each RDMA connection to one path, and the core layer showed serious hash imbalance despite abundant equal-cost paths.</p>""",
                "method_html": """<p><strong>vStellar.</strong> Non-RDMA traffic uses virtio with SmartNIC offload; RDMA uses a hybrid design in the spirit of HyV and MasQ. The control path (create QP, register memory) is para-virtualized through the host, while the data path is direct: the container rings the NIC doorbell and the NIC reads and writes container memory without host involvement. With no VFs, there is no VF limit and no hardware steering rule per container. A new device is created in 1.5 seconds.</p>
<p><strong>PVDMA.</strong> Rather than pinning all guest memory at start, PVDMA intercepts the first DMA mapping request for a region, pins and registers it with the IOMMU, and caches the mapping so later operations on the same region proceed directly. Since RDMA apps reuse registered buffers, the one-time cost amortizes.</p>
<p><strong>eMTT.</strong> The NIC's memory translation table is extended with the device type of each address. For GPU memory the NIC goes straight to the GPU, bypassing address translation in the PCIe root complex and the switch's limited LUT, so GDR performance is consistent for every container.</p>
<p><strong>RDMA packet spraying.</strong> Stellar implements multipath RDMA natively: an Oblivious Packet Spraying algorithm spreads each connection's packets over 128 paths and the NIC handles out-of-order arrival. This removes ECMP hash collisions for the few large flows of training.</p>""",
                "method_diagrams": [
                    {"title": "SR-IOV path versus Stellar path", "ascii": """SR-IOV (old):  container -> VF (fixed count) -> hw steering (shared w/ TCP)
               pin ALL memory at start | GDR needs PCIe-switch LUT entry
               ECMP: 1 connection = 1 path
Stellar:       container --doorbell--> RNIC (FPGA 400G)   control via host
               PVDMA: pin on first DMA, cache mapping
               eMTT: addr tagged GPU -> RNIC to GPU directly, no LUT
               spray: packets over 128 paths, RNIC tolerates reordering"""},
                ],
                "results_html": """<p>Stellar runs on an FPGA-based 400G RNIC in Alibaba's serverless AI platform and has been in production for over a year. Online monitoring shows a 15x reduction in container initialization time, a 1.37% increase in average RDMA throughput, a 90% decrease in switch queue length, and a 14% average improvement in training speed (the evaluation section reports an average increase of 6% and a maximum of 14% across jobs).</p>
<p>Microbenchmarks show virtual device creation in 1.5 seconds, matching MasQ, container start-up accelerated by up to 30x for large memory sizes, and much more even switch-port load under 128-path packet spraying than with ECMP.</p>""",
                "results_chart": None,
                "results_ascii": """switch ToR queue length, ECMP vs 128-path oblivious spraying (Fig. 12)
 ECMP     |#################### (hash collisions on few big flows)
 spraying |##                    (-90% queue length in production)""",
                "takeaways_html": """<ul>
<li>SR-IOV is a poor fit for elastic, secure AI containers; para-virtualized control with direct data path keeps bare-metal speed.</li>
<li>Pinning memory on demand removes the minute-scale startup that made RDMA containers slow to scale.</li>
<li>Packet spraying with NIC-side reordering is the cloud's answer to ECMP polarization, complementing HPN's topology approach.</li>
<li>Limitation: relies on a custom FPGA RNIC; the 14% training gain is a maximum, with a 6% average in the evaluation.</li>
</ul>""",
            },
        },
        {
            "slug": "dcp-rdma",
            "title": "Revisiting RDMA Reliability for Lossy Fabrics",
            "authors": "Wenxue Li et al. (HKUST, Huawei)",
            "url": "https://cse.hkust.edu.hk/~kaichen/papers/dcp-sigcomm25.pdf",
            "pdf": "https://cse.hkust.edu.hk/~kaichen/papers/dcp-sigcomm25.pdf",
            "topics": ["RDMA", "congestion control"],
            "problem": "Lossless RDMA depends on PFC, which brings head-of-line blocking, storms, deadlocks and limited distance. Lossy alternatives such as IRN and newer ConnectX NICs use a simplified selective repeat, but with packet-level load balancing it misreads reordering as loss and retransmits spuriously, and tail or retransmitted-packet losses can only be recovered by timeouts.",
            "solution": "DCP co-designs switch and NIC. When a queue overflows, the switch trims the payload and forwards the header-only packet through a separate, effectively lossless control queue, so the receiver learns about every loss explicitly. The NIC retransmits exactly the packets whose headers arrived and tracks delivery by counting packets per message rather than with per-packet bitmaps.",
            "key_result": "DCP achieves 1.6x and 2.1x performance improvements over state-of-the-art lossless and lossy RDMA solutions, and in a P4 plus FPGA testbed 42% lower completion time for AI workloads than a Mellanox CX5 NIC (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>Traditional RoCEv2 NICs use go-back-N and rely on PFC to make Ethernet lossless. PFC pauses spread hop by hop, causing head-of-line blocking, PFC storms and deadlocks, and the buffer headroom PFC needs limits lossless distance on modern high-speed switch ASICs to short spans, a problem for cross-datacenter training.</p>
<p>State-of-the-art lossy RDMA (IRN, new ConnectX) implements selective repeat: the receiver sends SACKs on out-of-order arrivals and the sender keeps a bitmap. Two issues appear in AI fabrics. With packet-level load balancing (adaptive routing, spraying), reordering is normal, so out-of-order arrivals trigger spurious retransmission; in the paper's simulation, 50%, 80% and 90% of small, medium and large flows saw spurious retransmissions. And losses of the last packet of a flow, or of retransmitted packets, generate no SACK, so recovery waits for a retransmission timeout; with 128-to-1 incast IRN suffered many RTOs.</p>""",
                "method_html": """<p><strong>Lossless control plane (DCP-Switch).</strong> When an egress queue exceeds a threshold, the switch trims the packet to its header, sets flags and enqueues the header-only (HO) packet in a separate control queue scheduled with weighted round robin. HO packets are tiny, so the control queue stays lossless even under severe incast; the paper sizes its weight from the worst-case N-to-1 incast.</p>
<p><strong>HO-based retransmission (DCP-RNIC).</strong> HO packets reach the receiver, which returns them to the sender as precise loss notifications. The sender retransmits exactly those packets. Reordering from packet spraying never triggers retransmission, and tail or repeated losses are recovered without timeouts.</p>
<p><strong>Bitmap-free packet tracking.</strong> Because only truly lost packets are retransmitted, the receiver counts packets per message to detect completion instead of keeping a bitmap per connection, which saves NIC memory and makes high-speed offload practical.</p>
<p><strong>Fallback.</strong> If the control-plane assumption is violated, for instance by link or switch crashes, a coarse timeout-based mechanism still guarantees reliability.</p>""",
                "method_diagrams": [
                    {"title": "DCP packet trimming and header-only recovery", "ascii": """sender RNIC --data--> switch --(queue > thr?)--+--> data queue --> receiver
                                 trim payload  |
                                 header-only --+--> control queue (WRR,
                                                    lossless)  --> receiver
receiver RNIC: HO pkt = explicit loss -> notify sender -> resend that pkt
               count pkts per message (no bitmap), reorder is not loss"""},
                ],
                "results_html": """<p>DCP-Switch is a P4 programmable switch and DCP-RNIC an FPGA board with 100 Gbps Ethernet; the RNIC uses 5.5%, 3.6%, 20% and 3.8% of the FPGA's LUTs, registers, BRAM and URAM. The testbed has two P4 switches with eight parallel links and eight FPGAs, compared with Mellanox CX5 (go-back-N). Large-scale simulations compare against IRN and MP-RDMA.</p>
<p>On the testbed, under loss rates from 0.01% to 5%, DCP sustains higher goodput, with 1.6x to 72x better loss recovery efficiency than CX5, and completes AI workloads 42% faster. In simulation DCP achieves 2.1x and 1.6x improvements over IRN and MP-RDMA on realistic workloads, gains more in cross-datacenter scenarios, and its control plane stays lossless under severe incast. It received a best student paper honorable mention.</p>""",
                "results_chart": {"title": "DCP improvement on realistic workloads (simulation)", "unit": "x", "note": "Introduction: DCP achieves 2.1x over IRN (lossy SOTA) and 1.6x over MP-RDMA; abstract reports 1.6x over lossless and 2.1x over lossy SOTA.",
                                  "bars": [{"label": "IRN", "value": 1.0}, {"label": "DCP vs IRN", "value": 2.1}, {"label": "DCP vs MP-RDMA", "value": 1.6}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Explicit loss signals from the switch (trimming) let RDMA drop PFC without relying on timeouts.</li>
<li>Making loss recovery reorder-tolerant is what allows packet spraying, the load-balancing trend of 2025 fabrics.</li>
<li>Bitmap-free tracking shows that switch help can simplify NIC hardware rather than add to it.</li>
<li>Limitation: needs trimming support in switches; prototype at 100 Gbps.</li>
</ul>""",
            },
        },
        {
            "slug": "skeletonhunter",
            "title": "SkeletonHunter: Diagnosing and Localizing Network Failures in Containerized Large Model Training",
            "authors": "Wei Liu et al. (Tsinghua University, Alibaba Cloud, UIUC)",
            "url": "https://ennanzhai.github.io/pub/sigcomm25-skeletonhunter.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm25-skeletonhunter.pdf",
            "topics": ["training fault tolerance", "RDMA"],
            "problem": "In containerized training clouds a 10 microsecond RTT increase can slow training about 20% and a 4-second connectivity loss times out collectives and kills the job, yet failures are hard to find: containers live less than an hour, each binds up to eight RNICs, and an overlay of virtual switches and NIC flow tables sits atop the physical network, multiplying components to check (1K containers x 8 RNICs x 16 virtual components = 128K).",
            "solution": "Collective communication makes training traffic sparse and regular: endpoints only talk within their parallelism groups, with periodic bursts every iteration. SkeletonHunter infers this traffic skeleton from burst patterns without seeing the tenant's model, probes only the skeleton's paths with an optimal probing matrix, and localizes a failure by examining overlay and underlay components separately, assuming the other layer is healthy.",
            "key_result": "In six months of production it detected 4,816 network failures with 98.2% precision and 99.3% recall, localized them with 95.7% accuracy, and after fixes the monthly network failure rate dropped 99.1% (from the abstract).",
            "detail": {
                "problem_html": """<p>Alibaba operates a containerized training cloud with 40K+ RNICs and 40K+ GPUs that has served about 5M training tasks. Training needs RTT under 20 microseconds with zero loss on its RoCE network; a connectivity issue longer than 4 seconds fails the collective and the task.</p>
<p>Three properties make diagnosis hard. Over 50% of containers live less than 60 minutes and grouped containers lag in state synchronization, so the network structure changes constantly. A container binds multiple RNICs (an endpoint is a container-RNIC pair), all of which must be covered. And each tenant's overlay (container network interfaces, VXLAN virtual switches, RNIC flow tables) multiplies instances relative to a traditional datacenter. Examining every component each training round (about 30 seconds) is impossible.</p>
<p>Existing tools either monitor all packets, which is heavyweight for software switches, or sample opportunistically, which misses critical paths and yields false negatives.</p>""",
                "method_html": """<p><strong>Traffic skeleton inference.</strong> Because frameworks use collectives (NCCL, MSCCL, UCC, MPI), connectivity exists only among endpoints in the same parallelism group. The provider cannot see the model, so SkeletonHunter infers the skeleton, the set of paths that training traffic consistently traverses, from the periodic traffic bursts that parameter synchronization produces on active endpoints each iteration.</p>
<p><strong>Probing.</strong> Using the skeleton, it builds a probing matrix among endpoints that covers every skeleton path with minimal probes, instead of all-pairs probing. Two backend servers collect, filter and aggregate connectivity data from 40K+ endpoints belonging to about 2K concurrent tasks.</p>
<p><strong>Optimistic overlay-underlay disentanglement.</strong> For a failure detected between two endpoints, it examines components on the path at the overlay layer assuming the underlay is healthy, and at the underlay assuming the overlay is healthy, since software and hardware root causes rarely propagate across layers. If neither layer reveals a culprit, it falls back to checking the RNICs that join them.</p>""",
                "method_diagrams": [
                    {"title": "From all components to the skeleton", "ascii": """ all pairs: X containers x Y RNICs x Z virtual comps = 128K per round
 training traffic: bursts each iteration only within parallelism groups
   endpoints:  e1 e2 e3 e4 | e5 e6 e7 e8      (inferred from burst timing)
   skeleton:   e1-e2-e3-e4   e5-e6-e7-e8   + cross-group DP paths
 probing matrix covers skeleton paths only -> detect in ~8 s
 localize:  overlay (vSwitch, CNI, flow table) | underlay (ToR, links)
            check each assuming the other is healthy"""},
                ],
                "results_html": """<p>SkeletonHunter has run in production since March 2024 (10+ months at writing). It detects and localizes failures in 8 seconds on average, well under the roughly 30-second training round.</p>
<p>From March to August 2024 it found 4,816 network failures with 98.2% precision and 99.3% recall, localizing them to 1,302 problematic components with 95.7% accuracy. False cases came mainly from intra-host issues such as GPU-to-NIC NVLink and PCIe buses, outside its scope. After 98% of those components were fixed in September 2024, the monthly network failure rate for October to December 2024 fell by 99.1%.</p>""",
                "results_chart": {"title": "Production detection and localization quality", "unit": "%", "note": "Abstract and Section 1: 98.2% precision, 99.3% recall, 95.7% localization accuracy over 4,816 failures.",
                                  "bars": [{"label": "Precision", "value": 98.2}, {"label": "Recall", "value": 99.3}, {"label": "Localization accuracy", "value": 95.7}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The structure that makes collectives efficient (sparse, periodic, group-local traffic) also makes them easy to monitor.</li>
<li>A provider can infer that structure from timing alone, without tenant cooperation.</li>
<li>Splitting overlay and underlay diagnosis keeps localization tractable in multi-tenant container networks.</li>
<li>Limitation: intra-host faults (NVLink, PCIe) are out of scope and were the main source of errors.</li>
</ul>""",
            },
        },
        {
            "slug": "megascale-infer",
            "title": "MegaScale-Infer: Efficient Mixture-of-Experts Model Serving with Disaggregated Expert Parallelism",
            "authors": "Ruidong Zhu et al. (Peking University, ByteDance)",
            "url": "https://arxiv.org/abs/2504.02263",
            "pdf": "https://arxiv.org/pdf/2504.02263",
            "topics": ["MoE", "LLM serving"],
            "problem": "In MoE decoding each expert sees only the tokens routed to it, so the FFN part becomes memory-bound with tiny batches while attention is limited by KV cache memory; serving the whole model as one unit leaves GPUs underused and costly.",
            "solution": "Disaggregate attention and FFN inside each layer onto separate attention nodes and expert nodes, scaled and parallelized independently and even on different GPU types, so many attention replicas feed large batches to each expert. Ping-pong pipeline parallelism splits a batch into micro-batches that shuttle between the two to hide communication, and an M2N library handles the many-to-many token dispatch without GPU-to-CPU copies or group setup.",
            "key_result": "MegaScale-Infer achieves up to 1.90x higher per-GPU decoding throughput than state-of-the-art serving systems, and 1.7x higher throughput per unit cost on a heterogeneous H20 plus L40S cluster (from the abstract and introduction).",
            "detail": {
                "problem_html": """<p>MoE replaces each FFN with many experts and routes each token to a few. In training and prefill, batches are big enough that every expert still gets plenty of tokens. In decoding, a batch of b tokens spread over many experts gives each expert only a fraction of b, so expert matrix multiplies run far below the GPU's compute capability; the paper's Mixtral 8x22B example on A100 shows the batch per expert needed to saturate compute is far beyond what decoding provides. Attention, meanwhile, is bounded by KV cache memory, so the batch cannot simply grow.</p>
<p>Serving the model holistically, as vLLM and TensorRT-LLM do, ties attention and expert parallelism to one configuration and one GPU type, so at least one side is always underutilized.</p>""",
                "method_html": """<p><strong>Disaggregated expert parallelism.</strong> Attention modules (with KV cache) are replicated on attention nodes using data parallelism; experts are placed on expert nodes, each typically a server holding one expert with tensor parallelism inside. Many attention replicas send their tokens to the same expert node, aggregating a large batch per expert. Each side can use the most cost-effective GPU: in the paper, memory-rich H20 for attention and compute-dense L40S for experts.</p>
<p><strong>Ping-pong pipeline parallelism.</strong> Disaggregation makes each side wait for the other. MegaScale-Infer splits the batch into micro-batches and alternates them: while experts compute micro-batch i, attention computes micro-batch i+1, and communication overlaps both. A performance model chooses the number of micro-batches, parallelism and node counts to maximize throughput per cost.</p>
<p><strong>M2N communication.</strong> Token dispatch becomes M attention senders to N expert receivers per layer, twice per layer. NCCL's point-to-point primitives add GPU-to-CPU copies, group initialization and GPU synchronization; the custom library removes them and reduces latency and tail latency versus NCCL.</p>""",
                "method_diagrams": [
                    {"title": "Attention nodes and expert nodes with ping-pong micro-batches", "ascii": """ attention nodes (DP, KV cache, e.g. H20)      expert nodes (TP, e.g. L40S)
 +--------+ +--------+ +--------+    M2N       +----------+ +----------+
 | attn 1 | | attn 2 | | attn M | ===========> | expert 1 | | expert N |
 +--------+ +--------+ +--------+ <=========== +----------+ +----------+
                                      N2M
 time ->  attn: [mb1][mb2][mb1'][mb2'] ...
          expt:      [mb1][mb2][mb1'][mb2']   each side busy, comm hidden"""},
                ],
                "results_html": """<p>One cluster has eight nodes with eight NVIDIA 80GB Ampere GPUs, 200 Gbps InfiniBand NICs and NVLink; a heterogeneous cluster mixes H20 nodes (900 GB/s NVLink, four 400 Gbps NICs) and L40S nodes (PCIe, two 400 Gbps NICs). Models are Mixtral 8x22B, DBRX and a Scaled-MoE with 141B, 132B and 317B parameters. Baselines are vLLM and TensorRT-LLM, all with prefill/decode disaggregation so only decoding is compared.</p>
<p>On homogeneous GPUs MegaScale-Infer reaches up to 1.90x higher per-GPU decoding throughput than TensorRT-LLM and 7.11x than vLLM on Scaled-MoE (2.56x and 1.28x on other models). On the heterogeneous cluster it achieves 1.7x to 1.86x higher throughput per unit cost, and the M2N library outperforms NCCL in latency and throughput.</p>""",
                "results_chart": {"title": "Per-GPU decoding throughput on Scaled-MoE (317B)", "unit": "x", "note": "Section on evaluation: MegaScale-Infer is 7.11x and 1.90x faster than vLLM and TensorRT-LLM; bars normalized to vLLM.",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "TensorRT-LLM", "value": 3.74}, {"label": "MegaScale-Infer", "value": 7.11}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Disaggregation, which split prefill from decode in 2024, now splits attention from FFN inside a layer.</li>
<li>Aggregating tokens from many attention replicas restores large batches for sparse experts.</li>
<li>The network becomes part of every layer; a purpose-built M2N primitive matters more than generic collectives.</li>
<li>Limitation: requires enough attention replicas per expert to pay off, and fast interconnect for per-layer exchange.</li>
</ul>""",
            },
        },
        {
            "slug": "bytescale",
            "title": "ByteScale: Communication-Efficient Scaling of LLM Training with a 2048K Context Length on 16384 GPUs",
            "authors": "Hao Ge et al. (Peking University, ByteDance, Shanghai Jiao Tong University)",
            "url": "https://arxiv.org/abs/2502.21231",
            "pdf": "https://arxiv.org/pdf/2502.21231",
            "topics": ["long-context training", "collective communication"],
            "problem": "Long-context training combines data parallelism across sequences and context parallelism within a sequence on a static mesh. Real data mixes very long and short sequences, so short sequences are needlessly split across a large CP group with its ring communication, and ranks get imbalanced compute, wasting much of the cluster.",
            "solution": "Hybrid Data Parallelism unifies DP and CP into one dynamic mesh: each sequence gets just as many ranks as it needs (short ones get one, long ones many), communication groups are built per batch (data-aware sharding), activations of long sequences are selectively offloaded to CPU to need fewer ranks, and a balance scheduler assigns sequences to ranks with awareness of pipeline structure.",
            "key_result": "On a production cluster of more than 12,000 GPUs with models from 7B to 141B and contexts from 256K to 2048K, ByteScale outperforms the state-of-the-art training system by up to 7.89x (from the abstract).",
            "detail": {
                "problem_html": """<p>Training with million-token contexts needs context parallelism (CP): a sequence is scattered across devices with ring point-to-point communication for attention. Frameworks such as Megatron-LM and DeepSpeed treat DP and CP as orthogonal and fix a 2D mesh at startup, so every sequence uses the same CP degree.</p>
<p>Datasets have long-tailed length distributions. With static CP sized for the longest sequence, short sequences are also split across the CP group and pay its communication; packing helps only partially. Attention cost is quadratic in length, so ranks holding long sequences take far longer than ranks with short ones, and the imbalance accumulates into pipeline bubbles.</p>""",
                "method_html": """<p><strong>Hybrid Data Parallelism (HDP).</strong> HDP replaces DP and CP with one degree d_hdp = d_dp x d_cp. It only requires that ranks process equal numbers of tokens; a rank may hold several whole short sequences or a slice of a long one, and any number of ranks (not only divisors) can share a sequence.</p>
<p><strong>Data-aware sharding and dynamic communication.</strong> Per batch, ByteScale decides how many ranks each sequence needs and builds communication groups on the fly. Short sequences incur no CP traffic; gradients are aggregated across all HDP ranks, with ZeRO-1 sharding optimizer states over them.</p>
<p><strong>Selective offloading.</strong> For very long sequences, activations are partly offloaded to CPU memory so fewer ranks are needed per sequence, which reduces ring communication; the offload ratio is derived automatically so throughput does not drop.</p>
<p><strong>Balance scheduler.</strong> A scheduler assigns sequences to ranks and micro-batches with awareness of DP and PP, so long and short sequences are mixed to equalize compute per rank and per pipeline stage.</p>""",
                "method_diagrams": [
                    {"title": "Static DP x CP mesh versus HDP dynamic mesh", "ascii": """static (d_dp=2, d_cp=4): every sequence split over 4 ranks
  ranks 0-3: [S1/4][S1/4][S1/4][S1/4]   ranks 4-7: [S2/4][S2/4][S2/4][S2/4]
  short S2 pays ring P2P it does not need, long S1 limited to 4 ranks
HDP (d_hdp=8): ranks get equal tokens, groups built per batch
  ranks 0-5: [S1/6 x 6 ring]   rank 6: [S2][S3]   rank 7: [S4][S5]
  + selective CPU offload of S1 activations -> fewer ranks for S1
  + balance scheduler mixes lengths across DP/PP"""},
                ],
                "results_html": """<p>Experiments run on a production cluster with more than 12,000 GPUs, with models from 7B to 141B parameters and context lengths from 256K to 2048K. The baseline is MegaScale, ByteDance's production framework, which the paper notes already outperforms DeepSpeed and Megatron-LM, using static strategies.</p>
<p>ByteScale outperforms the baseline by up to 7.89x; with DP-aware balance, speedups range from 6.21x to 7.89x in the most skewed settings, and even with mostly short sequences reach 4.26x. An ablation on LLaMA-7B at 2M context shows the steps: the naive HDP solution gives 1.59x, adding selective offloading 2.01x, the balance scheduler 3.69x, and remaining optimizations 3.89x. Offloading saves 32.3% of memory without lowering throughput.</p>
<p>The SIGCOMM title says 16,384 GPUs while the arXiv abstract says more than 12,000; we report the arXiv figures we could read.</p>""",
                "results_chart": {"title": "Ablation on LLaMA-7B, 2M context: speedup over baseline", "unit": "x", "note": "Ablation section of the arXiv version: naive HDP 1.59x, plus selective offloading 2.01x, plus balance scheduler 3.69x, full 3.89x.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "Naive HDP", "value": 1.59}, {"label": "+ offloading", "value": 2.01}, {"label": "+ balance scheduler", "value": 3.69}, {"label": "Full ByteScale", "value": 3.89}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Parallelism layout should follow the data: a static mesh wastes communication on short sequences.</li>
<li>Communication groups can be built per batch at 10K-GPU scale.</li>
<li>CPU offload trades PCIe bandwidth for network communication and fewer ranks per sequence.</li>
<li>Limitation: speedups depend on the length distribution; uniformly long data benefits less.</li>
</ul>""",
            },
        },
    ],
}
