CONF = {
    "conf": "sigcomm", "year": 2024, "name": "SIGCOMM 2024",
    "full_name": "ACM SIGCOMM 2024 Conference (38th edition)",
    "dates": "August 4 to 8, 2024, Sydney, Australia",
    "url": "https://conferences.sigcomm.org/sigcomm/2024/program/",
    "status": "held",
    "topics": ["LLM training networks", "collective communication", "RDMA", "KV cache", "GPU scheduling"],
    "summary_html": """<p>SIGCOMM 2024 was the first edition with ML training as a first-class networking topic: the program had two sessions literally titled "Moving bits for AI". The dominant theme was that LLM training traffic looks nothing like cloud traffic. A host emits a handful of synchronized, bursty flows that fill a 400 Gbps NIC, so ECMP hashing polarizes, a single ToR failure stalls thousands of GPUs, and the collective library rather than the transport ends up deciding how much data is in flight.</p>
<p>Two hyperscaler experience papers set the tone. <strong>Alibaba HPN</strong> replaced the three-tier Clos with a two-tier dual-plane, dual-ToR fabric that fits 15K GPUs in one pod, and <strong>RDMA over Ethernet at Meta</strong> described how Meta's RoCE backend evolved its routing and dropped DCQCN in favor of receiver-driven admission inside NCCL. <strong>Crux</strong> (best paper honorable mention) scheduled inter-job communication by "GPU intensity" so that contention costs the least GPU time.</p>
<p>The collective-communication thread started here too: <strong>TE-CCL</strong> recast collective scheduling as a multi-commodity flow problem and <strong>MCCS</strong> moved the collective library into a provider-run service. On the serving side, <strong>CacheGen</strong> treated the KV cache as a bitstream to be compressed and streamed, and <strong>StellaTrain</strong> showed how to train across clusters of consumer GPUs over WAN links. We cover these seven; the remaining AI-adjacent papers (R-Pingmesh for RoCE monitoring, a rate limiter for RDMA NICs, NetLLM) are about operations or applying LLMs to networking rather than ML systems.</p>""",
    "papers": [
        {
            "slug": "alibaba-hpn",
            "title": "Alibaba HPN: A Data Center Network for Large Language Model Training",
            "authors": "Kun Qian et al. (Alibaba Cloud)",
            "url": "https://ennanzhai.github.io/pub/sigcomm24-hpn.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm24-hpn.pdf",
            "topics": ["LLM training networks", "RDMA"],
            "problem": "Traditional three-tier Clos data center networks assume millions of low-utilization flows, which is what makes ECMP hashing spread load evenly. LLM training produces a few periodic bursts per host that instantly fill a 400 Gbps NIC, so hashes polarize onto a subset of links and queues build up, and because every GPU waits for the slowest collective, a single ToR failure stalls the whole job.",
            "solution": "HPN is a purpose-built backend network: each host has eight 2x200 Gbps NICs whose two ports go to two independent ToRs (non-stacked dual-ToR), 51.2 Tbps switching chips let a rail-optimized tier 1 hold 1,024 GPUs in a single segment, and tier 2 is split into two physically separate planes so a flow's path is fixed once it leaves the ToR. The result fits 15K GPUs in two tiers instead of three.",
            "key_result": "After eight months in production, a 2,300+ GPU LLM training job ran 14.9% faster on HPN than on the previous three-tier network, with 37% less cross-segment traffic (from the abstract and Section 9).",
            "detail": {
                "problem_html": """<p>Alibaba's cloud networks were designed for elastic computing: millions of connections per host, each using a small fraction of NIC capacity, with traffic that changes on an hourly timescale. ECMP works there because hashing many small flows across equal-cost paths averages out. LLM training is the opposite. A GPU opens a few dozen to a few hundred connections, and during the backward pass of each iteration the data-parallel AllReduce fills the NIC to its 400 Gbps capacity for seconds at a time. The paper calls this low entropy plus high utilization.</p>
<p>With so few elephant flows, ECMP routinely hashes several of them onto the same uplink. The paper documents <strong>hash polarization</strong> in the aggregation layer of their three-tier Clos: two downstream ports of a dual-ToR set towards the same NIC carried loads that differed by 3x during a production GPT-3 175B run, with one queue sitting permanently at 267 KB. Since the collective completes when its slowest flow does, any long-tail link holds every GPU in the parallel group.</p>
<p>The second problem is fault sensitivity. Training is synchronous, so an anomaly anywhere delays or crashes the iteration, and Alibaba's statistics put the cost of a fault in LLM training at 20x that of the same fault in general cloud computing. The most damaging single point of failure was the top-of-rack switch, because one ToR fronts many GPUs. Vendor "stacked" dual-ToR solutions synchronize two switches through a control-plane link, and that synchronization itself caused outages in their experience.</p>""",
                "method_html": """<p><strong>Host and tier 1.</strong> Each host has eight GPUs connected by NVLink and nine NICs, each 2x200 Gbps. One NIC serves a frontend network for storage, management and inference; the other eight form the backend, one per GPU, for 3.2 Tbps per host. The two ports of each backend NIC connect to two different ToRs, and the design is rail-optimized: NICs of the same rail on different hosts share a set of ToRs, so most intra-rail traffic never leaves the ToR layer. Using 51.2 Tbps switching chips, a single-layer segment interconnects 1,024 GPUs; 96.3% of production training jobs use fewer than 1K GPUs and therefore fit in one segment.</p>
<p><strong>Non-stacked dual-ToR.</strong> Instead of bonding two ToRs with LACP and a stacking link, HPN runs the two ToRs independently. The host sees two separate links and the collective library's connections are spread over both; if one ToR dies, half of the host's bandwidth remains and nothing has to fail over at the switch level. The paper spends a section on why the stacked variant failed in practice: control-plane incompatibilities between switch firmware versions and MAC address conflicts during synchronization.</p>
<p><strong>Dual-plane tier 2.</strong> The aggregation layer is split into two physically disjoint planes. Traffic leaving port 0 of a source NIC can only reach port 0 of the destination NIC, through plane 0. Once a flow enters a ToR uplink, its path through the pod is fully determined, so there is no second hashing stage and no polarization inside the pod. Bisection bandwidth stays 1:1, and the plane split doubles the number of GPUs a pod can cover, reaching 15K GPUs in two tiers where the old design needed three.</p>
<p><strong>Core layer and path selection.</strong> A core layer connects pods for jobs larger than 15K GPUs, oversubscribed 15:1; the paper places pipeline-parallel traffic across pods because it is the least bandwidth-hungry dimension. Within a pod, the small path space lets the collective library pick disjoint paths explicitly: for each new connection it generates candidate source ports, queries the ToR's ECMP group and chooses one that avoids collisions, re-selecting when a link fails.</p>""",
                "method_diagrams": [
                    {"title": "HPN backend: dual-ToR hosts, rail-optimized tier 1, dual-plane tier 2", "ascii": """              plane 0 (Aggr)                   plane 1 (Aggr)
          +------------------+              +------------------+
          |  Agg  Agg  Agg   |              |  Agg  Agg  Agg   |
          +--+----+----+-----+              +--+----+----+-----+
   port0 ----|----|----|  (path fixed once in plane) |----|----|---- port1
      +------+    +-------+                   +------+    +-------+
      | ToR0a |   | ToR1a |   ... rail ToRs   | ToR0b |   | ToR1b |
      +---+---+   +---+---+                   +---+---+   +---+---+
          |p0         |p0  (same rail, 1K GPUs)   |p1         |p1
      [NIC0]      [NIC1] ... [NIC7]  <- 8 backend NICs, 2x200G each
        |           |          |         one NIC per GPU (rail)
      [GPU0]      [GPU1] ... [GPU7]  <- NVLink inside the host
segment = 1024 GPUs on one ToR layer;  pod = 15K GPUs in 2 tiers"""},
                    {"title": "Why dual-plane removes hash polarization", "ascii": """3-tier Clos:  NIC -> ToR -hash-> Agg -hash-> Core -> ... two hash stages
              few 400G flows => collisions, 3x load skew on paired ports
HPN:          NIC port0 -> ToR(plane0) -> Agg(plane0) -> ToR -> port0
              NIC port1 -> ToR(plane1) -> Agg(plane1) -> ToR -> port1
              one hash at the ToR, path then fixed; queue length -91.8%"""},
                ],
                "results_html": """<p>HPN has been deployed in several clusters connecting O(10K) GPUs. The evaluation compares it with DCN+, Alibaba's previous training network: a three-tier Clos with full bisection bandwidth and dual-ToR, where a segment holds 128 GPUs and a pod four segments. Hosts in the evaluation have eight NVIDIA H800 GPUs.</p>
<p>The headline is a production LLM trained for months on 2,300+ GPUs (288+ hosts), first on DCN+ and then migrated to HPN. On DCN+ the job spanned 19 segments; on HPN it fit in 3. End-to-end training performance improved by <strong>14.9%</strong>, cross-segment traffic through aggregation switches dropped 37% on average, and the queue-length distribution at aggregation downlinks flattened. On 448 GPUs, LLaMa-7B, LLaMa-13B and GPT-3 175B trained 7.9%, 14.4% and 6.3% faster respectively.</p>
<p>At the network level, with NCCL 2.18.3 on 448 GPUs, AllReduce bus bandwidth improved by up to 59.3% because a segment no longer has cross-ToR contention. The dual-plane design alone cut ToR downstream queue length by 91.8% and accounts for up to 71.6% of the cross-segment improvement in the ablation. In eight months of operation the authors report no ToR-related single-point failure.</p>""",
                "results_chart": {"title": "End-to-end training speedup of HPN over DCN+ (3-tier Clos)", "unit": "%", "note": "Section 9.1 and Figures 15 and 16: production 2,300+ GPU job (14.9%), and LLaMa-7B, LLaMa-13B, GPT-3 175B on 448 GPUs (7.9%, 14.4%, 6.3%).",
                                  "bars": [{"label": "Production job, 2300+ GPUs", "value": 14.9}, {"label": "LLaMa-7B, 448 GPUs", "value": 7.9}, {"label": "LLaMa-13B, 448 GPUs", "value": 14.4}, {"label": "GPT-3 175B, 448 GPUs", "value": 6.3}]},
                "results_ascii": """ToR downstream queue towards one NIC (GPT-3 175B in production, Fig. 14)
 Clos tier 2:   port A |############################  267 KB (steady)
                port B |#                              3 KB
 dual-plane:    port A |##                            ~20 KB avg
                port B |##                            ~20 KB avg""",
                "takeaways_html": """<ul>
<li>LLM training traffic is low-entropy and bursty; ECMP's statistical argument does not hold, so the topology must remove hashing stages rather than tune them.</li>
<li>Putting 1K GPUs under one switch layer matters because almost all jobs fit there; the two-tier design is about how many GPUs avoid the aggregation layer, not just about cost.</li>
<li>Independent dual-ToR with host-side connection spreading is more robust than switch-side stacking.</li>
<li>A small path space makes explicit path selection by the collective library practical, a theme later papers (SGLB, Stellar's packet spraying) push further.</li>
<li>Limitation: the design assumes Ethernet RoCE with 51.2T chips and 8-NIC hosts; cross-pod jobs are deliberately starved (15:1) on the assumption that only pipeline traffic crosses pods.</li>
</ul>""",
            },
        },
        {
            "slug": "crux",
            "title": "Crux: GPU-Efficient Communication Scheduling for Deep Learning Training",
            "authors": "Jiamin Cao et al. (Alibaba Cloud)",
            "url": "https://ennanzhai.github.io/pub/sigcomm24-crux.pdf",
            "pdf": "https://ennanzhai.github.io/pub/sigcomm24-crux.pdf",
            "topics": ["GPU scheduling", "collective communication"],
            "problem": "In a multi-tenant training cluster, jobs that share network links, PCIe switches or NVLinks slow each other down: Alibaba measured that 36.3% of jobs may contend for communication and that co-running a GPT and a BERT job drops GPU utilization by 9.5%. Existing coflow schedulers do not know about iterations and compute-communication overlap, and single-job collective schedulers do not see other jobs.",
            "solution": "Crux defines a job's GPU intensity as the computation it unblocks per unit of time its traffic occupies the bottleneck link, proves that maximizing cluster GPU utilization over a long horizon is equivalent to maximizing the total GPU intensity carried by contended links, and then schedules flows accordingly: least-congested paths for high-intensity jobs, a priority per job corrected for iteration structure, and compression of those priorities into the few DSCP levels NICs and switches support.",
            "key_result": "On a 96-GPU A100 testbed Crux raised GPU computation utilization by 8.3% to 14.8%, and trace-driven simulation of a 2,000+ GPU production cluster showed up to 23% higher utilization than Sincronia, TACCL and CASSINI (from the abstract).",
            "detail": {
                "problem_html": """<p>Cloud training clusters run many deep learning training (DLT) jobs at once, allocated by a job scheduler that treats the network as a black box. The paper studied two weeks of a production cluster with more than 2,000 GPUs and 5,000 jobs: over 10% of jobs use at least 128 GPUs, the largest 512, and because jobs arrive and leave unpredictably, resources fragment across pods so that jobs end up sharing inter-pod links, intra-host PCIe switches and NVLinks.</p>
<p>When two jobs' bursts coincide on a shared link, both iterations stretch. The authors reproduce a representative contending pair and measure the GPU utilization loss directly; co-executing a GPT and a BERT job lost 9.5% utilization, which in a 1,000-GPU cluster is 95 idle GPUs. Across the trace, 36.3% of jobs may experience such contention.</p>
<p>Prior work is split in a way that misses this. Job schedulers place GPUs but cannot avoid all contention once placed. General coflow schedulers (Sincronia, Varys) minimize coflow completion time without knowing that a DLT job's communication is iterative and overlapped with compute, so finishing a flow sooner does not always free a GPU sooner. Intra-job schedulers (TACCL, BytePS, NCCL) optimize one job. CASSINI shifts jobs in time based on predicted traffic patterns, but patterns in a shared cluster depend on the other jobs, so prediction alone cannot remove contention.</p>""",
                "method_html": """<p><strong>GPU intensity.</strong> For job j, let W_j be the computation it performs per iteration and t_j the maximum time its per-iteration traffic needs on any link it uses. Crux defines GPU intensity I_j = W_j / t_j: no matter how communication and computation overlap, job j can always do W_j work after t_j of communication. The paper first considers a single bottleneck link and proves (Theorem 1) that, as the time horizon grows, GPU utilization converges to the integral of the intensity of whichever job occupies the link, so maximizing utilization equals maximizing the total intensity transmitted. Intensities are measured during a job's first few iterations.</p>
<p><strong>Path selection.</strong> Because high-intensity jobs dominate the objective, Crux picks paths so that high-intensity jobs avoid one another: it processes jobs in decreasing intensity and routes each over the least-congested path given the jobs already placed, tolerating overlap between low-intensity jobs. Paths are refreshed as jobs arrive and finish. In practice this uses the limited path control available, such as selecting among ECMP paths by 5-tuple.</p>
<p><strong>Priority assignment.</strong> When contention is unavoidable, the higher-intensity job's flows get strict priority. Raw intensity is not quite the right priority because DLT jobs iterate and overlap communication with compute; the paper introduces a correction factor k_j per job derived from a model of how iteration time and overlap change the utilization lost when a job waits, and ranks jobs by the corrected value so that every job in the cluster gets a unique priority.</p>
<p><strong>Priority compression.</strong> NICs and switches expose only a few priority levels (DSCP classes, typically no more than eight). Crux compresses the total order into that many levels by choosing which adjacent priority differences matter least, so that jobs mapped to the same level are the ones whose relative order has the smallest effect on utilization.</p>""",
                "method_diagrams": [
                    {"title": "Where Crux sits and what it controls", "ascii": """ job scheduler (places GPUs)  -- orthogonal --  Crux (schedules traffic)
                                                   |
   per job j: measure W_j, t_j  ->  I_j = W_j / t_j (GPU intensity)
                                                   |
        +------------------+--------------------+--+---------------+
        | path selection   | priority assignment| priority compress|
        | high-I jobs on   | unique rank, with  | map ranks to the |
        | disjoint paths   | correction k_j     | few DSCP levels  |
        +--------+---------+---------+----------+--------+---------+
                 v                   v                   v
          ECMP path choice     NIC/switch priority queues (per job)"""},
                    {"title": "Why prioritize the high-intensity job (Figure 8 of the paper)", "ascii": """shared link, job1 = 1 GPU, job2 = 10 GPUs, same traffic volume
 job1 first:  link |==j1==|=====j2=====|   10 GPUs idle while j1 sends
 job2 first:  link |=====j2=====|==j1==|    1 GPU  idle while j2 sends
 -> serve the job that unblocks more compute per link-second first"""},
                ],
                "results_html": """<p>The testbed has 96 NVIDIA A100 GPUs (hosts with 8 GPUs and 4x200 Gbps RDMA NICs) behind a Clos of ToR and aggregation switches. Workloads are GPT, BERT and ResNet variants run concurrently; the baselines are no scheduling, Sincronia, CASSINI and TACCL-style single-job schedules.</p>
<p>On the testbed Crux improves GPU computation utilization by <strong>8.3% to 14.8%</strong> and end-to-end job performance by up to 33%. The trace-driven simulation replays the two-week production trace (2,000+ GPUs, 5,000+ jobs) under several cluster network architectures; Crux improves utilization by 5% to 23% over the alternatives, with the largest gains when fragmentation forces many jobs onto shared inter-pod links.</p>
<p>The paper also releases the production trace (the Alibaba Lingjun 2023 dataset). It received a best paper honorable mention.</p>""",
                "results_chart": {"title": "GPU computation utilization gain from Crux", "unit": "%", "note": "Abstract and Section 6: 8.3% to 14.8% on the 96-A100 testbed; up to 23% over Sincronia, TACCL and CASSINI in production-trace simulation.",
                                  "bars": [{"label": "Testbed, low end", "value": 8.3}, {"label": "Testbed, high end", "value": 14.8}, {"label": "Trace simulation vs alternatives, max", "value": 23.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The right objective for a training cluster's network is GPU time unblocked, not flow or coflow completion time; GPU intensity turns that into a per-job scalar.</li>
<li>Inter-job communication scheduling is a separate layer from job placement and from intra-job collective scheduling, and it is needed because fragmentation makes contention unavoidable.</li>
<li>Deployability constraints (few DSCP levels, ECMP-only path control) are handled explicitly rather than assumed away.</li>
<li>Limitation: intensities are measured per job and assume stable iteration behavior; MoE-style dynamic traffic and jobs that change parallelism mid-run are not modeled.</li>
<li>MonkeyTree (SIGCOMM 2026) later argued that migration-based defragmentation beats network-layer scheduling such as Crux when traffic exceeds capacity.</li>
</ul>""",
            },
        },
        {
            "slug": "meta-roce-training",
            "title": "RDMA over Ethernet for Distributed Training at Meta Scale",
            "authors": "Adithya Gangidi et al. (Meta)",
            "url": "https://engineering.fb.com/2024/08/05/data-center-engineering/roce-network-distributed-ai-training-at-scale/",
            "pdf": "https://engineering.fb.com/wp-content/uploads/2024/08/sigcomm24-final246.pdf",
            "topics": ["RDMA", "LLM training networks"],
            "problem": "Distributed training needs thousands of GPUs to exchange gigabytes within milliseconds, repeatedly, for weeks. Standard data center designs break down: ECMP spreads a few large collective flows unevenly, DCQCN is hard to tune for collectives and its benefits are marginal, and training jobs amplify any link or NIC problem into a stalled cluster.",
            "solution": "Meta built a dedicated RoCEv2 backend network with a two-stage Clos per AI Zone and an aggregation layer across a building, evolved routing from ECMP through path pinning to Enhanced ECMP with queue-pair scaling and centralized traffic engineering, and replaced DCQCN with PFC plus receiver-driven traffic admission implemented inside the collective library.",
            "key_result": "Enhanced ECMP with QP scaling improved AllReduce performance by up to 40% over plain ECMP, and the receiver-driven admission scheme eliminated PFC back-pressure in a 16:1 incast test where a streaming traffic generator triggered it (Sections 4 and 5; no single headline number in the abstract).",
            "detail": {
                "problem_html": """<p>Meta chose RoCEv2 over proprietary interconnects so that it could reuse its Ethernet design components and tooling and avoid vendor lock-in, and it built a separate "backend" network for GPU training so that this network could evolve independently of the frontend. Clusters grew from prototypes to tens of thousands of GPUs; a large Llama 3 variant trained on 16,000 GPUs of a 24,000-GPU RoCE cluster.</p>
<p>The workload shapes the problems. Table 1 of the paper maps collectives to traffic: AlltoAll(v) for embedding distribution in ranking models is a full mesh with incast and needs full bisection bandwidth, while AllReduce, AllGather and ReduceScatter for DDP and FSDP are ring or tree patterns that tolerate oversubscription. Message sizes vary by orders of magnitude, and in production a 128-GPU AlltoAll job keeps 65.6 MB of buffer occupied per leaf switch versus 13 MB for AllReduce.</p>
<p>Two mechanisms failed in their default form. Plain ECMP hashed the few long-lived flows of a collective unevenly, and when a link failed the reassigned flows collided with existing ones and halved the effective uplink bandwidth of a rack switch. DCQCN, the standard RoCE congestion control, could only be made to help marginally: tight ECN thresholds avoided PFC but reduced collective throughput, and relaxed settings bought about 3% better completion time while making PFC two to three times worse.</p>""",
                "method_html": """<p><strong>Topology.</strong> An AI Zone is a two-stage Clos. Rack Training Switches (RTSW) are the leaves, connecting the GPUs of a rack over copper DAC cables; Cluster Training Switches (CTSW) with deep, statically partitioned buffers connect all racks over single-mode fiber. For LLMs that outgrow a zone, an Aggregator Training Switch (ATSW) layer links CTSWs across a building. Cross-zone links are oversubscribed by design and balanced with ECMP, so the training scheduler was made topology-aware to keep most ranks of a job within a zone.</p>
<p><strong>Routing evolution.</strong> The first attempt, <em>path pinning</em>, assigned flows to uplinks by the RTSW downlink index; it worked until failures reshuffled flows and collided them, which forced a 1:2 under-subscription of RTSW uplinks. The second, <em>Enhanced ECMP with QP scaling</em>, has the collective library split each message across several queue pairs (a factor of 16 for LLM workloads) so that switches have more flows to hash; combined with E-ECMP hashing on the destination QP, AllReduce improved by up to 40%. The third, <em>centralized traffic engineering</em>, overrides RTSW routing decisions from a controller that knows the job placement; it gave more balanced link utilization than E-ECMP (whose per-link utilization varied from 40% to 90% on a 16-uplink testbed) and was deployed in ranking zones, while E-ECMP remained the choice at datacenter scale because TE's state does not scale across the ATSW layer. Flowlet switching with 256 to 512 microsecond gaps is evaluated as the future direction.</p>
<p><strong>Transport.</strong> The fabric uses DSCP-based PFC with a single lossless queue and the NIC's go-back-N retransmission for rare drops. After the DCQCN experience, the 400G deployments run with PFC only and no NIC congestion control, and the paper reports stable performance for over a year. Monitoring also simplified: NIC pause duration directly measures slow receivers.</p>
<p><strong>Receiver-driven traffic admission.</strong> NCCL's GPU-to-GPU path is a two-stage copy: the sender copies into a channel buffer, the CPU proxy posts an RDMA write only after receiving a clear-to-send (CTS) from the receiver, and the receiver recycles the buffer and sends a new CTS. Meta tunes the number of channels and the channel buffer size per job size and collective type, and gives CTS packets a high-priority switch queue, so that the amount of in-flight data is bounded by receiver credit. In a 16:1 incast test at 400G, a Gather collective under this scheme produced no PFC back-pressure, whereas a streaming perftest generator caused pauses on every hop; throttling the receiver to 25% of its bandwidth was absorbed at the RTSW without reaching the CTSWs.</p>""",
                "method_diagrams": [
                    {"title": "Meta training backend: AI Zones under an aggregation layer", "ascii": """                 ATSW  ATSW  ATSW     <- building scale, oversubscribed,
                /   \\  /   \\  /   \\      ECMP, scheduler keeps jobs in a zone
        +------------------+   +------------------+
        | CTSW  CTSW  CTSW |   | CTSW  CTSW  CTSW |  <- deep buffers, fiber
        |  |  \\ /  \\ /  |  |   |                  |
        | RTSW RTSW RTSW   |   | RTSW RTSW RTSW   |  <- leaf, copper DAC
        |  |    |    |     |   |                  |
        | rack rack rack   |   | rack rack rack   |  <- 4-8 GPUs/node, NVSw
        +---- AI Zone 1 ---+   +---- AI Zone 2 ---+
routing in zone: ECMP -> path pinning -> E-ECMP + QP scaling (x16) / TE"""},
                    {"title": "Receiver-driven admission inside NCCL (Figure 14)", "ascii": """SENDER GPU: compute buf --copy--> channel buf
SENDER CPU proxy: wait CTS ----------------------------+
                                                       | CTS (size, addr)
RECEIVER CPU proxy: channel buf free -> send CTS ------+   high-priority
SENDER NIC: RDMA write (only after CTS) ===> RECEIVER NIC  queue in switch
RECEIVER GPU: channel buf --copy--> compute buf, recycle, next CTS
in-flight bytes <= channels x channel buffer   (no DCQCN at 400G)"""},
                ],
                "results_html": """<p>This is an experience paper; the measurements come from production clusters of thousands of GPUs and from dedicated testbeds. Figure 7 shows that E-ECMP with QP scaling improves the AllReduce benchmark by up to 40% over baseline ECMP without QP scaling. Simulations with production job placements show E-ECMP with 4 QPs per pair performing 40% worse than TE under non-optimal placement, while on a 128-node NCCL benchmark with 16 uplinks TE kept link utilization far more balanced than E-ECMP's 40 to 90% spread.</p>
<p>On congestion control, Figure 12 shows that tighter CTSW ECN thresholds lengthen AllReduce completion time for a 32-GPU job by about 5%, and Figure 13 shows that the best relaxed DCQCN settings improve a 128-GPU AlltoAll by only about 3% while PFC counts rise 2 to 3x. Table 3 reports the 16:1 incast experiment: perftest traffic triggered 350K and 183K PFC pauses per second on the two upstream hops and paused the sender NIC 10% of the time, while the NCCL Gather collective under receiver-driven admission produced zero pauses on all three hops.</p>
<p>Flowlet switching, evaluated as a future direction, kept out-of-order packets below one per second with 256 to 512 microsecond flowlet intervals and needed only a QP scaling factor of 4.</p>""",
                "results_chart": {"title": "AllReduce performance relative to baseline ECMP", "unit": "x", "note": "Section 4.2.2 and Figure 7: Enhanced ECMP together with QP scaling improved the AllReduce collective by up to 40% over ECMP without QP scaling.",
                                  "bars": [{"label": "ECMP, no QP scaling", "value": 1.0}, {"label": "E-ECMP + QP scaling (up to)", "value": 1.4}]},
                "results_ascii": """16:1 incast at 400G, PFC only (Table 3)
                       RTSW->CTSW   CTSW->RTSW   RTSW->sender NIC
 perftest (streaming)   350K/s       183K/s       paused 10% of time
 NCCL Gather + CTS      0            0            0""",
                "takeaways_html": """<ul>
<li>Separate the training backend from the frontend; it lets topology, routing and transport evolve with each GPU generation.</li>
<li>With few large flows, load balancing is the first-order problem; the collective library (QP scaling) and a controller (TE) are better levers than switch hashing alone.</li>
<li>Congestion control for collectives is better done at the layer that knows message boundaries: receiver-driven credit in NCCL replaced DCQCN entirely at 400G.</li>
<li>Operational visibility (pause duration, per-hop PFC counters) was a deciding factor in the transport design.</li>
<li>The 2026 follow-up, Connecting 100K+ GPUs, revisits the same stack when the fabric spans multiple buildings and MoE traffic becomes bursty.</li>
</ul>""",
            },
        },
        {
            "slug": "teccl",
            "title": "Rethinking Machine Learning Collective Communication as a Multi-Commodity Flow Problem",
            "authors": "Xuting Liu et al. (University of Pennsylvania, Microsoft Research, University of Washington, Microsoft, OpenAI)",
            "url": "https://arxiv.org/abs/2305.13479",
            "pdf": "https://arxiv.org/pdf/2305.13479",
            "topics": ["collective communication"],
            "problem": "Synthesizing collective schedules that are optimal for a given GPU topology either does not scale (SCCL uses SMT solvers and handles one chassis) or sacrifices quality (TACCL's heuristics are unreliable, produce different answers per run and often fail to find a feasible schedule); cloud operators need schedules for 30 to 60 chassis and more.",
            "solution": "TE-CCL models the collective as a multi-commodity flow problem over a time-expanded network, as traffic engineering does, but adds the three things collectives need: finite transfers with per-link latency, store-and-forward through GPU memory, and in-network copying of chunks. The result is a mixed-integer program with an optimality gap bound, an LP relaxation for AllToAll-like demands, and an A*-inspired time partitioning to scale further.",
            "key_result": "TE-CCL produces schedules at least 2x faster than TACCL's on the two-chassis NDv2 topology and scales to internal topologies with up to 128 nodes where TACCL runs out of memory or times out after 8 hours (from the introduction and Section 6).",
            "detail": {
                "problem_html": """<p>A collective communication optimizer takes a demand, such as AllGather or AllToAll over a set of GPUs with their interconnect, and produces routes and a schedule that minimize completion time or maximize bandwidth. These optimizers matter: prior work found BERT and DeepLight GPUs idle 11% and 63% of the time waiting on communication, and topology and parallelism search tools call the optimizer many times.</p>
<p>SCCL finds near-optimal schedules but encodes the problem for an SMT solver, which does not scale beyond a single chassis. TACCL separates routing from scheduling and uses heuristics guided by a human-provided "sketch"; it scales better but ignores where traffic should be copied inside the network, does not enforce synchronization barriers properly and misaccounts link latency. The authors found TACCL's output varies from run to run, is infeasible in many cases, and leaves more than 2x on the table on TACCL's own two-chassis NDv2 topology.</p>
<p>Traffic engineering has solved a similar problem for decades with multi-commodity flow, but three assumptions differ. TE assumes sustained demand in bits per second, while a GPU has a finite number of bytes to send, so the usual "minimize delay of the longest path" objective does not apply. TE does not model caches, while GPUs can buffer and forward. And TE flows are unicast, while collectives multicast the same chunk to many destinations, which requires flow conservation to allow copies.</p>""",
                "method_html": """<p><strong>Time-expanded formulation.</strong> Time is discretized into epochs; data is divided into chunks. Variables F(s,i,j,k,c) record whether chunk c from source s traverses link (i,j) in epoch k, and B(s,i,k,c) whether it sits in node i's buffer at epoch k. A link of capacity T_ij chunks per epoch and latency alpha_ij is modeled by delivering a chunk sent at epoch k by epoch k plus ceil(delta_ij), and a node may only forward what has arrived. Flow conservation is rewritten so that a node can buffer, forward or consume a chunk, and destination constraints require every wanted chunk to be read off the network by the last epoch.</p>
<p><strong>Copy and store-and-forward.</strong> Because the same chunk may be needed by many destinations, the model lets a node that has received a chunk send it on several outgoing links in later epochs without re-receiving it, which standard conservation forbids. Buffers in GPU memory are modeled explicitly; the paper shows that allowing store-and-forward enlarges the feasible set and speeds up the solver. Switches, which cannot buffer or copy, are handled either as hyper-edges (as TACCL does) or as nodes with zero buffer and no consumption.</p>
<p><strong>Scaling.</strong> The full model is a MILP solved with Gurobi, whose primal-dual bound gives an optimality gap. For AllToAll-like demands, where no copying is needed, all integer variables can be dropped and the problem becomes an LP that scales far better. For the general case the authors partition the problem in time, solving epochs in windows and carrying state forward, a technique they liken to A* search; a two-hour timeout returns the best incumbent. Chunk size and epoch duration are chosen by a search over the fastest link's alpha and beta parameters.</p>
<p><strong>Extensions.</strong> Because the model is a flow problem, heterogeneous links with different latencies and bandwidth costs and multiple tenants with different priorities fit naturally, which is the case cloud operators care about.</p>""",
                "method_diagrams": [
                    {"title": "Collective as flow over a time-expanded network", "ascii": """epoch 0          epoch 1          epoch 2          epoch 3
 s --chunk c--> n1 --buffer-----> n1 --copy--+--> d1   (c delivered)
                 \\                            +--> d2   (same copy)
                  +--link, delay 1 epoch----> d3        (c delivered)
vars: F(s,i,j,k,c) chunk on link (i,j) at epoch k;  B(s,i,k,c) in buffer
constraints: capacity per link per epoch, arrival after ceil(alpha/tau),
             buffer-or-forward-or-consume, every demand read by epoch K
objective: minimize K (completion) or bytes sent; Gurobi MILP / LP"""},
                    {"title": "Scaling tricks", "ascii": """AllToAll-like demand (no copies)  -> drop integers -> pure LP, big topologies
general (AllGather, AllReduce)    -> MILP, time-partitioned A*-style windows
                                     |win 0..k|win k..2k| ... carry buffers
TACCL on same inputs: heuristic, run-to-run variance, infeasible/timeouts"""},
                ],
                "results_html": """<p>The evaluation covers public topologies (DGX1, DGX2, NDv2) and two proprietary multi-chassis topologies from a large public cloud, with up to 34 nodes for the public ones and 128 nodes for the internal ones, on AllGather and AllToAll demands. Metrics are solver time and algorithmic bandwidth (TACCL's metric). Schedules were validated on an 8-GPU DGX1 node. Solvers ran on a desktop with 6 cores and 32 GB of RAM.</p>
<p>Against TACCL, TE-CCL's schedules are at least 2x better on the two-chassis NDv2 topology from the TACCL paper. Across the sweep the minimum improvement is small in some settings (0.18% to 0.48% on NDv2 and the second internal topology) but the maximum is large: 471% and 2979% on DGX2 for AllGather and AllToAll, 970% and 2919% on NDv2, and up to 12322% on the second internal topology, mostly in cases where TACCL's heuristic produced a poor or no schedule. TACCL's AllToAll does not terminate for the two-chassis DGX2 case and TACCL ran out of memory on internal topologies beyond 64 chassis, still failing after 8 hours with the authors' recommended sketch.</p>
<p>Against SCCL, TE-CCL matches schedule quality where SCCL can run; SCCL needed hours for inputs that TE-CCL solved in seconds (11 seconds with 20 epochs in one example). Solver-time comparisons with TACCL are mixed: TE-CCL is faster on 45% of AllToAll and 40% of AllGather NDv2 scenarios, and on 72% to 100% of the internal-topology scenarios.</p>""",
                "results_chart": {"title": "Schedule quality versus TACCL on the 2-chassis NDv2 topology", "unit": "x", "note": "Introduction and Figure 11: TE-CCL improves on TACCL by at least 2x on the two-chassis NDv2 topology; per-topology ranges are in Section 6.",
                                  "bars": [{"label": "TACCL", "value": 1.0}, {"label": "TE-CCL (minimum)", "value": 2.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Collective scheduling is a flow problem once you add finite transfers, buffering and copying; that framing brings decades of TE solver technology to bear.</li>
<li>Exactness with an optimality gap matters for operators: a heuristic that sometimes fails or varies between runs cannot be used inside a topology search loop.</li>
<li>The LP relaxation for AllToAll shows that the hard part is copying; later work (SyCCL in 2025, OptCCL in 2026) attacks that part with symmetry and with a spatial-temporal decoupling theorem.</li>
<li>Limitation: discretizing time into epochs couples solution quality to chunk size and epoch length, which must be searched.</li>
<li>The arXiv version is a 2023 preprint with a different author ordering; the SIGCOMM paper is the version of record.</li>
</ul>""",
            },
        },
        {
            "slug": "cachegen",
            "title": "CacheGen: KV Cache Compression and Streaming for Fast Large Language Model Serving",
            "authors": "Yuhan Liu et al. (University of Chicago, Stanford University, CUHK Shenzhen, Microsoft Research, Meta)",
            "url": "https://arxiv.org/abs/2310.07240",
            "pdf": "https://arxiv.org/pdf/2310.07240",
            "topics": ["KV cache", "LLM serving"],
            "problem": "Long contexts dominate time-to-first-token because nothing can be generated until the context is prefilled. Reusing a precomputed KV cache avoids the prefill but the cache is huge (tens of GB for a 34B model at long context), so fetching it over a network of a few Gbps can take longer than recomputing it.",
            "solution": "Treat the KV cache as a signal to be encoded rather than tensors to be shipped. CacheGen exploits token-wise locality (deltas between adjacent tokens are small), layer-wise loss sensitivity (early layers need more precision) and per-channel value distributions to quantize deltas and arithmetic-code them into a compact bitstream, then streams the context in chunks whose encoding level adapts to measured bandwidth to stay within a TTFT target.",
            "key_result": "CacheGen shrinks the KV cache 3.5 to 4.3x and cuts total context fetching plus processing delay 3.2 to 3.7x compared with quantization-based KV reuse, with negligible loss in response quality (from the abstract).",
            "detail": {
                "problem_html": """<p>LLM applications stuff long contexts into the prompt: documents, conversation history, retrieved knowledge. The prefill over the context is compute-heavy and its latency is the time-to-first-token (TTFT). Since contexts are reused across queries, systems cache the context's KV tensors. But a KV cache is large: the paper notes a Llama-34B context of tens of thousands of tokens produces a KV cache of several gigabytes, so a 1 GB stream at 2 Gbps takes 4 seconds.</p>
<p>In practice the KV cache is not where the query lands. It may be on a different GPU server, in a storage tier, or across a datacenter link of single-digit Gbps, and bandwidth fluctuates. Loading it can take as long as the prefill it replaces. Existing work shrinks the context by dropping tokens or quantizing the KV tensors uniformly, but token dropping hurts quality and uniform quantization reaches only modest ratios before accuracy drops.</p>
<p>The authors profile KV caches of Llama-7B and 13B on long-context datasets and find structure that generic tensor compression ignores: within a layer and channel, values of nearby tokens are close (token-wise locality); losses in shallow layers hurt output quality much more than losses in deep layers; and grouping values by channel or layer reduces entropy far more than grouping by token position.</p>""",
                "method_html": """<p><strong>Delta encoding across tokens.</strong> The KV cache is split into groups of consecutive tokens. The first token of a group is an anchor stored directly; subsequent tokens are stored as deltas from the anchor at the same layer and channel. Because of token-wise locality, deltas have much smaller magnitude and lower entropy than raw values.</p>
<p><strong>Layer-aware quantization and arithmetic coding.</strong> Deltas are quantized with a bin size that grows with layer depth: shallow layers, whose errors propagate into every later layer, keep more bits; deep layers, which carry more abstract features, tolerate coarser bins. The quantized symbols are then entropy coded with arithmetic coding, using probability tables per layer and channel, which is where the entropy analysis pays off. Decoding is a lightweight GPU kernel and is pipelined with the transfer, so it adds negligible delay.</p>
<p><strong>Adaptive streaming.</strong> The encoder produces several versions of each context chunk at different quantization levels, plus the option to send the raw text and recompute. A streaming controller watches throughput and, chunk by chunk, picks the highest-quality version that still meets the TTFT service-level objective; when bandwidth drops it switches to a smaller version or to text recomputation for that chunk, and switches back when bandwidth recovers.</p>
<p><strong>Where it sits.</strong> CacheGen is a context-loading module in front of the serving engine: it fetches the bitstream, decodes into KV tensors on the GPU and hands them to prefill, which then processes only the new question. It composes with context-compression methods such as H2O and LLMLingua, which it can further shrink.</p>""",
                "method_diagrams": [
                    {"title": "CacheGen encode and stream", "ascii": """KV cache (layers x channels x tokens)
   | group tokens: anchor + deltas to anchor      (token-wise locality)
   | quantize deltas: fine bins shallow layers,
   |                  coarse bins deep layers      (layer-wise sensitivity)
   | arithmetic coding, prob tables per layer/channel (entropy)
   v
bitstream chunks at levels L1 > L2 > L3 (+ text fallback)
   | controller: measure bandwidth -> pick level per chunk to meet SLO
   v
GPU decode (pipelined) -> KV tensors -> prefill only the new question"""},
                    {"title": "Streaming adaptation under a bandwidth drop (Figure 7)", "ascii": """bandwidth  2 Gbps      0.2 Gbps        1 Gbps
            |---------|--------------|------------->  t
chunk level  L1 (best)  text/recompute  L2            all chunks arrive
                                                      within TTFT SLO"""},
                ],
                "results_html": """<p>Models are long-context fine-tunes of Mistral-7B, Llama-34B and Llama-70B (up to 32K tokens) on 662 contexts from LongChat, TriviaQA, NarrativeQA and WikiText, measured with accuracy, F1 and perplexity. Hardware is a server with four NVIDIA A40 GPUs, 384 GB of RAM and two Xeon Gold 6130 CPUs. Baselines are default (uniform) KV quantization at 3, 4 and 8 bits and sending the context as text.</p>
<p>At 3 Gbps, CacheGen reduces TTFT by 3.1 to 4.7x versus text recomputation and 3.2 to 3.7x versus default quantization, and still by 1.67 to 1.81x versus nearly lossless 8-bit quantization. Its encoder reduces KV cache size by 3.5 to 4.3x against default quantization at similar task quality; the quality loss is under 2% accuracy, under 0.1% F1 and under 0.1 perplexity. Across bandwidths from 0.4 to 400 Gbps CacheGen's TTFT stays below the baselines, with the absolute gain shrinking above about 20 Gbps.</p>
<p>The streaming controller keeps TTFT within SLOs of 1 s and 0.5 s under fluctuating bandwidth traces where fixed-level streaming violates them, and the encoder composes with H2O and LLMLingua to shrink their outputs further.</p>""",
                "results_chart": {"title": "TTFT reduction at 3 Gbps, Section 7.2 (lower bound of each reported range)", "unit": "x", "note": "Section 7.2: 3.1 to 4.7x versus text context, 3.2 to 3.7x versus default quantization, 1.67 to 1.81x versus 8-bit quantization; bars show the low end of each range.",
                                  "bars": [{"label": "vs text context (recompute)", "value": 3.1}, {"label": "vs default quantization", "value": 3.2}, {"label": "vs 8-bit quantization", "value": 1.67}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>A KV cache has exploitable statistical structure; coding deltas across tokens with layer-aware precision beats uniform quantization by about 4x at equal quality.</li>
<li>Making the cache a streamable bitstream turns KV loading into an adaptive-bitrate problem, so TTFT SLOs can be met under variable bandwidth.</li>
<li>This is the networking view of KV reuse: the question is not whether to cache but how many bytes must cross the link.</li>
<li>Limitation: compression ratios and sensitivities were derived from Llama-family models; new architectures (MLA, sparse attention) change the cache's shape and may need re-profiling.</li>
<li>Follow-on work at SIGCOMM 2025 and 2026 (HACK, KVServe, DualPath, GPU-codec KV reuse) treats KV transfer in disaggregated serving as the bottleneck this paper identified.</li>
</ul>""",
            },
        },
        {
            "slug": "mccs",
            "title": "MCCS: A Service-based Approach to Collective Communication for Multi-Tenant Cloud",
            "authors": "Yongji Wu et al. (Duke University, Meta)",
            "url": "https://users.cs.duke.edu/~mlentz/papers/mccs_sigcomm2024.pdf",
            "pdf": "https://users.cs.duke.edu/~mlentz/papers/mccs_sigcomm2024.pdf",
            "topics": ["collective communication", "GPU scheduling"],
            "problem": "Collective libraries such as NCCL are linked into the tenant's application, but the information needed to choose a good algorithm (physical topology, link utilization, what other tenants are doing) is hidden from tenants in a public cloud. NCCL fixes its strategy at communicator initialization and never adapts, and the provider has no way to enforce QoS or route the collective's flows.",
            "solution": "Run collective communication as a provider-managed service: a trusted MCCS process on each host owns the GPUs and NICs, applications link a thin shim that submits collective operations through shared host and GPU memory, and the service picks algorithms, ring orderings and network paths, reconfigures them between collective operations with a consistent protocol, and applies QoS policies across tenants.",
            "key_result": "MCCS improves tenant collective bandwidth by up to 2.4x over NCCL on an 8-GPU testbed setup (1.6x on 4 GPUs) and speeds up a prioritized tenant's training by 34% versus ECMP routing, while adding dynamic algorithm adjustment, QoS and traffic engineering (from the abstract and Section 6).",
            "detail": {
                "problem_html": """<p>Collective libraries implement AllReduce and friends as rings, trees or vendor-specific schemes, choosing between them and ordering the ring at communicator initialization based on what the library can observe. In a supercomputer that is fine. In a multi-tenant cloud the tenant's VM or container sees a black-box network: the physical topology, oversubscription and current link utilization are provider secrets, and the right ring order depends on where the tenant's GPUs landed and which other tenants share the uplinks.</p>
<p>The paper quantifies the cost with a small testbed: a ring that happens to put many of its inter-host hops on the same oversubscribed link runs far slower than one that spreads them, and because tenants cannot see the topology they cannot pick the good ring. NCCL also decides once and keeps the choice for the job's lifetime, so a strategy that was good when the job started becomes bad when a neighbor arrives, and the provider has no handle to prioritize one tenant's collectives over another's.</p>
<p>Virtualization adds a second layer of blindness. NCCL discovers intra-host topology through sysfs to pick NVLink paths and the best NIC per GPU, and secure containers hide exactly that information, so even the intra-host strategy can be wrong.</p>""",
                "method_html": """<p><strong>Service architecture.</strong> MCCS runs as a trusted user-space process per host with access to all GPUs and NICs. Tenant applications link an MCCS shim that exposes the NCCL API (communicators, AllReduce, AllGather, streams) so it is a drop-in replacement; shim and service communicate through a shared-memory command queue and shared GPU buffers, so no kernel transition or copy is added. The service issues collective operations on the tenant's GPU buffers on the tenant's behalf.</p>
<p><strong>Proxy and transport engines.</strong> For each GPU, a proxy engine handles every communicator that includes that GPU. It decides the collective strategy (ring versus tree, how intra-host and inter-host rings are connected and ordered, topology-specific algorithms from research or proprietary ones) and drives intra-host channels such as NVLink and host shared memory directly. Inter-host communication is delegated to transport engines that serve multiple applications and can place each flow on a network path using source routing or policy-based routing, which is what makes provider-side traffic engineering possible.</p>
<p><strong>Dynamic reconfiguration.</strong> The provider can issue a reconfiguration command (tenants cannot). Because the command reaches different hosts at different times, applying it naively would have some ranks run the old ring and others the new one within the same collective. MCCS applies changes at collective-operation granularity using a synchronization protocol so all ranks switch between the same two operations, and it decouples data-path setup from communicator initialization so a switch costs little; when nothing changes, there is no overhead on the fast path.</p>
<p><strong>QoS and traffic engineering.</strong> With control over flow paths and over when operations are launched, the service can implement fair flow assignment across tenants, priority flow assignment that dedicates a path to a favored tenant, and fine-grained communication scheduling that interleaves tenants' bursts in time.</p>""",
                "method_diagrams": [
                    {"title": "Library model versus MCCS service model", "ascii": """ today (NCCL in tenant)                  MCCS
 +-----------------------+         +---------------------------+
 | tenant app            |         | tenant app  + MCCS shim   |
 |  NCCL: ring? tree?    |         |   ncclAllReduce(...) ---+ |
 |  topology unknown     |         +-------------------------|-+
 |  fixed at init        |            shared host/GPU memory |
 +----------+------------+         +-------------------------v-+
            | verbs                | MCCS service (provider)   |
            v                      |  proxy engine per GPU:    |
     cloud network (black box)     |   algorithm, ring order   |
                                   |  transport engines:       |
                                   |   flow -> path (src route)|
                                   |  reconfigure between ops  |
                                   +-------------+-------------+
                                                 v  knows topology, tenants
                                           cloud network"""},
                ],
                "results_html": """<p>The testbed has four hosts, each with two GPUs and two NICs rate-limited to 50 Gbps, behind Mellanox SN2100 switches wired as a two-leaf, two-spine topology with 50 Gbps inter-switch links, giving an oversubscription ratio of 2. Workloads are AllReduce and AllGather benchmarks from 8 MB to 512 MB and training traffic generated from GPT and VGG traces. A flow-level simulator scales the study to 768 GPUs with 200 Gbps links.</p>
<p>Joint optimization of ring configuration and flow assignment gives MCCS a <strong>1.6x speedup on the 4-GPU setup and 2.4x on the 8-GPU setup</strong> over NCCL on average across message sizes; optimizing only the algorithm is insufficient because ECMP flow collisions remain. In the multi-tenant training scenario (tenant A training VGG on 4 GPUs, tenants B and C fine-tuning GPT on 2 GPUs each), ECMP slows the three tenants by 18%, 22% and 14% versus fair flow assignment, and priority flow assignment for tenant A speeds its training by 13% over fair assignment and 34% over ECMP.</p>
<p>Reconfiguration is demonstrated by injecting a 75 Gbps background flow mid-job: MCCS switches the ring to avoid the congested direction with little disruption. Simulation at 768 GPUs with random and compact placements confirms the gains, with per-job scheduling computation under 1 ms for 32-GPU jobs.</p>""",
                "results_chart": {"title": "Collective bandwidth relative to NCCL (8 MB to 512 MB, average)", "unit": "x", "note": "Section 6.2: MCCS with ring configuration plus flow scheduling delivers 1.6x on the 4-GPU setup and 2.4x on the 8-GPU setup compared with NCCL.",
                                  "bars": [{"label": "NCCL", "value": 1.0}, {"label": "MCCS, 4-GPU setup", "value": 1.6}, {"label": "MCCS, 8-GPU setup", "value": 2.4}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The information needed to run collectives well in a cloud lives with the provider, so the implementation should too; the API can stay NCCL's.</li>
<li>Algorithm choice and flow placement must be optimized together; a good ring over colliding ECMP paths is still slow.</li>
<li>Reconfiguring a live collective is a consistency problem across ranks; doing it at operation boundaries keeps the fast path untouched.</li>
<li>Limitation: evaluated at small scale (8 GPUs, 50 Gbps) with simulation beyond; trust and isolation of a shared service process are discussed but not attacked.</li>
<li>Later systems keep the idea of runtime-adaptive collectives in the library itself (Theseus and PReCCL at SIGCOMM 2026).</li>
</ul>""",
            },
        },
        {
            "slug": "stellatrain",
            "title": "Accelerating Model Training in Multi-cluster Environments with Consumer-grade GPUs",
            "authors": "Hwijoon Lim et al. (KAIST, UC Irvine, VMware Research)",
            "url": "https://ina.kaist.ac.kr/projects/stellatrain/",
            "pdf": "https://ina.kaist.ac.kr/assets/bibliography/Stellatrain.pdf",
            "topics": ["training over WAN", "gradient compression"],
            "problem": "Academic groups train on consumer GPUs (an RTX 4090 gives 73% of an A100's training speed at a fifth of the price) spread across a lab cluster and a few rented cloud GPUs, connected by 1 to 10 Gbps LANs and a WAN of 100 Mbps to 1 Gbps. Consumer GPUs lack GPUDirect, so the CPU is on every transfer path, and at these bandwidths gradient exchange stalls the GPUs even with compression; asynchronous schemes converge slowly because of staleness.",
            "solution": "StellaTrain rebuilds the training pipeline around the CPU: a cache-aware threshold sparsifier picks top gradient blocks aligned to 64-byte cache lines, a CPU sparse optimizer applies only those updates, layers are transferred in the order the next iteration needs them with bounded partial staleness, and a controller using Bayesian optimization and Nelder-Mead picks batch size and compression rate for the currently measured bandwidth to minimize time-to-accuracy.",
            "key_result": "Up to 104x faster than PyTorch DDP under fluctuating inter-cluster bandwidth, 257.3x and 78.1x faster at 100 Mbps and 500 Mbps, and 64.5% lower cloud cost with 28.9% shorter training time when co-training on-premises and cloud GPUs (from the abstract).",
            "detail": {
                "problem_html": """<p>Datacenter training assumes NVLink inside the node and 100+ Gbps between nodes; compression and pipelining schemes from that world need at least 25 Gbps to be efficient. The setting here is different: a lab with RTX 3090, 3060 and 2080 servers on a 1 to 10 Gbps LAN, plus a handful of V100 cloud instances reachable over a WAN whose bandwidth, measured between CloudLab sites in Utah and Wisconsin, fluctuates between 50 Mbps and about 1 Gbps. Figure 2 of the paper shows that the model-size-over-batch-time ratio of common models lies far outside that bandwidth range.</p>
<p>Consumer GPUs do not support direct GPU-to-GPU transfers, so gradients must pass through the CPU anyway, and on consumer GPUs with small memory the optimizer and compression steps already take more than 43% of iteration time. Running them on the CPU naively is an order of magnitude slower; optimizing a ViT-B on a CPU took 17.2x longer than on an RTX 2080 Ti. Synchronous updates leave GPUs idle while gradients cross the WAN; asynchronous updates accumulate staleness that slows convergence.</p>
<p>There is also no single right configuration. Lower bandwidth calls for higher compression or larger batches, but both slow convergence per sample, so time-to-accuracy (TTA), the product of iteration speed and convergence speed, must be optimized directly and re-optimized as bandwidth changes.</p>""",
                "method_html": """<p><strong>CPU-offloaded pipeline with partial staleness.</strong> The GPU runs forward and backward passes; gradients are copied to the CPU, which compresses, exchanges and applies them. To keep the GPU busy, StellaTrain lets the next iteration start before all updates arrive: layers that the next forward pass touches first are transferred and applied first, and later layers may use parameters that are one step stale. This overlaps GPU compute with CPU work and with both LAN and WAN transfers, and frees GPU memory and cycles for the passes themselves.</p>
<p><strong>Cache-aware sparsification.</strong> Threshold-v sparsification selects gradient elements above a magnitude threshold without sorting. StellaTrain changes the unit of selection to 16-element blocks matching a 64-byte cache line: it picks the top k/16 blocks by cumulative magnitude and sends all 16 elements of each. An AIMD controller adjusts the threshold so the selected block count tracks the target. This raises CPU cache hit rates in the optimizer, giving up to 7.6x faster sparse optimization and 3.3x faster compression than the vanilla scheme, with marginal effect on convergence. Compressed gradients are stored in COO format.</p>
<p><strong>CPU sparse optimizer.</strong> Because only the selected blocks change, the optimizer touches only those parameters and their momentum terms. Together with the cache-aware layout this yields a 128x speedup in optimization at 99% compression, which is what makes CPU offload viable.</p>
<p><strong>Configuration controller.</strong> StellaTrain measures bandwidth continuously and chooses batch size and compression rate to minimize TTA, using Bayesian optimization over a convergence model and Nelder-Mead search over iteration speed. When WAN bandwidth drops, it moves to higher compression or larger batches; when it recovers, it moves back.</p>""",
                "method_diagrams": [
                    {"title": "StellaTrain pipeline on a consumer GPU node", "ascii": """GPU :  [fwd n][bwd n ]            [fwd n+1][bwd n+1]   <- never waits
         grads ->|                    ^ early layers updated first,
CPU :            [cache-aware sparsify][sparse optimizer]  late layers
                   top k/16 64B blocks   only touched params   1 step stale
LAN/WAN:           [send COO blocks ===== WAN 100 Mbps..1 Gbps =====>]
controller: bandwidth -> (batch size, compression rate) to minimize TTA
            Bayesian opt (convergence) + Nelder-Mead (iteration speed)"""},
                    {"title": "Hybrid cluster the system targets", "ascii": """on-prem cluster A (RTX 3090/3060/2080)   cloud (V100 x4)
   1-10 Gbps LAN, CPU on every path         10-40 Gbps
          \\___________ WAN 100 Mbps - 1 Gbps, fluctuating ______/"""},
                ],
                "results_html": """<p>Experiments use mixed consumer GPUs (RTX 4090, 3090, 2080 Ti) with V100 cloud instances, models ResNet152, ViT-Base-16 and Swin-B, and baselines PyTorch DDP, BytePS with compression and Espresso, all with heterogeneity-aware settings. Bandwidth between clusters is throttled to 100 Mbps, 500 Mbps and 1 Gbps, or replayed from measured WAN traces.</p>
<p>Under fluctuating WAN bandwidth StellaTrain reduces TTA by up to <strong>104x</strong> compared with PyTorch DDP. At fixed 100 Mbps and 500 Mbps the speedups are 257.3x and 78.1x. The gains come from the pipeline keeping GPUs busy and from the controller moving to aggressive compression and larger batches when bandwidth is scarce, while convergence per sample is only mildly affected.</p>
<p>For cost, the paper compares three configurations: six on-premises RTX GPUs alone, eight cloud V100s alone, and six RTX plus four V100 co-trained with StellaTrain. Co-training reduces cloud cost by 64.5% (FP32) and 45.1% (FP16) while also shortening training time by 28.9%. The paper notes that for FP32 a V100 is slower than an RTX 2080 Ti; datacenter GPUs win only in FP16.</p>""",
                "results_chart": {"title": "Time-to-accuracy speedup over PyTorch DDP in inter-cluster settings", "unit": "x", "note": "Abstract: 257.3x at 100 Mbps, 78.1x at 500 Mbps, and up to 104x under fluctuating WAN bandwidth traces.",
                                  "bars": [{"label": "100 Mbps", "value": 257.3}, {"label": "500 Mbps", "value": 78.1}, {"label": "Fluctuating WAN trace", "value": 104.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>When the CPU is unavoidably on the data path, make it the place where compression and optimization happen, and design those steps for cache lines rather than for GPUs.</li>
<li>Time-to-accuracy, not iteration time or GPU utilization, is the objective; batch size and compression rate must be re-tuned to the current bandwidth.</li>
<li>Bounded, layer-ordered staleness buys overlap without the convergence penalty of fully asynchronous training.</li>
<li>Limitation: results are for vision models at lab scale; LLM-scale models with optimizer states that do not fit in CPU memory are not addressed.</li>
<li>It is the one SIGCOMM 2024 ML paper aimed at small players rather than hyperscalers, and it anticipates geo-distributed training work such as GeoOrchestra (SIGCOMM 2026).</li>
</ul>""",
            },
        },
    ],
}
