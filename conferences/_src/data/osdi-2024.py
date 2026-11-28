CONF = {
    "conf": "osdi", "year": 2024, "name": "OSDI 2024",
    "full_name": "18th USENIX Symposium on Operating Systems Design and Implementation",
    "dates": "July 10 to 12, 2024, Santa Clara, CA",
    "url": "https://www.usenix.org/conference/osdi24/technical-sessions",
    "status": "held",
    "topics": ["LLM serving", "KV cache", "GPU scheduling", "LoRA serving", "training parallelism"],
    "summary_html": """<p>OSDI 2024 was the year large-model serving became a mainstream systems topic. Two full sessions, "Low-Latency LLM Serving" and "ML Scheduling", were devoted to inference, and the common thread was that the two phases of generating a response, the compute-heavy prefill of the prompt and the memory-bound decoding of tokens, interfere with each other when scheduled as one unit. The program attacked that interference from several directions: splitting the phases across GPU pools, chunking prefills, migrating running requests between instances, and managing the KV cache more selectively.</p>
<p>Standouts: <strong>DistServe</strong> split prefill and decoding across separate GPU pools and optimized for goodput; <strong>Sarathi-Serve</strong> kept them together but chunked prefills so decodes never stall; <strong>Llumnix</strong> live-migrated requests and their KV cache between serving instances to fight fragmentation and tail latency; <strong>ServerlessLLM</strong> attacked the checkpoint-loading cold start of serverless inference. <strong>InfiniGen</strong> prefetched only the KV entries the next layer will attend to, and <strong>Parrot</strong>, <strong>dLoRA</strong> and the <strong>VTC</strong> fair scheduler looked above the single request, at multi-request applications, many LoRA adapters and multi-tenant fairness.</p>
<p>Training-side work was thinner than serving but present: <strong>nnScaler</strong> let experts construct their own parallelization search spaces and found plans outside 3D parallelism, and Meta's MAST described global scheduling of training jobs across regions. Compared with earlier years the program was no longer about making DNN inference fast in general; almost every ML paper was specifically about transformers, autoregressive decoding and the KV cache.</p>""",
    "papers": [
        {
            "slug": "distserve",
            "title": "DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving",
            "authors": "Yinmin Zhong et al. (Peking University, UC San Diego, StepFun)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin",
            "pdf": "https://www.usenix.org/system/files/osdi24-zhong-yinmin.pdf",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "LLM serving systems ran prefill (processing the whole prompt) and decoding (producing one token per step) on the same GPUs, batched together. A long prefill stalls every decoding request sharing the batch, so latency targets for time-to-first-token and time-per-output-token fight each other, and operators over-provision to meet both.",
            "solution": "Run prefill and decoding on separate GPU pools, each with its own parallelism and batching strategy, and ship the KV cache of a finished prefill to a decoding GPU. An optimizer picks the resource split and parallelism per phase to maximize goodput, the request rate served within both latency targets.",
            "key_result": "Up to 7.4x more requests served within latency targets, or 12.6x tighter SLOs at the same rate, compared with state-of-the-art systems, while keeping over 90% of requests inside their SLOs (from the abstract).",
            "detail": {
                "problem_html": """<p>A chat request has two phases. <strong>Prefill</strong> reads the whole prompt at once; it is compute bound and its cost grows with prompt length. <strong>Decoding</strong> then emits one token per forward pass; each pass touches all the model weights and the growing KV cache but does little arithmetic, so it is memory-bandwidth bound.</p>
<p>Systems such as vLLM put both phases into the same continuous batch on the same GPUs. That causes <strong>prefill-decoding interference</strong>: when a new request's long prefill joins the batch, every decoding request in it waits for that pass to finish, so their time-per-output-token spikes. Conversely decoding requests dilute the batch for prefill. The two latency metrics users care about, time to first token (TTFT) and time per output token (TPOT), are coupled through one schedule.</p>
<p>The phases also want different parallelism. Prefill benefits from spreading one large matrix multiply across GPUs; decoding benefits from more replicas with small batches. A single deployment has to pick one configuration for both, which is wrong for at least one of them.</p>""",
                "method_html": """<p><strong>Disaggregation.</strong> DistServe assigns prefill and decoding to separate groups of GPUs. A request first runs its prefill on a prefill instance. The resulting KV cache for the prompt is transferred to a decoding instance, which continues generating tokens. The two pools never share a batch, so the interference disappears by construction.</p>
<p><strong>Per-phase parallelism.</strong> Because the pools are separate, each can use its own tensor and pipeline parallel degree and its own batching policy. The paper models the latency of each phase as a function of those knobs and of the request rate.</p>
<p><strong>Placement algorithm.</strong> Given the model, the hardware and the SLO targets (TTFT and TPOT), a search picks, for each phase, how many GPUs and which parallelism maximizes goodput: the number of requests per second that meet both targets. Two variants exist: one for clusters with high bandwidth between any nodes, and one that keeps a prefill instance and its decoding partner on the same node so the KV transfer stays on NVLink.</p>
<p><strong>KV cache transfer.</strong> The transfer cost is the price of disaggregation. The paper shows that for typical models and interconnects it is small relative to a decoding step, since the KV cache of one request is tens of megabytes and the link is tens of GB/s, and overlaps it with computation.</p>""",
                "method_diagrams": [
                    {"title": "Colocated serving versus DistServe", "ascii": """colocated (vLLM style)                DistServe
+---------------------------+          +------------+    KV    +-------------+
| GPU batch                 |          | prefill    | -------> | decoding    |
| [prefill A][dec B][dec C] |          | pool       |  cache   | pool        |
|   ^ long prefill stalls   |          | TP=2, big  |          | TP=1, many  |
|     B and C this step     |          | batches    |          | replicas    |
+---------------------------+          +------------+          +-------------+
TTFT and TPOT share one schedule        each phase tuned for its own SLO"""},
                    {"title": "Request timeline", "ascii": """prompt -> [prefill on P-pool] --KV--> [decode t1][t2][t3]... on D-pool
          |<---- TTFT ---->|             |<-TPOT->|
goodput = requests/sec with TTFT <= target AND TPOT <= target"""},
                ],
                "results_html": """<p>Evaluated on OPT models of 13B, 66B and 175B parameters on A100 GPUs, against vLLM and a DeepSpeed-based baseline, over three workloads with different SLO shapes: chatbot, code completion and summarization.</p>
<p>The headline from the abstract: DistServe serves up to <strong>7.4x more requests</strong> within the latency targets, or meets <strong>12.6x more stringent SLOs</strong> at the same request rate, while keeping over 90% of requests within their SLOs. The gains are largest on workloads whose TTFT and TPOT targets pull in opposite directions, which is exactly where colocated batching struggles.</p>""",
                "results_chart": {"title": "Goodput relative to vLLM (headline, abstract)", "unit": "x", "note": "Abstract: up to 7.4x higher rate within SLOs; the exact per-workload values are in Figure 8 of the paper.",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "DistServe (best case)", "value": 7.4}]},
                "results_ascii": """before: TPOT of decoding requests spikes whenever a prefill joins the batch
   TPOT |    /\\        /\\
        |___/  \\______/  \\____   -> SLO violations
after:  decoding pool never sees a prefill
   TPOT |_______________________  -> flat, under target""",
                "takeaways_html": """<ul>
<li>Prefill and decoding are different workloads; scheduling them together couples two latency metrics that should be independent.</li>
<li>Disaggregation trades a small KV-cache transfer for freedom to tune parallelism and batching per phase.</li>
<li>Goodput, not raw throughput, is the metric that matters for serving under SLOs.</li>
<li>The idea became standard: later serving systems (Mooncake, SGLang and vLLM's disaggregated mode) adopted prefill/decode separation.</li>
<li>Limitation: it needs enough GPUs to split, and the KV transfer relies on fast interconnects between pools.</li>
</ul>""",
            },
        },
        {
            "slug": "sarathi-serve",
            "title": "Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve",
            "authors": "Amey Agrawal et al. (Georgia Institute of Technology, Microsoft Research India)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/agrawal",
            "pdf": "https://www.usenix.org/system/files/osdi24-agrawal.pdf",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "Iteration-level batching mixes prefill and decode iterations on the same GPU. A prefill-prioritizing scheduler like Orca or vLLM runs a new prompt's full prefill as one iteration, so every decode in the batch stalls for that long iteration and time-between-tokens spikes; a decode-prioritizing scheduler avoids stalls but starves throughput. Larger batches, the main lever for throughput, make the stalls worse.",
            "solution": "Split each prefill into near-equal chunks sized to a per-iteration token budget, and build every iteration as a hybrid batch of all ongoing decodes plus at most one prefill chunk. Decodes never pause, iteration time is bounded and nearly independent of prompt length, and the uniform batches also remove most pipeline bubbles under pipeline parallelism.",
            "key_result": "2.6x higher serving capacity for Mistral-7B on one A100 and up to 3.7x for Yi-34B on two A100s compared with vLLM, and up to 5.6x with pipeline parallelism on Falcon-180B (from the abstract).",
            "detail": {
                "problem_html": """<p>Every request goes through a compute-bound <strong>prefill</strong> over the whole prompt and then a memory-bound <strong>decode</strong> that emits one token per forward pass. Batching barely helps prefill but is what makes decode efficient: the paper's profile of Mistral-7B on one A100 shows the cost of a linear layer for a single decode token is about the same as for 128 prefill tokens, so the GPU is mostly idle during small-batch decodes.</p>
<p>Iteration-level schedulers therefore want large batches, but the two phases interleave badly. Orca and vLLM are <strong>prefill-prioritizing</strong>: when a request arrives its entire prefill runs as one iteration, and every decode in the running batch waits. The paper shows Yi-34B on two A100s serving an arXiv summarization trace under vLLM with <strong>generation stalls lasting several seconds</strong>. A decode-prioritizing scheduler like FasterTransformer never admits new work until the batch drains, so it has low time-between-tokens (TBT) but poor throughput.</p>
<p>The same imbalance hurts <strong>pipeline parallelism</strong>, which is needed across commodity networks where tensor parallelism is too slow: micro-batches with a mix of long prefills and tiny decodes have very different execution times, so stages idle in pipeline bubbles.</p>""",
                "method_html": """<p><strong>Chunked prefills.</strong> A prompt of N tokens is processed over several iterations, each handling a chunk of roughly equal size. Attention for a chunk reads the KV cache of the already-processed prefix, so chunking costs a little extra KV-cache reading but produces exactly the same output. The chunk size is set by a <strong>token budget</strong>: the maximum number of tokens an iteration may process, chosen so that one iteration fits the TBT target.</p>
<p><strong>Stall-free batching.</strong> At each iteration the scheduler first admits all ongoing decodes (one token each), then fills the remaining token budget with the next chunk of a partially prefilled request, and only then with a new request's first chunk. Because the budget is fixed, iteration time is bounded regardless of how long the new prompt is, and decodes are never paused. The result is a hybrid batch whose decodes ride along almost for free on the compute-saturating prefill chunk.</p>
<p><strong>Choosing the budget.</strong> A small budget gives tight TBT but more iterations per prefill and lower arithmetic intensity; a large budget approaches the stall problem. The authors use the Vidur profiler and simulator to pick the budget that maximizes capacity for a given model, parallelism and SLO.</p>
<p><strong>Pipeline-friendly batches.</strong> Since every hybrid batch processes about the same number of tokens, micro-batches in a pipeline-parallel deployment take about the same time, which shrinks bubbles. The system is built on vLLM with paged chunked-prefill kernels on FlashAttention v2 and FlashInfer, and uses NCCL for tensor and pipeline communication.</p>""",
                "method_diagrams": [
                    {"title": "Iteration schedules: vLLM versus Sarathi-Serve", "ascii": """vLLM (prefill-prioritizing), new request R with a 4k-token prompt arrives
 iter: [dec A][dec B] [ prefill R: 4096 tokens        ] [dec A B R][dec..]
                      ^-- A and B stall for the whole prefill (TBT spike)

Sarathi-Serve, token budget = 512 per iteration
 iter: [dec A][dec B] [dec A B | R chunk 1 (510 tok)] [dec A B | R chunk 2]
       ... [dec A B | R chunk 8] [dec A B R] ...
       every iteration ~ budget tokens -> bounded time, no stall"""},
                    {"title": "Hybrid batch composition", "ascii": """token budget B
+----------------------------------------------------------+
| decode tokens (1 per running request) | prefill chunk    |
| admitted first                        | fills the rest   |
+----------------------------------------------------------+
prefill chunk attends to KV of prefix chunks already in cache"""},
                ],
                "results_html": """<p>Evaluated on Mistral-7B (one A100 80GB), Yi-34B (two A100s, TP-2), LLaMA2-70B (eight A40s, TP4-PP2) and Falcon-180B (TP4-PP2), on two traces built from the openchat_sharegpt4 and arxiv_summarization datasets, against vLLM and Orca. The metric is <strong>capacity</strong>: the highest request rate a replica sustains while the P99 TBT stays within an SLO, where the strict SLO is 5x and the relaxed SLO is 25x the uninterfered decode iteration time.</p>
<p>Sarathi-Serve raises capacity by <strong>2.6x for Mistral-7B</strong> and up to <strong>3.7x for Yi-34B</strong> over vLLM, and by up to <strong>5.6x for Falcon-180B</strong> under pipeline parallelism, where the uniform batches also remove bubbles. Gains are largest under the strict SLO, which is exactly where whole-prompt prefills cause the most violations. The overhead of chunking (extra KV reads, lower arithmetic intensity for small chunks) is measured as a modest increase in prefill time that is recovered by the extra batching.</p>""",
                "results_chart": {"title": "Serving capacity relative to vLLM (abstract)", "unit": "x", "note": "Abstract: 2.6x for Mistral-7B on one A100, up to 3.7x for Yi-34B on two A100s, up to 5.6x for Falcon-180B with pipeline parallelism; per-SLO breakdown in Figures 10 and 11.",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "Mistral-7B", "value": 2.6}, {"label": "Yi-34B", "value": 3.7}, {"label": "Falcon-180B (PP)", "value": 5.6}]},
                "results_ascii": """TBT of a decoding request
 vLLM:          ___|^^^^^^^^^|___|^^^^^^^|___   spikes = full prefills
 Sarathi-Serve: ___________________________   slightly higher floor, no spikes""",
                "takeaways_html": """<ul>
<li>Interference between prefill and decode is a scheduling problem; chunking the prefill to a fixed token budget bounds every iteration without changing model output.</li>
<li>Decodes are nearly free when attached to a compute-saturating prefill chunk, so hybrid batches get throughput and low TBT at once.</li>
<li>Chunked prefill became a standard feature in vLLM, SGLang and TensorRT-LLM and is the colocated alternative to DistServe-style disaggregation.</li>
<li>Limitation: the token budget must be tuned per model and hardware, and very small chunks lower prefill efficiency.</li>
</ul>""",
            },
        },
        {
            "slug": "serverlessllm",
            "title": "ServerlessLLM: Low-Latency Serverless Inference for Large Language Models",
            "authors": "Yao Fu et al. (University of Edinburgh, NTU Singapore)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/fu",
            "pdf": "https://www.usenix.org/system/files/osdi24-fu.pdf",
            "topics": ["LLM serving", "model loading"],
            "problem": "Serverless inference starts a model on demand, and for LLMs the cold start is dominated by fetching and loading a checkpoint of tens or hundreds of gigabytes: the paper measures 34 seconds to load OPT-30B into four GPUs and 84 seconds for LLaMA-2-70B into eight with PyTorch, before any token is produced. Caching checkpoints in host memory does not scale to LLM sizes, and keeping GPUs warm defeats the point of serverless.",
            "solution": "Use the large local storage of GPU servers as a checkpoint cache and make loading fast end to end: a loading-optimized checkpoint format read through a multi-tier SSD-to-DRAM-to-GPU pipeline, live migration of a running inference (by resending its tokens, not its KV cache) so a GPU with a local checkpoint can be freed, and a scheduler that places models where the estimated startup time is lowest.",
            "key_result": "Latency reduced by 10x to 200x across LLM inference workloads compared with state-of-the-art serverless systems; OPT-30B starts in 7.5 s versus 213 s for Ray Serve (from the abstract and Section 7.4).",
            "detail": {
                "problem_html": """<p>In a serverless GPU cluster a controller routes requests to nodes already running the model or asks a model-loading scheduler to start a new instance on a free GPU. Starting an instance means downloading the checkpoint from remote storage, deserializing it through SSD and DRAM, allocating GPU memory and copying tensors. Even from a local NVMe SSD this takes <strong>tens of seconds</strong> for LLMs, and remote downloads over a 100 Gbps link can add more than 20 seconds.</p>
<p>The standard fixes do not transfer to LLMs. Over-subscribing warm GPUs is too expensive for models that need several GPUs each. Caching checkpoints in host DRAM works for models of a few GB but LLM checkpoints easily exceed hundreds of GB. And placing requests only where a checkpoint is already local causes queuing behind long, unpredictable inferences, while preempting the running inference throws away its progress.</p>
<p>The authors observe that an 8-GPU server has 1 to 4 TB of DRAM and tens of TB of SSD, with PCIe 5.0 bandwidth of hundreds of GB/s to GPUs and about 60 GB/s from NVMe RAID, far more than the network. The problem is that no loader exploits that hierarchy, and no scheduler reasons about where checkpoints live.</p>""",
                "method_html": """<p><strong>Loading-optimized checkpoints.</strong> Checkpoints are converted into a format with sequential chunk-based layout and direct tensor addressing (an index of offsets per tensor and the GPU it belongs to), so the loader can read large contiguous ranges and place tensors without Python-side parsing. The multi-tier loader reads SSD chunks with direct I/O on many threads into pinned host memory and streams them to GPUs with DMA, pipelining the tiers. Each step is measured in the breakdown: bulk reading 1.2x, direct I/O 2.1x, multi-threading 2.3x, pinned memory 1.4x, plus pipelining.</p>
<p><strong>Live migration of inference.</strong> When a request for model B should start on a server whose GPU is running model A, but B's checkpoint is local there, ServerlessLLM migrates A instead of waiting or killing it. Migration sends only the <strong>tokens</strong> generated so far to a destination server, which recomputes A's KV cache from them (a prefill), while the source keeps generating; a final short round sends the remaining tokens so the user sees a minimal pause. Token transfer is tiny compared with moving the KV cache.</p>
<p><strong>Startup-time-optimized scheduling.</strong> The cluster scheduler keeps the locality status of every checkpoint on every server (GPU, DRAM, SSD, remote) and cost models estimating load time from each tier and migration time. For a new request it picks the server minimizing estimated time to first inference, choosing among loading locally, loading remotely, migrating a running model, or preempting, instead of purely availability-driven or purely locality-driven placement.</p>""",
                "method_diagrams": [
                    {"title": "Checkpoint loading pipeline on a GPU server", "ascii": """remote store --(only on first use)--> local SSD cache
                                        |  chunked, sequential layout
                                        |  direct I/O, many threads
                                        v
                                   pinned DRAM ---DMA, per-GPU PCIe---> GPU 0
                                   (pipelined)  ---DMA---------------> GPU 1
loader: tensor index gives offset + size + target GPU, no deserialization"""},
                    {"title": "Live migration frees a GPU that holds the wanted checkpoint", "ascii": """server 1: GPU runs model A (long chat), SSD/DRAM holds checkpoint B
server 2: GPU idle, has checkpoint A locally
request for B arrives
  1. scheduler: start B on server 1 (fast local load), move A to server 2
  2. server 1 sends A's tokens so far ----> server 2 recomputes KV (prefill)
  3. short final round: remaining tokens  -> server 2 continues decoding
  4. server 1 loads B from local DRAM/SSD -> first token for B"""},
                ],
                "results_html": """<p>Two testbeds: a server with 8 NVIDIA A5000 GPUs, 1 TB DRAM, NVMe and SATA RAID-0 arrays for the loader microbenchmarks, and a cluster of servers with 4 A40 GPUs each for scheduling and end-to-end runs. Models are OPT-6.7B, 13B and 30B replicated as 32, 16 and 8 instances, with request traces built from GSM8K and ShareGPT. Baselines are the PyTorch and Safetensors loaders, the Shepherd and Serverless schedulers, and Ray Serve, Ray Serve with a local SSD cache, and KServe for the full system.</p>
<p>The loader reaches throughput close to the storage limits, and the locality-aware scheduler avoids the queuing latency that a locality-blind scheduler suffers (up to 1.86x higher P99 for GSM8K at medium load). End to end, <strong>OPT-30B starts in 7.5 seconds</strong> with ServerlessLLM against 213 seconds for Ray Serve and 199.2 seconds for Ray Serve with cache, a 28x gap; even with a 100 Gbps network Ray Serve would remain 4.7x slower. Across workloads the abstract reports <strong>10x to 200x</strong> lower latency than state-of-the-art serverless systems.</p>""",
                "results_chart": {"title": "OPT-30B model startup latency (Section 7.4)", "unit": "s", "note": "Section 7.4: ServerlessLLM 7.5 s, Ray Serve 213 s, Ray Serve with local cache 199.2 s on the A40 cluster testbed.",
                                  "bars": [{"label": "Ray Serve", "value": 213}, {"label": "Ray Serve + cache", "value": 199.2}, {"label": "ServerlessLLM", "value": 7.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>For LLMs the serverless cold start is a storage-hierarchy problem: the bytes are usually nearby, the loader and scheduler just did not use the fast tiers.</li>
<li>Migrating an inference by resending its tokens and recomputing the KV cache is cheap and makes checkpoint locality a schedulable resource.</li>
<li>The loader and format became the open-source ServerlessLLM project and influenced later autoscaling work such as BlitzScale (OSDI 2025), which loads parameters over the GPU network instead.</li>
<li>Limitation: gains depend on checkpoints being cached on local SSDs; a first-time model still pays the remote download.</li>
</ul>""",
            },
        },
        {
            "slug": "infinigen",
            "title": "InfiniGen: Efficient Generative Inference of Large Language Models with Dynamic KV Cache Management",
            "authors": "Wonbeom Lee et al. (Seoul National University)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/lee",
            "pdf": "https://www.usenix.org/system/files/osdi24-lee.pdf",
            "topics": ["KV cache", "LLM serving"],
            "problem": "For long outputs and large batches the KV cache outgrows GPU memory, so offloading systems like FlexGen keep it in CPU memory and pull it over PCIe for every attention layer, which dominates decode time. Compressing the cache by evicting tokens (H2O) or quantizing it loses accuracy, and the eviction is permanent, so a token dropped early can never be attended to again.",
            "solution": "Keep the full KV cache in CPU memory but prefetch only the entries the next layer will actually attend to. While layer i-1 runs, InfiniGen rehearses layer i's attention with a partial query weight and a partial key cache, skewed offline so that a few channels carry most of the attention signal, and fetches just the tokens with high speculated scores.",
            "key_result": "Up to 3.00x faster than prior KV cache management methods on an offloading-based system, with substantially better model accuracy (from the abstract).",
            "detail": {
                "problem_html": """<p>The KV cache stores the keys and values of every previous token for every layer. Its size grows linearly with sequence length and batch size, and for long generation it quickly exceeds the model weights. Offloading-based serving systems (FlexGen, DeepSpeed, CUDA unified memory) keep it in CPU DRAM and copy the layer's cache to the GPU before attention; with hundreds of GB moving over PCIe 3.0 or 4.0 this transfer, not the arithmetic, sets the decode time. Prefetching the next layer's full cache hides only part of it.</p>
<p>The alternative is to shrink the cache. H2O keeps a fixed budget of "heavy hitter" and recent tokens and discards the rest; quantization packs the cache into fewer bits. Both degrade accuracy as the budget tightens, and eviction is irreversible: a token that matters again later has already been deleted. Their speedups also saturate, because the budget is fixed per layer even though the paper shows attention is very concentrated in some layers and diffuse in others.</p>""",
                "method_html": """<p><strong>Offline skewing.</strong> Attention scores are dot products of queries and keys. InfiniGen multiplies the query and key projection weights by an orthogonal matrix from an SVD of representative queries, so the product is unchanged but a small number of channels become much larger than the rest. Those channels alone are enough to predict which tokens will have high attention.</p>
<p><strong>Speculative prefetch across layers.</strong> During prefill InfiniGen produces <strong>partial weights</strong> (the skewed query weight restricted to the important channels) for every layer and keeps a <strong>partial key cache</strong> (the same channels of every token's key) on the GPU. During decode, while layer i-1 computes, it takes layer i-1's attention input, applies layer i's partial query weight, and computes approximate attention scores against layer i's partial key cache. Tokens whose speculated score is within a threshold (alpha) of the maximum are selected, and only their full keys and values are fetched from CPU memory for layer i.</p>
<p><strong>Dynamic budget.</strong> The number of selected tokens varies per layer and per step, so concentrated layers fetch very little and diffuse layers fetch more, using only the PCIe bandwidth the model really needs. On average fewer than 10% of KV entries are fetched, with a cap of 20% per layer.</p>
<p><strong>KV cache pool.</strong> If CPU memory is capped, a pool manager evicts entries that are rarely selected using a counter-based policy (counts halved on saturation), which the paper finds better than FIFO and cheaper than LRU, and keeps the GPU-side partial key cache consistent.</p>""",
                "method_diagrams": [
                    {"title": "Speculating layer i's attention while layer i-1 runs", "ascii": """GPU                                       CPU memory
layer i-1: [attn input x] ----------+      full KV cache, all layers
     |                               |      (keys + values of all tokens)
     |  x * partialWq(i) * partialK(i)^T      ^
     |  -> approx scores -> top tokens T       | fetch only tokens in T
     v                                         |   (layer i)
layer i:   attention over fetched K,V(T) <-----+
partialK(i): few skewed channels of every token's key, kept on GPU"""},
                    {"title": "Offline skewing of query and key weights", "ascii": """Q = x Wq,  K = x Wk,  scores = Q K^T
pick orthogonal A from SVD of sample queries
Q~ = Q A,  K~ = K A   ->  Q~ K~^T = Q K^T   (same scores)
but a few columns of Q~, K~ hold most of the magnitude
-> compare only those columns to predict important tokens"""},
                ],
                "results_html": """<p>Implemented on FlexGen and evaluated on OPT-6.7B, 13B and 30B and Llama-2 7B and 13B on a workstation with one RTX A6000 (48 GB), a Xeon Gold 6136 and 96 GB of DDR4 over PCIe 3.0 x16. Baselines are two offloading environments, CUDA UVM and FlexGen, combined with two cache-reduction methods, H2O (20% budget) and INT4 quantization. Accuracy is measured on five few-shot tasks from lm-evaluation-harness and on WikiText-2 and PTB perplexity; speed on PG-19 samples.</p>
<p>At a relative KV cache size under 10%, InfiniGen keeps accuracy close to the full-cache model while H2O and quantization drop noticeably; the paper reports up to a <strong>32.6 percentage point</strong> accuracy advantage. On OPT-13B with 1920 input and 128 output tokens at batch 20, InfiniGen is 1.63x to 32.93x faster than the baselines (UVM thrashes because the working set exceeds GPU memory), and <strong>up to 3.00x faster</strong> than the prior KV management methods; its gains grow with model size, sequence length and batch size where the compression baselines saturate.</p>""",
                "results_chart": {"title": "Speedup over prior KV cache management (abstract)", "unit": "x", "note": "Abstract: up to 3.00x over prior KV cache management methods (H2O, quantization) on an offloading-based system; per-batch-size curves in Figure 15.",
                                  "bars": [{"label": "H2O / INT4 on FlexGen", "value": 1.0}, {"label": "InfiniGen (best case)", "value": 3.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>You do not have to shrink the KV cache to avoid moving it: keep everything in CPU memory and fetch what the next layer needs.</li>
<li>Cross-layer speculation works because attention inputs change slowly between adjacent layers and skewing makes a handful of channels predictive.</li>
<li>Later sparse-attention and KV-offloading systems (Quest, ShadowKV, and the OSDI 2026 offloading papers) build on the same observation that per-step attention is sparse but which tokens matter changes.</li>
<li>Limitation: evaluated on a single consumer-class GPU over PCIe 3.0; the speculation adds GPU-side work and the skewing is per model.</li>
</ul>""",
            },
        },
        {
            "slug": "llumnix",
            "title": "Llumnix: Dynamic Scheduling for Large Language Model Serving",
            "authors": "Biao Sun et al. (Alibaba Group)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/sun-biao",
            "pdf": "https://www.usenix.org/system/files/osdi24-sun-biao.pdf",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "A deployment runs many model instances behind a dispatcher that assigns each request once, at arrival, when its output length and memory need are unknown. As requests grow they collide: instances run out of KV memory and preempt requests (recomputing their cache), free memory is fragmented across instances while requests queue, and there is no way to isolate or prioritize. In the paper's measurement P99 per-token latency is 3.8x the median and 70% of it is preemption loss.",
            "solution": "Treat requests like OS threads that can be context-switched between GPUs: Llumnix live-migrates a request and its KV cache between instances with near-zero downtime, and a global scheduler uses one load-balancing rule over a per-request 'virtual usage' to express load balancing, de-fragmentation, priority and auto-scaling with the same mechanism.",
            "key_result": "P99 first-token latency improved by up to 15x and P99 per-token latency by up to 2x versus INFaaS on 16 LLaMA-7B instances, high-priority requests 1.5x faster, and up to 36% cost saving at similar tail latency (abstract and Section 6).",
            "detail": {
                "problem_html": """<p>Production LLM services run a fleet of instances, each with an engine like vLLM doing continuous batching and paged KV allocation. The cross-instance layer is still a generic dispatcher: pick an instance when the request arrives and never revisit. But the resource a request needs is its KV cache, which grows token by token to a size nobody knows in advance (several GB for a long LLaMA-2-13B sequence).</p>
<p>Three failure modes follow. <strong>Preemption</strong>: when an instance's memory fills, vLLM evicts a request and later recomputes its cache; serving LLaMA-7B on an A10 at 62% average memory load still preempted 8% of requests, and a P99 request lost 50 seconds to two preemptions. <strong>Fragmentation</strong>: with four instances the cluster often had enough total free memory for the queued requests, but no single instance did, so they waited. <strong>No differentiation</strong>: an interactive request and a batch job share the same queue and the same contention.</p>
<p>Fixing any of these needs the ability to move a running request, which existing systems lack because moving its KV cache naively pauses generation for a time proportional to sequence length.</p>""",
                "method_html": """<p><strong>Live migration of requests.</strong> Llumnix copies a request's KV blocks from the source to the destination instance in stages while the source keeps decoding. Each stage copies the blocks produced since the previous stage; because a decode step adds only one token's worth of blocks, the final stage, during which the request is actually paused, is tiny and constant regardless of sequence length. If the destination runs out of memory or the request finishes mid-migration, the migration is simply aborted. Transfers use Gloo between engine processes.</p>
<p><strong>Distributed scheduling architecture.</strong> A global scheduler decides dispatching, migration and scaling using coarse per-instance load reports, while a per-instance <strong>llumlet</strong> wraps the engine, computes the instance's load, executes migrations and enforces local priority. This keeps the global decision cheap and lets migrations run continuously without a central bottleneck.</p>
<p><strong>Virtual usage.</strong> Every scenario is reduced to a load-balancing rule by letting the scheduler define a request's virtual memory usage: a request queued at the head of line counts its demand as if allocated (so the instance looks overloaded and others attract new work: de-fragmentation); a high-priority request is given an inflated usage so the instance appears full and gets headroom (isolation); an instance being drained for scale-down shows infinite usage. The scheduler then migrates requests from the most loaded to the least loaded instances. Load is measured as <strong>freeness</strong>, roughly how many more decode steps the instance can run with its current batch.</p>
<p><strong>Auto-scaling.</strong> The same freeness metric triggers adding instances when it falls below a threshold and draining instances (migrating their requests away) when it rises above another, so capacity follows load without killing requests.</p>""",
                "method_diagrams": [
                    {"title": "Llumnix architecture", "ascii": """                 +------------------+
 requests -----> | global scheduler |  dispatch / migrate / scale decisions
                 +--------+---------+  from per-instance load (freeness)
                          | load reports, commands
        +-----------------+------------------+
        v                                    v
 +-------------+   KV blocks (staged)   +-------------+
 | llumlet     | ---------------------> | llumlet     |
 | vLLM engine |   request R migrates   | vLLM engine |
 | GPU inst 0  |                        | GPU inst 1  |
 +-------------+                        +-------------+"""},
                    {"title": "Staged KV migration keeps downtime constant", "ascii": """source keeps decoding R:  t0 ........ t1 ...... t2 .. t3
stage 1: copy blocks[0:t0]        (large, overlapped with decoding)
stage 2: copy blocks[t0:t1]       (smaller)
stage 3: copy blocks[t1:t2]       (a few blocks)
final:   pause R, copy blocks[t2:t3] (one or two blocks), resume on dest
downtime ~ final stage only, independent of sequence length"""},
                ],
                "results_html": """<p>Testbed: a 16-GPU cluster of four Alibaba Cloud VMs, each with four NVIDIA A10 (24 GB) GPUs, serving 16 LLaMA-7B instances on a vLLM-based engine. Traces use ShareGPT and BurstGPT length distributions mixed into short, medium and long variants with Poisson and Gamma arrivals. The main baseline is INFaaS++, an enhanced version of the INFaaS scheduler with load-aware dispatch; round-robin dispatch is also shown.</p>
<p>Migration itself causes near-zero downtime for the moved request and near-zero slowdown for others. Against INFaaS++, Llumnix cuts <strong>P99 prefill (first-token) latency by up to 15x</strong> and mean prefill latency by 7.7x through de-fragmentation, and <strong>P99 decode latency by up to 2x</strong> by avoiding preemptions, reducing preemption loss by 70.4% on average. High-priority requests see up to 1.5x lower latency while normal requests slow by at most 4.5%. With auto-scaling, Llumnix reaches similar P99 latency to INFaaS++ with <strong>36% fewer instance-hours</strong>.</p>""",
                "results_chart": {"title": "Improvement over INFaaS++ (Section 6 key findings)", "unit": "x", "note": "Section 6 summary: up to 15x P99 and 7.7x mean prefill latency, up to 2x P99 decode latency, up to 1.5x for high-priority requests, on 16 LLaMA-7B instances.",
                                  "bars": [{"label": "P99 prefill latency", "value": 15.0}, {"label": "Mean prefill latency", "value": 7.7}, {"label": "P99 decode latency", "value": 2.0}, {"label": "High-priority latency", "value": 1.5}]},
                "results_ascii": """free KV memory per instance (4 instances, same total)
 before:  [####    ] [#####   ] [###     ] [##      ]  queued request needs
          each has too little                           [######] -> waits
 after:   [########] [##      ] [#       ] [        ]  migrations consolidate
          fits here ^                                   -> starts immediately""",
                "takeaways_html": """<ul>
<li>Request placement for LLMs cannot be decided once; the resource a request needs is only revealed as it runs, so rescheduling must be a first-class mechanism.</li>
<li>Staged KV migration makes moving a live request cheap enough to use continuously, not just for failures.</li>
<li>One abstraction (virtual usage plus load balancing) covers de-fragmentation, isolation, priority and scaling; policies become a few rules.</li>
<li>Llumnix is open source and the migration idea reappears in later work on disaggregated and multi-instance serving.</li>
<li>Limitation: evaluated with a single 7B model on 24 GB GPUs; migration over PCIe and Ethernet with much larger KV caches is costlier.</li>
</ul>""",
            },
        },
        {
            "slug": "nnscaler",
            "title": "nnScaler: Constraint-Guided Parallelization Plan Generation for Deep Learning Training",
            "authors": "Zhiqi Lin et al. (University of Science and Technology of China, Microsoft Research, xAI, BaseBit Technologies)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/lin-zhiqi",
            "pdf": "https://www.usenix.org/system/files/osdi24-lin-zhiqi.pdf",
            "topics": ["training parallelism", "LLM training"],
            "problem": "Automatic parallelization systems search a handcrafted space (data, tensor and pipeline parallelism and their combinations, as in Megatron-LM, DeepSpeed and Alpa). The paper shows that space excludes plans that matter for real models: Swin Transformer's huge activation tensors force wide tensor parallelism, T5's large embedding tables and AlphaFold2's three forward passes per backward pass fit none of the standard schedules.",
            "solution": "Expose the building blocks of any plan as three primitives, op-trans (how an operator is partitioned), op-assign (which device each piece runs on) and op-order (the order of pieces on a device), and let domain experts add constraints that cut the space to a tractable region. Existing spaces become special cases, and new ones can be composed in a few lines.",
            "key_result": "Plans found in new search spaces are up to 3.5x faster than DeepSpeed, Megatron-LM and Alpa on Swin Transformer, T5 and AlphaFold2 (from the abstract).",
            "detail": {
                "problem_html": """<p>Training a large model means choosing a <strong>parallelization plan</strong>: how to split every operator across GPUs and in what order to run the pieces. Megatron-LM hard-codes 3D parallelism; Alpa generalizes it to a two-level search of intra- and inter-operator parallelism. Both are search spaces designed by hand, and automatic systems can only find plans inside them.</p>
<p>The authors show the spaces are too small. Swin Transformer's first layers have activation tensors of about 21 GB for a 5B model, so Megatron-LM and Alpa must use 8-way tensor parallelism just to fit, paying heavy communication. T5 has large embedding tables that are badly served by uniform layer-wise splitting. AlphaFold2 runs three forward passes before one backward pass, so a standard pipeline schedule does not apply. In each case a better plan exists but no existing system can express it, let alone find it.</p>
<p>Fully general search (every operator partitioned any way, placed anywhere, in any order) is unbounded. The missing piece is a way for an expert to say which part of that space is worth searching.</p>""",
                "method_html": """<p><strong>Three primitives.</strong> nnScaler describes any plan with <code>op-trans(op, algo, n)</code>, which transforms an operator into n partitioned sub-operators using a partition algorithm (split a dimension, replicate, recompute); <code>op-assign</code>, which maps each sub-operator to a device; and <code>op-order</code>, which fixes the execution order of sub-operators sharing a device. Data, tensor and pipeline parallelism, ZeRO-style sharding and recomputation are all expressible as patterns over these primitives, so nnScaler can reproduce Megatron-LM's and Alpa's spaces as policies.</p>
<p><strong>Constraints.</strong> To avoid combinatorial explosion, experts attach constraints to primitives, for instance "only split evenly into 2, 4, 8 or 16 pieces", "partition all transformer layers the same way", or "these operators must stay on one device". Constraints define a search space; a search policy (which may reuse Alpa's algorithm) explores it. The paper's point is that writing a new space is a small amount of code rather than a new system.</p>
<p><strong>New plans discovered.</strong> <strong>Coshard</strong> partitions an operator into pieces that run <em>sequentially on the same device</em> with recomputation, halving the peak activation memory of Swin Transformer's early layers; this lets tensor parallelism drop from 8-way to 4-way and cuts communication. Two further spaces give a plan for T5's embedding tables and one for AlphaFold2's multi-forward structure, each outside the 3D or Alpa spaces.</p>
<p><strong>Compilation and runtime.</strong> nnScaler is built on PyTorch: it traces the model into a graph, applies the chosen plan (transformations, placement, ordering), inserts the needed communication, and generates per-device programs. Recompute is expressed as a transformation whose materialization is deferred to compile time. The system has been used to develop and train models inside Microsoft.</p>""",
                "method_diagrams": [
                    {"title": "From a plan description to per-device programs", "ascii": """model graph  --op-trans-->  partitioned sub-ops  --op-assign-->  device map
   (A, B, C)      split/replicate     A1 A2 B1 B2 C         A1,B1->GPU0 ...
                  /recompute                                A2,B2->GPU1
                                        --op-order-->  per-device sequences
constraints: "even splits of 2/4/8", "layers identical", "keep C on GPU0"
search policy explores only the constrained space -> plan -> codegen"""},
                    {"title": "Coshard: partition within one device to cut peak activation memory", "ascii": """tensor parallel (TP=8):          Coshard + TP=4:
 GPU0..7 each hold 1/8 of A        GPU0..3 each hold 1/4 of A, but run it
 all-reduce across 8 GPUs          as two halves A1 then A2 sequentially,
                                   recomputing A1 in backward
 peak act = act/8 per GPU          peak act = act/8 per GPU, half the GPUs
 heavy communication               less communication, same memory"""},
                ],
                "results_html": """<p>Evaluated on DGX-2 clusters of 32 NVIDIA V100 32 GB GPUs (16 per server over NVLink, 8 x 100 Gbps InfiniBand between servers), with an additional study on commodity DGX-1 servers with a single 100 Gbps adapter. Models are Swin Transformer, T5 and AlphaFold2 at several sizes. Baselines are Megatron-LM, DeepSpeed (with ZeRO stage 3 and ZeRO-Offload) and Alpa, whose search algorithm was reimplemented as an nnScaler policy for a side-by-side comparison.</p>
<p>On Swin Transformer the baselines are forced into pure tensor parallelism or offloading because the activations do not fit, while nnScaler's Coshard plan on the first four layers lowers the parallel degree and wins; across the three models the new plans reach <strong>up to 3.5x higher training throughput</strong> than the best baseline. The paper also shows that constrained spaces keep search time practical and that the same framework reproduces the baselines' own plans when restricted to their spaces.</p>""",
                "results_chart": {"title": "Training throughput speedup over existing systems (abstract)", "unit": "x", "note": "Abstract: up to 3.5x over DeepSpeed, Megatron-LM and Alpa on Swin Transformer, T5 and AlphaFold2; per-model numbers in Figures 7 to 9.",
                                  "bars": [{"label": "Best of Megatron-LM / DeepSpeed / Alpa", "value": 1.0}, {"label": "nnScaler (best case)", "value": 3.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Parallelization search spaces are design decisions, not laws; the best plan for a non-standard model is often outside 3D parallelism.</li>
<li>Three primitives (transform, assign, order) plus expert constraints are enough to express existing systems and new plans alike.</li>
<li>Coshard shows that trading recompute for lower parallel degree can beat adding GPUs to a tensor-parallel group.</li>
<li>nnScaler is open source from Microsoft and the primitive-based view influenced later planners for heterogeneous MoE pipelines.</li>
<li>Limitation: someone still has to write good constraints; the system makes expert knowledge cheap to encode, not unnecessary.</li>
</ul>""",
            },
        },
        {
            "slug": "dlora",
            "title": "dLoRA: Dynamically Orchestrating Requests and Adapters for LoRA LLM Serving",
            "authors": "Bingyang Wu et al. (Peking University, Shanghai AI Lab)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/wu-bingyang",
            "pdf": "https://www.usenix.org/system/files/osdi24-wu-bingyang.pdf",
            "topics": ["LoRA serving", "LLM serving"],
            "problem": "Serving many LoRA fine-tunes of one base model means choosing between merged inference (fold one adapter into the weights, fast but one adapter per batch) and unmerged inference (batch requests of different adapters, flexible but with extra adapter compute). Neither is best for all request mixes, and across replicas the autoregressive, variable-length requests create load imbalance even when dispatch is uniform.",
            "solution": "Switch dynamically between merged and unmerged mode per worker using a credit-based batching algorithm with tuned thresholds, and at the cluster level co-migrate requests (with their KV cache) and adapters between replicas, proactively by workload-aware placement and reactively when imbalance appears.",
            "key_result": "Up to 57.9x and 26.0x higher throughput than vLLM and HuggingFace PEFT under an SLO, and up to 1.8x lower average latency than the concurrent S-LoRA (from the abstract).",
            "detail": {
                "problem_html": """<p>LoRA fine-tuning adds a pair of low-rank matrices to the linear layers of a frozen base model, so hundreds of specialized models share one set of base weights. A serving system can run a request in <strong>merged</strong> mode, adding the adapter into the base weights so the forward pass is exactly the base model's cost, or in <strong>unmerged</strong> mode, computing the base GEMM for a batch of requests plus a separate small GEMM per adapter, which allows requests of different adapters in one batch.</p>
<p>The paper's first observation is that unmerged batching is not always better: when traffic is skewed to one adapter, the extra adapter GEMMs are pure overhead compared with merged inference; when traffic is diverse, merged mode forces tiny per-adapter batches. Which is better changes with the request mix over time.</p>
<p>The second observation is cluster-level. Replicas receive requests round-robin or by adapter, but because outputs have unpredictable lengths, some replicas end up with many long-running requests while others idle; replaying an Azure function trace onto eight replicas shows large queuing on a few replicas. Adapters are also pinned to replicas, so a burst for one adapter cannot spread.</p>""",
                "method_html": """<p><strong>Dynamic cross-adapter batching.</strong> Each worker keeps the base model and a set of adapters in GPU memory. It runs in merged mode while requests concentrate on one adapter, and <strong>unmerges</strong> (subtracts the adapter back out) to batch across adapters when the mix becomes diverse. Merging and unmerging cost a few matrix additions, so switching too often wastes time; dLoRA tunes a switching threshold from the observed request pattern.</p>
<p><strong>Credit-based batch generator.</strong> To keep requests of less popular adapters from starving while merged mode favors the dominant adapter, each adapter accumulates credits while its requests wait; the generator forms batching plans that maximize efficiency subject to the credits, so fairness across adapters is preserved.</p>
<p><strong>Request-adapter co-migration.</strong> A global controller places adapters on replicas with a workload-aware placement (popular adapters replicated, memory respected). At runtime it monitors queueing and, when a replica is overloaded, migrates requests together with their KV cache and, if needed, the adapter itself to an underloaded replica. Because both the requests and the adapter move, the destination does not need the adapter preloaded. The migration decision is formulated as an optimization over the predicted load of replicas.</p>
<p>dLoRA is implemented on top of vLLM with CUDA kernels for the unmerged adapter computation and Ray for the cluster layer.</p>""",
                "method_diagrams": [
                    {"title": "Merged versus unmerged inference and dynamic switching", "ascii": """merged (one adapter a):   y = (W + B_a A_a) x        base cost only
unmerged (adapters a,b):  y = W [x_a x_b] + [B_a A_a x_a | B_b A_b x_b]
                          base GEMM over the whole batch + small GEMMs

worker state machine (credit-based, threshold tuned per pattern):
  skewed traffic  ----merge a---->  MERGED(a)
  diverse traffic <---unmerge a---  UNMERGED"""},
                    {"title": "Cluster-level request-adapter co-migration", "ascii": """           +------------------------------+
           | global controller            |
           | placement + load monitoring  |
           +------+----------------+------+
                  |                |
  replica 0 (overloaded)   replica 1 (idle)
  [req1 adapter a]--KV cache + adapter a-->[req1 adapter a]
  [req2 adapter a]                          continues decoding here
  [req3 adapter b]"""},
                ],
                "results_html": """<p>Evaluated with Llama-2 7B, 13B and 70B base models and 128 LoRA adapters each, driving requests from two Azure function traces (MAF1, MAF2) with ShareGPT-like lengths. The metric is maximum throughput under an SLO on average latency per output token (0.5 s, about 10x a single decode iteration). Baselines are vLLM with a uniform allocation of adapters to replicas and HuggingFace PEFT; the cluster experiments run on 8 NVIDIA A800 80 GB GPUs.</p>
<p>With 128 Llama-2-7B adapters, where everything fits in memory, dLoRA improves throughput by up to 10.6x over vLLM and 11.5x over PEFT because the baselines cannot batch across adapters; with 13B and 70B, where the baselines must swap adapters, the gap grows to <strong>57.9x over vLLM and 26.0x over PEFT</strong>. Against S-LoRA, a concurrent system with unmerged batching only, dLoRA achieves up to 1.8x lower average latency. Ablations show dynamic switching beats both merged-only and unmerged-only, and co-migration beats round-robin dispatch by 3.6x under the SLO.</p>""",
                "results_chart": {"title": "Throughput under SLO relative to vLLM (abstract)", "unit": "x", "note": "Abstract: up to 57.9x over vLLM (uniform allocation) and 26.0x over HuggingFace PEFT on Llama-2 with 128 adapters; per-model results in Figure 9.",
                                  "bars": [{"label": "vLLM (uniform allocation)", "value": 1.0}, {"label": "dLoRA (best case)", "value": 57.9}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Merged and unmerged LoRA inference are both right some of the time; the serving system should switch between them as the request mix changes.</li>
<li>Credits keep dynamic batching from starving rare adapters, which is the fairness cost of favoring the popular one.</li>
<li>Autoregressive length variance makes any static dispatch imbalanced; moving requests with their KV cache fixes it after the fact.</li>
<li>Multi-LoRA serving became a standard feature of vLLM and SGLang, following S-LoRA and dLoRA.</li>
<li>Limitation: the huge headline speedups are against baselines that swap adapters; against S-LoRA the gain is 1.8x in latency.</li>
</ul>""",
            },
        },
        {
            "slug": "parrot",
            "title": "Parrot: Efficient Serving of LLM-based Applications with Semantic Variable",
            "authors": "Chaofan Lin et al. (Shanghai Jiao Tong University, Microsoft Research)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/lin-chaofan",
            "pdf": "https://www.usenix.org/system/files/osdi24-lin-chaofan.pdf",
            "topics": ["LLM serving", "LLM applications"],
            "problem": "Agents and copilots issue many dependent LLM requests to finish one task, but public LLM services only see a stream of independent, request-level API calls. The service cannot tell that one request's output feeds another, that twenty requests share a long prompt prefix, or that a request is on a latency-critical path versus a throughput-oriented batch, so it optimizes each request alone and the application's end-to-end time suffers.",
            "solution": "Add one abstraction to the API, the Semantic Variable, which marks the inputs and outputs of a prompt and links requests into a dataflow graph the service can see. With that graph the service runs dependent requests without client round trips, deduces per-request performance objectives, shares prompt prefixes and schedules whole applications.",
            "key_result": "Up to 11.7x speedup or 12x higher throughput on popular LLM applications compared with state-of-the-art serving (Section 1; the abstract states up to an order of magnitude).",
            "detail": {
                "problem_html": """<p>An LLM application such as a document summarizer, a multi-agent coding system or a chat copilot is a small program that calls the model many times: map-reduce over chunks, chains of refinement, agents talking to each other. Each call goes through an OpenAI-style completion API that carries a prompt and returns text. All the structure (which call waits on which, what they share, what the user is actually waiting for) stays on the client.</p>
<p>That loses several opportunities. Dependent calls incur a <strong>client round trip</strong> per hop, often across the Internet, before the next request can even be submitted. Many calls share a long system prompt or document prefix whose KV cache could be reused, but the service cannot know they belong together. And a serving engine tunes one knob, batch size, for everyone: large batches give up to 8.2x more throughput but 95% higher latency, which is the wrong trade for a latency-critical call and the right one for a background map stage. The paper measures over 2x end-to-end slowdown from treating requests individually.</p>""",
                "method_html": """<p><strong>Semantic Variables.</strong> In Parrot's Python front end a prompt is a template whose placeholders are Semantic Variables, typed as inputs or outputs. An output variable of one request can be an input of another, which turns an application into a DAG of requests connected by variables. Requests are submitted asynchronously and the client only blocks when it reads a variable's value, so the whole graph reaches the service early.</p>
<p><strong>Dataflow analysis in the service.</strong> The Parrot manager receives the graph and performs analyses borrowed from compilers. Dependent requests are executed <strong>server-side</strong> as soon as their inputs are ready, removing client round trips. <strong>Performance objective deduction</strong> walks the graph backwards from the variable the user is waiting on: requests on that path are latency-sensitive, requests whose outputs are consumed in bulk (the map stage of a map-reduce) are marked throughput-oriented and can be batched aggressively.</p>
<p><strong>Context sharing and app-centric scheduling.</strong> Requests built from the same template share the prefix; Parrot's engine keeps a context tree (a forked context per request) so the shared prefix's KV cache is computed once, and a custom attention kernel reads the shared prefix efficiently. The scheduler groups requests with the same prefix and the same objective onto the same engine, and sets engine batch limits per group rather than globally.</p>
<p><strong>Engine.</strong> The executor is a vLLM-style engine with PagedAttention extended with the shared-prefix kernel, plus a context manager exposing Fill (prefill a chunk into a context) and Generate primitives that the manager composes.</p>""",
                "method_diagrams": [
                    {"title": "Request-level API versus Semantic Variables", "ascii": """today:  client ---req1---> service ---out1---> client ---req2(out1)---> ...
        service sees independent requests, one round trip per hop

Parrot: client submits template graph once
        summarize(chunk_i) -> s_i      (i = 1..n, same prefix, batchable)
        combine(s_1..s_n) -> final     (latency critical: user waits here)
        service: runs combine when all s_i ready, no client in the loop"""},
                    {"title": "Parrot components", "ascii": """ app (Python, Semantic Variables)
      |  DAG of requests + variables
      v
 Parrot manager: dataflow analysis -> objectives (latency/throughput),
                 prefix groups, app-centric scheduling
      |  Fill / Generate on contexts
      v
 engines: vLLM-style executor, context tree (shared prefix KV computed once),
          shared-prefix attention kernel"""},
                ],
                "results_html": """<p>Single-GPU experiments use a server with one NVIDIA A100 80GB and LLaMA 13B; cluster experiments use more engines. Applications include chain-style and map-reduce document summarization over arXiv papers of more than 20,000 tokens, a multi-agent programming system (MetaGPT-style), and a chat-copilot style workload with many shared prefixes, compared against baselines built on vLLM and HuggingFace serving through a request-level API.</p>
<p>Chain summarization gains 1.38x and 1.88x over the vLLM and HuggingFace baselines from removing client round trips, with 25 concurrent chain applications all finishing earlier; map-reduce summarization is 2.37x faster because the service knows the map stage is throughput-oriented and batches it; multi-agent and shared-prefix workloads benefit from context sharing and app-level scheduling. Overall Parrot reports <strong>up to 11.7x speedup or 12x higher throughput</strong>, which the abstract summarizes as an order of magnitude.</p>""",
                "results_chart": {"title": "End-to-end speedup over the vLLM-based baseline", "unit": "x", "note": "Section 8: chain summarization 1.38x (Figure 11), map-reduce summarization 2.37x (Figure 14), best case across applications 11.7x (Section 1).",
                                  "bars": [{"label": "Baseline (vLLM, request-level API)", "value": 1.0}, {"label": "Chain summary", "value": 1.38}, {"label": "Map-reduce summary", "value": 2.37}, {"label": "Best case", "value": 11.7}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The unit of optimization for agents is the application, not the request; exposing a little structure (what depends on what) unlocks most of the gain.</li>
<li>Performance objectives can be inferred from the dataflow graph: only the path to the variable the user awaits is latency-critical.</li>
<li>Prefix sharing and server-side chaining later appeared in SGLang's RadixAttention and structured programs and in prompt-caching APIs.</li>
<li>Limitation: applications must be rewritten against Parrot's front end, and the service must be trusted with the whole program graph.</li>
</ul>""",
            },
        },
        {
            "slug": "vtc",
            "title": "Fairness in Serving Large Language Models",
            "authors": "Ying Sheng et al. (UC Berkeley, Stanford University, Duke University)",
            "url": "https://www.usenix.org/conference/osdi24/presentation/sheng",
            "pdf": "https://www.usenix.org/system/files/osdi24-sheng.pdf",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "Shared LLM services enforce fairness with per-client request rate limits, which leave capacity idle when some clients are quiet and still let one client with long requests dominate. Classic fair queueing assumes known job sizes and one job at a time; LLM serving has unknown output lengths, continuous batching of many requests at once, and input and output tokens with very different costs.",
            "solution": "Define service as a weighted count of input and output tokens, keep a Virtual Token Counter per client, and at every scheduling step admit requests from the client with the smallest counter, lifting counters of newly active clients so idle time is not banked. The scheduler is work-conserving and is proved to bound the service difference between two backlogged clients by a 2x tight bound.",
            "key_result": "VTC provably bounds the service gap between backlogged clients and, in experiments against FCFS, rate limits and a no-lift variant, is the only scheduler fair under every tested workload (no headline speedup number in the abstract).",
            "detail": {
                "problem_html": """<p>A public LLM endpoint serves many clients whose requests range from short chat turns to long document analysis. The only fairness mechanism in common use is a <strong>rate limit</strong> (requests or tokens per minute). It is both too strict, blocking a client even when GPUs are idle, and too loose, since a client sending long prompts and long outputs consumes far more than one sending short ones at the same request rate.</p>
<p>Fair queueing from networking and CPU scheduling does not transfer directly. Those schedulers know the size of a packet or a time slice; an LLM request's cost is only known when it finishes, because output length is unpredictable. Continuous batching also means dozens of requests from many clients execute together in one iteration, and the cost of a token differs between prefill (parallel, cheap per token) and decode (sequential, expensive per token).</p>
<p>The paper first defines what fairness should mean here: the service a client receives is a cost function over its processed tokens, and a fair scheduler should give backlogged clients equal service while never leaving the GPU idle when any client has work (work conservation).</p>""",
                "method_html": """<p><strong>Service measure.</strong> A client's service is the weighted token count w_p times input tokens plus w_q times output tokens processed so far, with weights reflecting that decode tokens cost more than prefill tokens. Because the count is accumulated as tokens are actually processed, the scheduler never needs to know request lengths in advance.</p>
<p><strong>Virtual Token Counter.</strong> Each client has a counter of service received. At every scheduling point, while the batch has free capacity, VTC picks the earliest request of the client with the <strong>lowest counter</strong> and adds it to the running batch; counters are incremented as prefill tokens are consumed and as each decode step produces output tokens for that client's requests. Because admission is per request and the counter updates per token, a client with long requests is naturally throttled once its counter runs ahead.</p>
<p><strong>Counter lift.</strong> When a client that was idle submits a new request, its stale low counter would let it monopolize the server until it catches up, punishing clients that were busy. VTC lifts the returning client's counter to the minimum counter among currently backlogged clients, so past idleness cannot be banked, which keeps the scheduler work-conserving while preventing starvation.</p>
<p><strong>Guarantee and variants.</strong> The paper proves that between any two continuously backlogged clients the difference in received service stays within a bound that is twice the maximum request cost, and shows the bound is tight. Variants handle weighted fairness across clients and incorporate output-length predictions when available; integration with separated prefill and decode steps and with other batching schemes is discussed in an appendix.</p>""",
                "method_diagrams": [
                    {"title": "VTC scheduling step", "ascii": """client counters (service so far):  A: 1200   B: 400   C: 950
queues:                            A:[a3,a4] B:[b2]   C:[c1]
batch has room -> pick client with min counter: B -> admit b2
                  room left?        min is now C (950) -> admit c1
each iteration: counter += w_p * prefill tokens + w_q * decode tokens
D returns from idle with counter 50 -> lifted to min(active) = 400"""},
                    {"title": "Why rate limits are not fairness", "ascii": """rate limit 10 req/min:   client X: 10 x (2k in, 1k out)  = huge share
                         client Y: 10 x (50 in, 20 out)  = tiny share
                         both at the limit; GPU idle when X pauses
VTC: service counted in weighted tokens -> X is admitted less often,
     Y never blocked while capacity exists (work conserving)"""},
                ],
                "results_html": """<p>VTC and the baselines are implemented in S-LoRA, a serving system with continuous batching. Synthetic workloads run Llama-2-7b on an A10G (24 GB) with a 10,000-token KV pool; the ablation uses Llama-2-13b on an A100 80GB with pools of 35,000 and 65,000 tokens; a real workload replays the LMSYS Chatbot Arena trace. Baselines are first-come-first-serve, a request-per-minute rate limit, and Least Counter First (VTC without the counter lift).</p>
<p>The experiments visualize the fairness properties: with two backlogged clients of different request lengths VTC keeps accumulated service within the proven bound while FCFS lets the heavier client run away; when a client goes idle and returns, LCF lets it monopolize the server and VTC does not; rate limits waste capacity when load is uneven. Under the Chatbot Arena trace VTC keeps the service difference across clients bounded where every baseline fails in at least one scenario. The contribution is a correctness property rather than a throughput gain, so there is no headline speedup.</p>""",
                "results_chart": None,
                "results_ascii": """accumulated service, two backlogged clients (A long requests, B short)
 FCFS:  A ______________/            gap grows without bound
        B ____/
 VTC:   A ____/\\__/\\__/\\__          gap stays within 2 x max request cost
        B ___/\\__/\\__/\\___""",
                "takeaways_html": """<ul>
<li>Fairness for LLM serving should be defined in processed tokens, with different weights for prefill and decode, not in requests per minute.</li>
<li>Counting service as it is delivered sidesteps unknown output lengths; the counter lift is what keeps it work-conserving without letting idle clients bank credit.</li>
<li>VTC is a scheduler for continuous batching with a proven 2x tight bound, implemented in S-LoRA with public artifacts.</li>
<li>Later multi-tenant work (per-tenant SLOs, priority classes, fair KV-memory sharing) extends this token-based notion of service.</li>
<li>Limitation: fairness over a single engine; cross-replica fairness and interaction with preemption are left open.</li>
</ul>""",
            },
        },
    ],
}
