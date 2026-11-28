CONF = {
    "conf": "eurosys", "year": 2025, "name": "EuroSys 2025",
    "full_name": "20th European Conference on Computer Systems",
    "dates": "March 30 to April 3, 2025, Rotterdam, The Netherlands",
    "url": "https://2025.eurosys.org/accepted-papers.html",
    "status": "held",
    "topics": ["LLM serving", "KV cache", "LLM training", "RLHF", "checkpointing", "GPU scheduling"],
    "summary_html": """<p>EuroSys 2025, co-located with ASPLOS for the first time, had roughly twenty machine-learning systems papers in a program of 85, and the center of gravity moved from generic DNN training to large language models. On the serving side the recurring question was how to avoid redoing prefill work: <strong>Pensieve</strong> kept multi-turn conversation state in a GPU/CPU cache hierarchy, <strong>HCache</strong> restored that state from per-layer hidden states instead of the KV cache or the raw tokens, and <strong>CacheBlend</strong> reused KV caches of non-prefix RAG chunks by recomputing only a small set of tokens. DeltaZip and Samoyeds attacked the memory side of serving with compressed fine-tuning deltas and dual-side structured sparsity for MoE experts.</p>
<p>Training papers were about squeezing LLM training onto cheaper or busier hardware: Mist co-optimized memory-saving techniques with parallelism, MEPipe trained Llama models on 64 RTX 4090s with slice-level pipeline schedules, and <strong>HybridFlow</strong> (the system behind the verl framework) organized the many-model RLHF dataflow as a hybrid of single- and multi-controller execution. Fault tolerance showed up as FlowCheck, which builds checkpoints from mirrored all-reduce traffic so training never stalls. Compared with 2024, when EuroSys ML papers were mostly about DNN schedulers, GPU sharing and multi-task training, the 2025 program is almost entirely framed around LLM-scale costs: KV cache bytes, resharding traffic and checkpoint stalls.</p>
<p>GPU sharing remained a EuroSys staple. Bless squeezed the idle bubbles that temporal and spatial sharing leave on a GPU by scheduling kernel squads across MPS contexts, and a second paper multiplexed dynamic deep learning workloads in clusters under SLOs.</p>""",
    "papers": [
        {
            "slug": "hybridflow",
            "title": "HybridFlow: A Flexible and Efficient RLHF Framework",
            "authors": "Guangming Sheng et al. (University of Hong Kong, ByteDance)",
            "url": "https://arxiv.org/abs/2409.19256",
            "pdf": "https://arxiv.org/pdf/2409.19256",
            "topics": ["RLHF", "LLM training"],
            "problem": "RLHF runs several large models (actor, critic, reference, reward) as a dataflow, where every node is itself a distributed training or generation job and every edge is a many-to-many data transfer. Existing RLHF systems used a multi-controller design that is efficient but hard to change, because computation and communication are nested in every worker, while a single controller is flexible but pays a large dispatch cost per operator. The actor also has to switch between a training parallelism and a generation parallelism every iteration, which costs memory and communication.",
            "solution": "HybridFlow uses a single controller to express the inter-model dataflow and multi-controller workers for the intra-model distributed computation, connected by transfer protocols that reshard data between models with different parallelism. A 3D-HybridEngine reshards the actor between training and generation with zero weight redundancy, and an automatic mapping algorithm picks GPU allocation and model placement.",
            "key_result": "1.53x to 20.57x higher RLHF throughput than DeepSpeed-Chat, OpenRLHF and NeMo-Aligner across PPO, ReMax and Safe-RLHF on up to 128 A100 GPUs (from the abstract).",
            "detail": {
                "problem_html": """<p>An RLHF iteration is a small program over big models. The <strong>actor</strong> generates responses to a batch of prompts; the <strong>critic</strong>, <strong>reference</strong> and <strong>reward</strong> models score them; then the actor and critic are trained on the result. As a dataflow graph this has four or five nodes and a handful of edges, but each node is a 3D-parallel LLM job spread over many GPUs and each edge is a many-to-many transfer between two differently sharded models.</p>
<p>Classic RL frameworks use a <strong>single controller</strong>: one process issues every operator to every device. That is easy to program and change, but with LLM-sized nodes the dispatch overhead of driving thousands of distributed operators from one place dominates. Existing RLHF systems (DeepSpeed-Chat, OpenRLHF, NeMo-Aligner) therefore use <strong>multi-controller</strong> execution, where every worker runs its own copy of the whole program. That is efficient, but the collective communication, the point-to-point transfers and the model computation end up nested in one script, so changing one model's parallelism or placement means editing all the code that depends on it.</p>
<p>The actor adds a second cost. Training wants a large model-parallel degree and generation wants a large data-parallel degree with many replicas, so the actor's weights must be <strong>resharded</strong> every iteration. The usual approach gathers full weights on every device, which costs an all-gather of the whole model and keeps a redundant copy in memory.</p>""",
                "method_html": """<p><strong>Hybrid programming model.</strong> Inside a model, HybridFlow keeps the multi-controller style: a <code>3DParallelWorker</code> base class and subclasses such as <code>ActorWorker</code> and <code>CriticWorker</code> wrap a Megatron-style 3D-parallel training or generation engine. Across models, a single controller process runs the RLHF algorithm as an ordinary sequential program that calls operations such as <code>generate_sequences</code> or <code>update_actor</code>; the paper's PPO loop is eight lines.</p>
<p><strong>Transfer protocols.</strong> Each worker operation is decorated with a protocol made of a <em>distribute</em> function (how the controller splits input data across the destination model's data-parallel ranks) and a <em>collect</em> function (how outputs are gathered back). This is where resharding between models with different parallelism happens, so a user changing one model's parallel strategy only changes its protocol.</p>
<p><strong>3D-HybridEngine.</strong> The actor's training weights and generation weights live on the same GPUs. Instead of forming generation groups from consecutive ranks, HybridFlow forms them from regularly spaced ranks so that each GPU already holds a slice of the weights it needs for generation. The transition becomes an all-gather only within a small group, with zero redundant weight copies, and the paper derives the communication volume and peak memory for both the baseline and the new scheme.</p>
<p><strong>Auto device mapping.</strong> A <code>ResourcePool</code> virtualizes GPU groups and models can be colocated or separated. Algorithm 1 enumerates placement plans (15 for the four PPO models), computes the minimum GPUs each needs, uses a simulator to estimate each model's latency under candidate parallelism settings, and sums sequential stages and takes the max over parallel ones to estimate end-to-end iteration time. Small clusters favor colocation; large clusters favor running actor and critic training concurrently.</p>""",
                "method_diagrams": [
                    {"title": "Hybrid controller layout", "ascii": """single controller (RLHF program, 8 lines of PPO)
  | generate   | compute_values | compute_ref | update_critic | update_actor
  v            v                v             v               v
 [transfer protocol: distribute inputs / collect outputs per model]
  |            |                |             |               |
 actor WG      critic WG        ref WG        reward WG       actor WG
 (multi-controller 3D-parallel workers inside each worker group)
 GPUs can be shared by several worker groups (colocated) or separate"""},
                    {"title": "Actor resharding with 3D-HybridEngine", "ascii": """training layout (TP=4, PP=2)        generation layout (TP=2, DP=4)
rank: 0 1 2 3 | 4 5 6 7            groups built from spaced ranks,
      |weights sharded 8 ways|      e.g. {0,2} {1,3} {4,6} {5,7}
baseline: all-gather full model on every rank, redundant copy kept
HybridFlow: all-gather only inside the small group, no redundancy
transition time down 55.2% on average, up to 89.1% for 70B"""},
                ],
                "results_html": """<p>Evaluated on 16 machines with 8 A100 GPUs each (128 GPUs, 600 GB/s NVLink within a node, 200 Gbps between nodes) with Llama models of 7B, 13B, 34B and 70B parameters, 1024-token prompts and responses, and three algorithms: PPO, ReMax and Safe-RLHF. Baselines were DeepSpeed-Chat v0.14.0, OpenRLHF v0.2.5 and NeMo-Aligner v0.2.0.</p>
<p>For PPO, HybridFlow averaged <strong>3.67x</strong> the throughput of DeepSpeed-Chat (up to 7.84x), <strong>3.25x</strong> OpenRLHF (up to 5.93x) and <strong>12.52x</strong> NeMo-Aligner (up to 20.57x). Gains were largest for the 70B model, where resharding and placement matter most. ReMax and Safe-RLHF saw 1.53x to 18.96x and 1.71x to 19.76x respectively. The 3D-HybridEngine cut actor transition time by 55.2% on average and by 71.2% to 89.1% at 70B, and strong scaling from the smallest to the largest GPU count kept 66.8% efficiency.</p>""",
                "results_chart": {"title": "PPO throughput of HybridFlow relative to each baseline (average over model sizes)", "unit": "x", "note": "Section 7 end-to-end PPO experiments: 3.67x vs DeepSpeed-Chat, 3.25x vs OpenRLHF, 12.52x vs NeMo-Aligner on average; maxima 7.84x, 5.93x, 20.57x.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "vs DeepSpeed-Chat", "value": 3.67}, {"label": "vs OpenRLHF", "value": 3.25}, {"label": "vs NeMo-Aligner", "value": 12.52}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>RLHF is a dataflow of distributed programs; putting the dataflow in one controller and the programs in many controllers gets both flexibility and efficiency.</li>
<li>Resharding the actor between training and generation is a first-class cost, and the group layout decides whether it is a small local all-gather or a full-model broadcast.</li>
<li>Placement is workload dependent: colocate on small clusters, separate actor and critic on large ones, so an automatic mapper pays off.</li>
<li>HybridFlow was released as verl and became a widely used base for later RL post-training systems.</li>
<li>Limitation: the design assumes synchronous RLHF with a fixed set of models; asynchronous or agentic RL loops need a different scheduler (see Laminar at EuroSys 2026).</li>
</ul>""",
            },
        },
        {
            "slug": "hcache",
            "title": "Fast State Restoration in LLM Serving with HCache",
            "authors": "Shiwei Gao et al. (Tsinghua University)",
            "url": "https://arxiv.org/abs/2410.05004",
            "pdf": "https://arxiv.org/pdf/2410.05004",
            "topics": ["LLM serving", "KV cache"],
            "problem": "Multi-round chat and RAG make a request's context reusable, but the KV cache cannot stay in GPU memory between rounds. Restoring it by recomputing the tokens burns GPU compute and runs the quadratic attention again, while offloading the KV cache to host memory or SSD and loading it back moves a tensor orders of magnitude larger than the tokens. Each method saturates one resource and idles the other.",
            "solution": "HCache saves the hidden states between transformer layers instead of the KV cache; they are half the size and the KV cache can be rebuilt from them with two cheap projections per layer, so I/O and compute are balanced. A bubble-free scheduler assigns a few layers to pure recomputation or pure KV offload to fill whichever resource is idle, and a chunk-based storage manager fixes the mismatch between the save order and the restore order.",
            "key_result": "Time to first token 1.93x lower than KV offload and 5.73x lower than token recomputation, with 1.92x to 2.40x less storage than KV offload (from the abstract).",
            "detail": {
                "problem_html": """<p>A chatbot turn or a RAG query contains context that was already processed, so its KV cache could be reused. GPU memory is too small to keep every idle conversation's cache, so the state must be <strong>restored</strong> when the user returns. Two options exist today. <strong>Recomputation</strong> re-runs prefill over the history; it depends only on GPU compute and includes attention whose cost grows quadratically with the context, and the paper measures TTFT 20x to 26x above the ideal of a cache that never left the GPU. <strong>KV offload</strong> (AttentionStore style) stores the KV cache in host DRAM or SSD and copies it back; this depends only on PCIe and storage bandwidth and is still 6.5x to 13x slower than ideal because the KV cache is on the order of 10<sup>5</sup> times larger than the token ids it came from.</p>
<p>The two sit at opposite ends of a spectrum: one uses the GPU and leaves the I/O path idle, the other uses the I/O path and leaves the GPU idle. Neither can be made fast by tuning alone, because each is bound by a single resource.</p>""",
                "method_html": """<p><strong>Hidden states as the saved form.</strong> For each layer, the K and V of a token are linear projections of that layer's input hidden state: K = W<sub>k</sub> H and V = W<sub>v</sub> H. HCache therefore saves H per layer, which is half the bytes of K plus V, and on restore runs just the two projections, skipping attention and the FFN. Recomputing from hidden states is at least 6x cheaper than recomputing from tokens, and loading is 2x cheaper than loading KV.</p>
<p><strong>Bubble-free restoration scheduler.</strong> Restoring from hidden states still has a fixed ratio of I/O to compute that may not match the hardware. The scheduler partitions the model's layers: most layers restore from hidden states, and a few layers are assigned to a <em>resource-complementary</em> method, either full token recomputation (when the GPU has slack) or KV offload (when the I/O path has slack), so both resources finish at the same time. Table 3 of the paper shows the chosen splits, for example 31 hidden-state layers plus 1 KV-offload layer for Llama2-7B, or 40 plus 8 recompute layers for OPT-30B.</p>
<p><strong>Chunk-based storage manager.</strong> During decoding, hidden states are produced layer by layer for one new token (layer-before-token order), but restoration wants all tokens of one layer at once (token-before-layer order). HCache groups 64-token chunks and spreads them round-robin over several SSDs, so the restore reads are large and parallel while the unpredictable length of a conversation does not fragment storage.</p>
<p><strong>Two-stage saving.</strong> New hidden states are copied to pinned host memory in one <code>cudaMemcpy</code>, and background CPU threads reorganize them into chunks and write them to SSD, so saving never blocks the decoding loop.</p>""",
                "method_diagrams": [
                    {"title": "Three ways to restore a context", "ascii": """recompute:  tokens --GPU: embed, attn, FFN for every layer--> KV   (GPU bound)
KV offload: SSD --[K,V per layer, 2 units]--> GPU                 (I/O bound)
HCache:     SSD --[H per layer, 1 unit]--> GPU --K=Wk H, V=Wv H--> KV

                 layers 1..n-k : hidden states (I/O + small compute)
scheduler:       layers n-k..n : recompute or KV offload, chosen so
                 that GPU time == I/O time (no bubble on either side)"""},
                    {"title": "Save order versus restore order", "ascii": """decode step t:   layer1 H[t], layer2 H[t], ... layerL H[t]  (per token)
restore:         layer1 H[1..T], then layer2 H[1..T], ...   (per layer)
storage manager: 64-token chunks per layer, round-robin over SSD0..SSD3
                 -> restore reads whole chunks in parallel"""},
                ],
                "results_html": """<p>Implemented on top of DeepSpeed-MII with PagedAttention and tested on 4 A100-40GB GPUs with NVLink, 256 GB of DRAM and four Samsung PM9A3 SSDs, using Llama2-7B, Llama2-13B and OPT-30B with 16K contexts, on ShareGPT4 multi-round conversations and L-Eval long-context tasks. Baselines were token recomputation and an AttentionStore-style KV offload; the ideal case keeps the cache in GPU memory. Sensitivity runs used A30, RTX 4090, L20 and H800 GPUs.</p>
<p>HCache cut TTFT by <strong>2.21x to 5.73x</strong> against recomputation and <strong>1.27x to 1.93x</strong> against KV offload, while using 1.92x to 2.40x less storage than KV offload and adding under 4% to time between tokens. Per-token storage dropped for example from 256 KiB to 132 KiB for Llama2-7B. Across the other GPUs the restore speedup ranged 1.33x to 1.81x over KV offload and 5.04x to 9.05x over recomputation.</p>""",
                "results_chart": {"title": "TTFT speedup over token recomputation (abstract range)", "unit": "x", "note": "Abstract: HCache is 2.21x to 5.73x faster than recomputation and 1.27x to 1.93x faster than KV offload; per-model values in Section 6.",
                                  "bars": [{"label": "Recomputation", "value": 1.0}, {"label": "HCache (low end)", "value": 2.21}, {"label": "HCache (high end)", "value": 5.73}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>The KV cache is not the only checkpoint of a context: the per-layer hidden state is smaller and reproduces it with two matrix multiplies.</li>
<li>Restoration should be designed as a two-resource pipeline; the scheduler's job is to make GPU time and I/O time equal.</li>
<li>Layout matters when the write pattern (per token) and the read pattern (per layer) disagree; chunking across SSDs resolves it.</li>
<li>Limitation: the method needs the model's projection weights at restore time and does not help when the hidden states themselves do not fit the storage budget.</li>
</ul>""",
            },
        },
        {
            "slug": "cacheblend",
            "title": "CacheBlend: Fast Large Language Model Serving for RAG with Cached Knowledge Fusion",
            "authors": "Jiayi Yao et al. (Chinese University of Hong Kong Shenzhen, University of Chicago, Stanford University, Microsoft Research)",
            "url": "https://arxiv.org/abs/2405.16444",
            "pdf": "https://arxiv.org/pdf/2405.16444",
            "topics": ["LLM serving", "KV cache"],
            "problem": "A RAG prompt concatenates several retrieved text chunks, and the same chunk appears in many prompts at different positions. Prefix caching only helps the first chunk, and reusing each chunk's precomputed KV cache regardless of position drops the cross-attention between chunks, which breaks answers that need information from more than one chunk.",
            "solution": "CacheBlend loads the precomputed KV cache of every chunk and then recomputes the K and V of only a small subset of tokens per layer, those whose cached values deviate most from what a full prefill would produce. The selection is made on an early layer and carried forward, and the per-layer recompute is overlapped with loading the next layer's cache so KV can live on slow storage.",
            "key_result": "TTFT reduced by 2.2x to 3.3x and throughput raised by 2.8x to 5x compared with full KV recompute, with no loss in generation quality (from the abstract).",
            "detail": {
                "problem_html": """<p>Retrieval-augmented generation builds each prompt from a system prefix, a few retrieved chunks and the user question. The chunks are reused across requests, so caching their KV should save the prefill. <strong>Prefix caching</strong>, as in vLLM or SGLang, reuses KV only for an exact prefix of the prompt, so only the first chunk ever hits. <strong>Full KV reuse</strong> (PromptCache style) precomputes each chunk independently and stitches the caches together with adjusted positions, but a chunk's cached K and V were computed without attending to the chunks before it, so <strong>cross-attention</strong> between chunks is lost. The paper's example is a question whose answer needs numbers from two different chunks; with full reuse the model cannot relate them.</p>
<p>So operators face a choice between recomputing the whole prompt (slow, expensive TTFT) or reusing caches blindly (fast, worse answers). The paper's observation is that most tokens' K and V change very little when cross-attention is restored; only a minority of tokens have a large deviation.</p>""",
                "method_html": """<p><strong>Selective KV recompute.</strong> For each layer, CacheBlend takes the loaded KV of all chunks and recomputes K and V for a chosen subset of tokens, called <strong>HKVD tokens</strong> (high KV deviation). The recomputed values replace the cached ones for those tokens and attention is then run normally, so the selected tokens regain their cross-chunk context and the others keep their cached values.</p>
<p><strong>Gradual filtering.</strong> Computing the deviation for every token on every layer would cost as much as full prefill. CacheBlend computes it exactly on the first layer or two, picks the top tokens, and on later layers only re-evaluates tokens selected on the previous layer, relying on the observation that tokens with high deviation on one layer tend to have it on the next. The recompute ratio settles around 10% to 15% of tokens per layer.</p>
<p><strong>Pipelining with KV loading.</strong> Because recompute is a small fraction of prefill, it can be hidden behind I/O: while layer i is recomputed, layer i+1's cache is being fetched. A controller picks the recompute ratio so that the per-layer recompute time matches the per-layer load time from whatever device holds the cache (DRAM, NVMe, or remote storage). This lets the KV store sit on cheaper, slower media without lengthening TTFT.</p>
<p><strong>Implementation.</strong> Built on vLLM; the released code became part of LMCache.</p>""",
                "method_diagrams": [
                    {"title": "Prefix caching, full reuse, and CacheBlend", "ascii": """prompt: [sys][chunk A][chunk B][chunk C][question]
prefix caching : [hit ][miss  ][miss   ][miss   ][miss]  -> near-full prefill
full KV reuse  : [hit ][hit   ][hit    ][hit    ][comp]  -> B,C never saw A
CacheBlend     : load KV of A,B,C ; per layer recompute ~15% HKVD tokens
                 layer l:  select tokens from layer l-1's picks
                           K,V[selected] = recompute ; others = cached
                           attention over all -> next layer"""},
                    {"title": "Overlapping recompute with cache loading", "ascii": """storage --load KV layer 1--|--load KV layer 2--|--load KV layer 3--|
GPU                        |--recompute l=1----|--recompute l=2----|...
recompute ratio tuned so recompute(l) <= load(l+1): TTFT ~ load time"""},
                ],
                "results_html": """<p>Evaluated with Mistral-7B, Yi-34B and Llama-70B on NVIDIA A40 GPUs with 128 GB of RAM and a 1 TB NVMe SSD, on multi-hop QA (2WikiMQA, Musique) and summarization (SAMSum, MultiNews). Baselines were full KV recompute, prefix caching, full KV reuse, and the MapReduce and MapRerank prompting alternatives.</p>
<p>CacheBlend lowered TTFT by <strong>2.2x to 3.3x</strong> versus full recompute and raised throughput by <strong>2.8x to 5x</strong> at comparable latency, with F1 and Rouge-L within 0.02 of full recompute. Against full KV reuse it recovered 0.1 to 0.2 absolute F1 on QA and 0.03 to 0.25 Rouge-L on summarization, which is the quality that blind reuse loses.</p>""",
                "results_chart": {"title": "TTFT speedup over full KV recompute (abstract range)", "unit": "x", "note": "Abstract: CacheBlend reduces TTFT by 2.2x to 3.3x versus full KV recompute across the three models and datasets; per-dataset values are in Section 6.",
                                  "bars": [{"label": "Full KV recompute", "value": 1.0}, {"label": "CacheBlend (low end)", "value": 2.2}, {"label": "CacheBlend (high end)", "value": 3.3}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Cross-attention between retrieved chunks is concentrated in a small set of tokens; recomputing those is enough to recover full-prefill quality.</li>
<li>Selecting tokens on an early layer and carrying the choice forward makes the selection cost negligible.</li>
<li>Once recompute is a small fraction of prefill, KV caches can be stored on slow media and loading becomes the only visible cost.</li>
<li>The approach is the basis of the LMCache project and influenced later RAG-aware KV reuse work.</li>
<li>Limitation: it assumes chunk boundaries are known and caches are precomputed per chunk; very small chunks or heavy chunk interaction push the recompute ratio up.</li>
</ul>""",
            },
        },
        {
            "slug": "pensieve",
            "title": "Stateful Large Language Model Serving with Pensieve",
            "authors": "Lingfan Yu et al. (New York University)",
            "url": "https://arxiv.org/abs/2312.05516",
            "pdf": "https://arxiv.org/pdf/2312.05516",
            "topics": ["LLM serving", "KV cache"],
            "problem": "Serving systems are stateless across requests, so in a multi-turn conversation the whole history is sent back and prefilled again every turn. As a dialogue grows, this repeated prefill of old tokens comes to dominate the cost of generating the new reply.",
            "solution": "Pensieve keeps each conversation's KV cache across turns in a two-tier GPU/CPU cache with a recompute-cost-aware eviction policy, recomputes only the tokens that were dropped, and adds an attention kernel that lets a batch of new prompt tokens attend to cached context spread over non-contiguous paged memory, so prefill and decode requests can share one batch.",
            "key_result": "1.14x to 3.0x the throughput of vLLM and TensorRT-LLM on multi-turn conversation traces, with significantly lower latency (from the abstract).",
            "detail": {
                "problem_html": """<p>A chat API call carries the full conversation so far. The serving system prefills all of it to rebuild the KV cache, generates a reply, and then discards the cache when the request completes. On the next turn the same history is prefilled again. The paper's measurements show that for real conversation traces the recomputation of history quickly exceeds the cost of generating the new tokens.</p>
<p>Keeping state is harder than it sounds. GPU memory for KV cache is scarce and users pause for seconds to minutes between turns, so idle conversations cannot stay on the GPU. Spilling to CPU memory needs an eviction policy, and partially evicted conversations need a way to recompute only what is missing. Finally, existing kernels such as PagedAttention handle one query token per request against paged cache, which fits decoding but not a prefill of many new tokens against an existing paged history.</p>""",
                "method_html": """<p><strong>Two-tier KV cache.</strong> Active conversations keep their KV cache in GPU memory; when a turn ends, the cache stays and may be migrated to CPU memory under pressure. On the next turn, Pensieve brings the cached pages back and prefills only the new tokens.</p>
<p><strong>Eviction by recompute cost.</strong> Pensieve scores cached tokens by recomputation cost divided by how long the conversation has been idle. Because of causal attention, trailing tokens of a conversation are more expensive to recompute than leading ones, so the policy preferentially drops leading tokens of long-idle conversations and keeps the expensive tails.</p>
<p><strong>Recomputing dropped tokens.</strong> If some of a conversation's tokens were dropped from CPU memory, Pensieve fetches their raw text and treats them as a second prompt segment that shares context with the new prompt, so both can be prefilled together without reorganizing the cache.</p>
<p><strong>Multi-token paged attention kernel.</strong> Pensieve generalizes PagedAttention from one query token to many, performing batched matrix-matrix products of new prompt tokens against cached K and V that live in non-contiguous pages. With this kernel, prefill (many new tokens, long cached context) and decode (one new token) requests can be scheduled in the same batch rather than in separate phases.</p>""",
                "method_diagrams": [
                    {"title": "Stateless versus stateful conversation serving", "ascii": """turn 3, stateless: prefill [turn1 + reply1 + turn2 + reply2 + turn3] -> decode
turn 3, Pensieve:  GPU cache: [turn1..reply2 KV] <--restore from CPU tier
                   prefill only [turn3] against cached pages         -> decode

                 GPU tier (active)  <-> CPU tier (idle)  -> dropped (raw text)
eviction score = recompute_cost(tokens) / idle_time ; low score evicted first"""},
                    {"title": "Multi-token attention over paged cache", "ascii": """new prompt tokens q1..qm  x  cached K,V pages {p7, p2, p9, ...} + new pages
PagedAttention: one q per request (decode only)
Pensieve kernel: m queries per request, matrix-matrix, pages gathered by table
-> prefill and decode requests share one batch"""},
                ],
                "results_html": """<p>Tested on Azure NC A100 v4 instances with OPT-13B and Llama 2-13B on one GPU and OPT-66B and Llama 2-70B on four GPUs, each system given 40 GB for KV cache, on ShareGPT (48,159 real conversations) and UltraChat (1.46 million synthetic ones). Baselines were vLLM v0.2.0 and TensorRT-LLM v0.12.0.</p>
<p>On ShareGPT, Pensieve reached <strong>1.36x</strong> vLLM and 1.14x TensorRT-LLM throughput for OPT-13B, 1.70x and 1.58x for Llama 2-13B, 2.04x and 1.64x for OPT-66B, and <strong>3.0x</strong> and 2.47x for Llama 2-70B, where grouped-query attention makes the cached state eight times smaller and therefore cheaper to keep. UltraChat, with fewer turns per conversation, gave 1.14x to 1.58x. Latency at moderate load dropped substantially and the benefit persisted with user think times up to 600 seconds.</p>""",
                "results_chart": {"title": "Throughput relative to vLLM on ShareGPT", "unit": "x", "note": "Section 6 (arXiv v3): 1.36x for OPT-13B, 1.70x for Llama 2-13B on one GPU; 2.04x for OPT-66B, 3.0x for Llama 2-70B on four GPUs.",
                                  "bars": [{"label": "vLLM", "value": 1.0}, {"label": "Pensieve OPT-13B", "value": 1.36}, {"label": "Pensieve Llama 2-13B", "value": 1.70}, {"label": "Pensieve OPT-66B", "value": 2.04}, {"label": "Pensieve Llama 2-70B", "value": 3.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Conversation history is a cache hit waiting to happen; stateless APIs force the server to redo prefill that it has already done.</li>
<li>Eviction should weigh recompute cost, not just recency, and causal attention makes the tail of a conversation the expensive part.</li>
<li>Letting many query tokens attend to paged cache removes the artificial prefill/decode phase split.</li>
<li>Prefix caching in vLLM and SGLang later generalized the same idea to arbitrary shared prefixes.</li>
<li>Limitation: gains depend on turn count and think time; short or sparse conversations see little benefit.</li>
</ul>""",
            },
        },
        {
            "slug": "mist-training",
            "title": "Mist: Efficient Distributed Training of Large Language Models via Memory-Parallelism Co-Optimization",
            "authors": "Zhanda Zhu et al. (University of Toronto, CentML, Vector Institute, UC Berkeley)",
            "url": "https://arxiv.org/abs/2503.19050",
            "pdf": "https://arxiv.org/pdf/2503.19050",
            "topics": ["LLM training", "GPU scheduling"],
            "problem": "LLM training mixes parallelism (data, tensor, pipeline) with memory-saving techniques (activation checkpointing, ZeRO redundancy elimination, offloading), and the two interact: a memory optimization frees room for a larger microbatch or less tensor parallelism, but costs compute or communication that may or may not overlap. Automatic planners tuned only parallelism or a fixed subset of memory knobs, were unaware of overlap, and mispredicted pipeline time by averaging microbatches that behave differently.",
            "solution": "Mist searches memory techniques and parallelism jointly. It schedules optimizer steps, parameter gathers, activation swaps and gradient syncs to overlap with compute, predicts time and memory with symbolic expressions derived from one run so that evaluating a configuration is a substitution instead of a simulation, and tunes stages hierarchically with an MILP that accounts for the slower first and last microbatches.",
            "key_result": "1.28x average speedup (up to 1.73x) over Megatron-LM and 1.27x average (up to 2.04x) over the automatic system Aceso (from the abstract).",
            "detail": {
                "problem_html": """<p>The knobs of LLM training form one coupled space. Tensor parallelism cuts memory but adds communication per layer; pipeline parallelism adds bubbles; activation checkpointing trades recompute for memory; ZeRO shards optimizer states, gradients or parameters at the cost of gathers; offloading moves state to the host at the cost of PCIe transfers. Freeing memory with one technique allows a bigger microbatch or a lower parallel degree elsewhere, so the right answer depends on all of them at once.</p>
<p>Prior automatic systems (Alpa, Aceso, Galvatron and others) search parallelism and perhaps activation checkpointing, but not offloading or ZeRO, and they model communication as non-overlapped or only overlap gradient synchronization. Their cost models also average microbatch times inside a pipeline stage, yet the first and last microbatches carry extra communication (parameter gathers, gradient reductions) that the middle ones overlap, so stage time is mispredicted and pipeline partitions end up unbalanced. Finally, enumerating the exploded joint space with a simulator that takes seconds per configuration is impractical.</p>""",
                "method_html": """<p><strong>Overlap-centric scheduling.</strong> Mist decouples the optimizer step from the backward pass and places it before the next forward pass so parameter updates and gathers overlap with compute; it overlaps activation swapping to host memory and gradient synchronization with computation; and it applies one parallelism and memory configuration per pipeline stage so each stage can be tuned on its own.</p>
<p><strong>Symbolic performance analysis.</strong> Instead of simulating each candidate, Mist runs the model once with symbolic tensor shapes and derives execution time and peak memory as closed-form expressions in the configuration variables. Evaluating a new configuration is then value substitution, which the paper reports as over 10<sup>5</sup> times faster than a conventional simulator. An interference model adjusts predictions when compute, communication and swap kernels run concurrently.</p>
<p><strong>Imbalance-aware hierarchical tuning.</strong> Intra-stage tuning builds, for each candidate stage, a Pareto frontier over the steady-state microbatch time and the extra time of the boundary microbatches. Inter-stage tuning solves a mixed-integer linear program over samples from these frontiers to choose the layer partition and per-stage configuration that minimize the real pipeline iteration time, including the imbalance.</p>
<p><strong>Accuracy.</strong> The predictor's average error is 1.79% for time and 2.10% for memory on the evaluated configurations.</p>""",
                "method_diagrams": [
                    {"title": "Joint search space and tuning pipeline", "ascii": """knobs per stage: TP, DP, PP split | microbatch | ckpt ratio | ZeRO level |
                 offload (opt/grad/act) | overlap of gather/sync/swap
symbolic run (once) ----> time(cfg), mem(cfg) as expressions
                               |
intra-stage: for each stage cfg -> Pareto (steady time, boundary extra)
                               |
inter-stage: MILP over layer partition x stage cfgs -> iteration plan"""},
                    {"title": "Why averaging microbatches misleads", "ascii": """stage k, 1F1B:  mb1 [gather params][fwd]      mb2..n-1 [fwd/bwd overlapped]
                mbn [bwd][grad sync][optim step]
average model:  n equal boxes -> partition wrong by the boundary cost
Mist: steady time + boundary extra tracked separately per stage"""},
                ],
                "results_html": """<p>Evaluated with GPT-3, LLaMa and Falcon models from 1.3B to 22B parameters on two clusters: up to 32 NVIDIA L4 GPUs (24 GB, PCIe, 100 Gbps) and up to 32 A100-40GB GPUs (NVLink, 400 Gbps), sequence lengths 2048 and 4096, with and without FlashAttention. Baselines were Megatron-LM and DeepSpeed tuned by grid search, and the automatic systems Aceso and Alpa (Alpa could not find feasible plans on L4).</p>
<p>Mist averaged <strong>1.28x</strong> the throughput of tuned Megatron-LM (up to 1.73x), <strong>1.27x</strong> Aceso (up to 2.04x) and 1.51x DeepSpeed on L4. An ablation attributes about 1.12x to tuning activation checkpointing jointly, a further 7% to offloading and 9% to the imbalance-aware partitioning.</p>""",
                "results_chart": {"title": "Training throughput speedup of Mist (abstract)", "unit": "x", "note": "Abstract: 1.28x average and up to 1.73x over Megatron-LM; 1.27x average and up to 2.04x over Aceso. Baseline normalized to 1.0.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "vs Megatron-LM (avg)", "value": 1.28}, {"label": "vs Megatron-LM (max)", "value": 1.73}, {"label": "vs Aceso (avg)", "value": 1.27}, {"label": "vs Aceso (max)", "value": 2.04}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Memory techniques and parallelism are one search space; tuning them separately leaves throughput on the table, especially on memory-poor GPUs.</li>
<li>Symbolic cost models turn configuration evaluation into arithmetic, which is what makes a large joint search affordable.</li>
<li>Pipeline stage balance must account for the boundary microbatches that carry un-overlapped communication.</li>
<li>Limitation: the search assumes a static, homogeneous cluster and models with repeated layers; heterogeneous or dynamic settings need other planners.</li>
</ul>""",
            },
        },
        {
            "slug": "mepipe",
            "title": "MEPipe: Democratizing LLM Training with Memory-Efficient Slice-Level Pipeline Scheduling on Cost-Effective Accelerators",
            "authors": "Zhenbo Sun et al. (Tsinghua University, Zhipu AI)",
            "url": "https://pacman.cs.tsinghua.edu.cn/~cwg/publication/10-1145-3689031-3717469/10-1145-3689031-3717469.pdf",
            "pdf": "https://pacman.cs.tsinghua.edu.cn/~cwg/publication/10-1145-3689031-3717469/10-1145-3689031-3717469.pdf",
            "topics": ["LLM training", "GPU scheduling"],
            "problem": "Consumer GPUs such as the RTX 4090 match an A100 in raw FLOPS at a fraction of the price, but have 24 GB of memory and a slow interconnect. Tensor and context parallelism cut memory but need per-layer communication the interconnect cannot sustain; existing pipeline schedules keep whole microbatches of activations alive, which does not fit, and finer sequence pipelines such as TeraPipe run all forwards before any backward and hold even more.",
            "solution": "MEPipe splits each sample into sequence slices and schedules forward and backward passes at slice granularity (Sequence Virtual Pipeline Parallelism), starting the first backward early so only a few slices of activations are ever live, without any extra communication. It also breaks weight-gradient computation into individual GEMMs and runs them while a worker waits on communication, filling bubbles caused by imbalanced slices and the end of the iteration.",
            "key_result": "Up to 1.68x speedup (1.35x on average) over existing pipeline schedules when training Llama models on 64 RTX 4090 GPUs, reaching 35% MFU on Llama 13B and being 2.5x more cost-effective than an A100 cluster (from the abstract).",
            "detail": {
                "problem_html": """<p>Training LLMs is normally done on A100 or H100 servers because they combine high FLOPS, 80 GB of HBM and NVLink. An RTX 4090 delivers comparable FP16 throughput (330 versus 312 TFLOPS in the paper's table) and an 8-GPU server costs roughly a fifth as much, but it has 24 GB and 64 GB/s of interconnect bandwidth. The question is whether a parallel strategy can hide those two weaknesses.</p>
<p>Activations are the dominant memory term. <strong>Tensor parallelism</strong> and <strong>context parallelism</strong> shrink them by splitting each layer or each sample across GPUs, but both exchange intermediate tensors in every layer of every pass, which is exactly what the slow interconnect cannot carry. <strong>Pipeline parallelism</strong> communicates only at stage boundaries, but 1F1B schedules (DAPPLE) make the first stage hold activations for as many microbatches as there are stages, and interleaved variants (VPP, Hanayo) reduce bubbles rather than memory. <strong>Sequence pipeline parallelism</strong> (TeraPipe) slices samples along the sequence to reduce bubbles, but issues every forward before the first backward, so all slices' activations are live at once. Figure 1 of the paper shows that none of these fits Llama 13B comfortably into 24 GB without recomputation.</p>""",
                "method_html": """<p><strong>Sequence Virtual Pipeline Parallelism (SVPP).</strong> Each sample is cut into slices along the sequence dimension; causal attention lets slice j's forward depend only on slices up to j. MEPipe schedules the pipeline at slice granularity and interleaves forward and backward passes, advancing the first backward of each iteration as early as the dependencies allow. The number of slices whose activations a worker must hold becomes comparable to the number of microbatches held by 1F1B, but a slice is much smaller than a microbatch, so peak activation memory falls by more than 70% with 4 slices and more than 80% with 8 (Figure 1). Several SVPP variants trade memory against bubble ratio.</p>
<p><strong>No extra communication.</strong> Slicing happens within a pipeline stage, so unlike tensor or context parallelism it adds no per-layer exchanges; only the usual activations and gradients cross stage boundaries. This is what makes it suitable for PCIe-class interconnects.</p>
<p><strong>Fine-grained weight gradient computation.</strong> Extending zero-bubble pipeline ideas, MEPipe separates the computation of weight gradients from activation gradients and further splits the weight gradients into individual GEMMs with no dependencies among them. These GEMMs are scheduled whenever a worker would otherwise idle waiting on a neighbor, which evens out imbalance between slices (later slices attend to more context) and shrinks the bubbles at the end of each iteration. The paper measures a 9.4% gain from this alone.</p>
<p><strong>Implementation.</strong> MEPipe is built on Megatron-LM and the best parallel configuration (PP, SPP size, variant) is chosen by grid search under the memory limit.</p>""",
                "method_diagrams": [
                    {"title": "Microbatch pipeline versus slice-level SVPP", "ascii": """1F1B (DAPPLE), 4 stages:  stage0 holds F of mb1..mb4 before first B
  s0: F1 F2 F3 F4 B1 F5 B2 ...        live activations = 4 microbatches

SVPP: sample -> slices a,b,c,d (sequence order; causal attention)
  s0: Fa Fb Ba Fc Bb Fd Bc Bd ...     live activations = a few slices
  slice << microbatch  ->  peak activation memory down >70% (4 slices)
  no per-layer communication added (unlike TP / CP)"""},
                    {"title": "Filling bubbles with weight-gradient GEMMs", "ascii": """without: stage k  [B act-grad][W-grad][wait neighbor ....][B act-grad]...
with:    stage k  [B act-grad][wait->  W-grad GEMM_1 GEMM_2 ][B act-grad]...
         last stages defer W-grad GEMMs to the iteration tail -> fewer bubbles"""},
                ],
                "results_html": """<p>Evaluated on a cluster of 64 NVIDIA RTX 4090 GPUs training Llama 7B, 13B and 34B with 4096-token context, against DAPPLE (1F1B), VPP (interleaved), ZB and ZBV (zero-bubble schedules), all on Megatron-LM, each with its own best configuration found by grid search.</p>
<p>On Llama 13B the speedup over the best competing schedule was <strong>1.36x</strong> at global batch 128, 1.49x at 64 and 1.86x at 32, the smaller batches standing in for larger clusters where fewer microbatches per GPU make bubbles dominant. Across sizes the abstract reports up to 1.68x and 1.35x on average. MEPipe reached 116 TFLOPS peak and <strong>35% MFU</strong> on Llama 13B; its iteration time on 64 RTX 4090s (5852 ms) was comparable to Megatron-LM on 32 A100s (6131 ms), and with the server prices in Table 9 ($30,000 versus $150,000 per 8-GPU node) that is about 2.5x more cost-effective. Llama 34B ran only with DAPPLE plus recomputation or with MEPipe at 16 slices; the other schedules ran out of memory.</p>""",
                "results_chart": {"title": "Llama 13B iteration speedup over the best other schedule, by global batch size", "unit": "x", "note": "Section 7.2 and Figure 8: 1.36x at global batch 128, 1.49x at 64, 1.86x at 32 on 64 RTX 4090s.",
                                  "bars": [{"label": "Best other schedule", "value": 1.0}, {"label": "MEPipe, batch 128", "value": 1.36}, {"label": "MEPipe, batch 64", "value": 1.49}, {"label": "MEPipe, batch 32", "value": 1.86}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>On memory-poor, interconnect-poor GPUs the right axis to split is the sequence inside a pipeline stage: it saves memory without adding communication.</li>
<li>Starting the first backward early at slice granularity is what bounds live activations; slicing alone (TeraPipe) does not.</li>
<li>Weight-gradient GEMMs are free-floating work that can be used to fill any bubble, not just the end-of-iteration ones.</li>
<li>Consumer GPUs become a credible training substrate once memory is handled: the paper reports a 64-GPU RTX 4090 cluster as 2.5x more cost-effective than an A100 cluster for the same training.</li>
<li>Limitation: slicing reduces GEMM and FlashAttention efficiency (about 12.6% per layer at 8 slices), and the configuration is found by grid search rather than a cost model.</li>
</ul>""",
            },
        },
        {
            "slug": "flowcheck",
            "title": "FlowCheck: Decoupling Checkpointing and Training of Large-Scale Models",
            "authors": "Zimeng Huang et al. (Shanghai Jiao Tong University, Alibaba Cloud, Peking University, Zhejiang University)",
            "url": "https://jhc.sjtu.edu.cn/~bjiang/papers/Huang_EuroSys2025_FlowCheck.pdf",
            "pdf": "https://jhc.sjtu.edu.cn/~bjiang/papers/Huang_EuroSys2025_FlowCheck.pdf",
            "topics": ["checkpointing", "LLM training", "collective communication"],
            "problem": "Checkpointing in large training jobs is done by the training workers themselves: they pause to copy model and optimizer state to host memory or storage, and even overlapped schemes like CheckFreq or Gemini still contend for GPU-to-host bandwidth or network gaps. The result is infrequent checkpoints (hourly at thousand-GPU scale) and large rollback losses when failures hit.",
            "solution": "FlowCheck observes that the data-parallel all-reduce already carries every gradient through the leaf switches, so it mirrors that traffic to dedicated CPU checkpoint nodes which parse the gradient packets and apply the optimizer step themselves, keeping an up-to-date checkpoint every iteration with no work on the GPUs. Packet-count-based stream identification picks the gradient packets out of mixed traffic and overlapping data in ring all-reduce provides redundancy against loss on the mirror link.",
            "key_result": "Checkpointing every iteration with zero measured impact on iteration time, and over 98% effective training time under production fault rates, versus falling efficiency for PyTorch and CheckFreq checkpoints (from the abstract and Section 8).",
            "detail": {
                "problem_html": """<p>Large training runs fail often: the OPT-175B logbook records about two failures and rollbacks per day on 992 GPUs, and each rollback discards all work since the last checkpoint. Checkpoints are expensive because the workers do them: PyTorch's checkpoint API blocks training while GPU state is copied to SSDs writing under 10 GB/s, and CheckFreq stages the copy in host memory and overlaps it, but the GPU-to-host copy itself still blocks. At thousand-GPU scale a checkpoint takes ten to fifteen minutes, so operators checkpoint hourly and the paper estimates roughly 178,000 GPU-hours lost on OPT-175B to checkpoint stalls and recomputation.</p>
<p>Gemini hides checkpoint traffic in idle windows of the training network to checkpoint every iteration, but scheduling around traffic gaps risks collisions that slow training communication. In every existing design the training nodes remain in the loop: they issue the copies and their links carry the bytes.</p>""",
                "method_html": """<p><strong>Mirroring the all-reduce.</strong> In data-parallel training the gradient all-reduce for each DP ring passes through the datacenter's leaf switches. FlowCheck configures the switch mirror function to copy that traffic to CPU-based <strong>checkpoint nodes</strong> inside the cluster network. These nodes hold their own copy of the model parameters and optimizer state, initialized identically to the workers; each iteration they reconstruct the full gradient from the mirrored packets and apply the same optimizer update, so their state is a checkpoint that is always one iteration behind at most. Periodically (hourly in the evaluation) they push the state to remote storage for versioning.</p>
<p><strong>Finding gradient packets.</strong> Switch mirroring cannot filter by stream, so the mirror carries model-parallel activation traffic as well. Because each collective sends a fixed number of packets for a given workload, FlowCheck identifies streams by counting packets and follows a state machine over the ring all-reduce phases (reduce-scatter then all-gather) to know which chunk of which tensor a packet belongs to.</p>
<p><strong>Tolerating loss on the mirror link.</strong> The mirror path has no retransmission. In a ring all-reduce the all-gather phase sends each fully reduced chunk from several nodes, so monitoring more than one GPU per ring yields overlapping copies. With three monitored GPUs in a ring of eight the probability of losing a gradient in an iteration drops to about 6 x 10<sup>-12</sup>, roughly one failure per 10<sup>12</sup> iterations rather than one per 1000 with two. If recovery still fails, the checkpoint node asks the framework for one conventional checkpoint at the next iteration.</p>
<p><strong>Keeping up with 100 Gbps.</strong> A DPDK application uses the CPU's I/OAT DMA engines to dump packets into hugepage queues, and a pipeline of Packet Parser, Data Concatenator (AVX512 copies into the gradient tensor) and Model Updater (PyTorch optimizer step per layer as its gradients complete) communicates through shared memory so the whole update finishes within one iteration.</p>""",
                "method_diagrams": [
                    {"title": "FlowCheck data path", "ascii": """GPU0 <-> GPU1 <-> GPU2 <-> GPU3   (DP ring all-reduce via the leaf switch)
  \\        |        |        /
   +------ leaf switch ------+   mirror port ==> checkpoint node (CPU)
                                 NIC0/NIC1 100G: DPDK + I/OAT DMA dump
                                   -> Packet Parser (packet-count stream id,
                                      ring all-reduce state machine)
                                   -> Data Concatenator (AVX512 copies)
                                   -> Model Updater (optimizer step per layer)
training nodes send nothing extra; checkpoint = updated state every iteration"""},
                    {"title": "Redundancy from ring all-reduce", "ascii": """ring of N GPUs, chunks a,b,c ... ; all-gather forwards each reduced chunk
monitor 1 GPU : every chunk seen once      -> a lost packet loses a gradient
monitor 2 GPUs: (N-2)/N of chunks seen twice
monitor 3 GPUs: (N-3)/N seen 3x, rest 2x   -> loss ~6e-12 per iteration (N=8)"""},
                ],
                "results_html": """<p>The testbed had an H3C S9850-32H switch, two training servers each with four A100-40GB GPUs and four 100 Gbps ConnectX-6 NICs, and checkpoint servers with two Xeon 8369B CPUs and two 100 Gbps NICs. Docker isolation with NVLink disabled emulated eight single-GPU nodes. Workloads were BERT 110M, RoBERTa 330M, GPT-3 1.3B and Llama2-7B with NCCL 2.19.4; baselines were the PyTorch checkpoint API and CheckFreq, checkpointing every iteration (Gemini is not open source).</p>
<p>With FlowCheck the iteration time with per-iteration checkpointing equaled the no-checkpoint iteration time for every model, in both DP-only and DP plus model-parallel runs, because the checkpoint node finishes its update inside the gap between consecutive all-reduces. Translating measured overheads into a 24-hour run with OPT-style failure rates, FlowCheck kept <strong>over 98%</strong> effective training time while the baselines lost efficiency to blocking checkpoints. Estimates using Megatron-LM configurations up to a 1T model on 3072 GPUs show the checkpoint work still fits in an iteration, and at eight failures per day FlowCheck would still exceed 96%. A CPU checkpoint server rents for about $1.37 per hour against $30 for an 8xA100 server.</p>""",
                "results_chart": None,
                "results_ascii": """worker-side ckpt: [fwd][bwd][allreduce][copy GPU->host->SSD: stall][fwd]...
FlowCheck:        [fwd][bwd][allreduce][fwd][bwd][allreduce]...   (no stall)
checkpoint node:            [dump][parse][concat][optimizer step]  per iter""",
                "takeaways_html": """<ul>
<li>The gradients already leave the GPUs once per iteration; a passive observer on the network can maintain a checkpoint without touching the training nodes.</li>
<li>Per-iteration checkpoints change the failure economics: rollback loss becomes one iteration regardless of cluster size.</li>
<li>Ring all-reduce has natural redundancy that can cover an unreliable mirror link if enough ranks are monitored.</li>
<li>Limitation: it depends on data parallelism whose traffic crosses a switch, unencrypted traffic, and a fixed static workload; FSDP/ZeRO-3 and tree all-reduce are discussed but not evaluated.</li>
</ul>""",
            },
        },
        {
            "slug": "deltazip",
            "title": "DeltaZip: Efficient Serving of Multiple Full-Model-Tuned LLMs",
            "authors": "Xiaozhe Yao et al. (ETH Zurich, MIT)",
            "url": "https://arxiv.org/abs/2312.05215",
            "pdf": "https://arxiv.org/pdf/2312.05215",
            "topics": ["LLM serving", "MoE"],
            "problem": "Providers host many fine-tuned variants of one base model with bursty, skewed traffic. Multi-adapter serving only works for LoRA-style tuning, while full-parameter fine-tunes, which give better accuracy on hard tasks, must each be loaded whole, so GPUs either sit dedicated to idle variants or pay model-swap latency on the critical path and lose batching across variants.",
            "solution": "DeltaZip stores each variant as a compressed delta from the base: 2:4 structured sparsity plus 2- or 4-bit quantization calibrated layer by layer, giving around 10x compression at near-original accuracy. The serving system computes base weights times input once for a batch spanning many variants and adds each variant's sparse low-bit delta product via a custom selective batched matmul kernel, with deltas resident in GPU memory and tensor parallelism applied to deltas like the base.",
            "key_result": "Deltas compressed up to about 10x with comparable accuracy to FP16 and 2x to 12x higher serving throughput than the state of the art (from the abstract).",
            "detail": {
                "problem_html": """<p>A platform may hold dozens of fine-tuned Llama-13B variants, a few popular and most requested sporadically (Figure 1 of the paper). Dedicating GPUs per variant wastes them most of the time. Swapping variants in and out puts a multi-gigabyte load on the request path, and because each variant is a separate model, requests for different variants cannot share a batch, so GPU utilization stays low even when there is enough aggregate load.</p>
<p>Parameter-efficient fine-tuning solves this for adapters: systems such as S-LoRA keep one base and many small adapters and batch across them. But the paper shows a clear accuracy gap between LoRA and full-model tuning on coding and math benchmarks, so many users want full fine-tunes. Compressing those directly with methods like SparseGPT damages accuracy badly at the compression ratios that would matter.</p>""",
                "method_html": """<p><strong>Delta compression.</strong> Fine-tuning changes weights by small amounts, so the delta (fine-tuned minus base) is far more compressible than either model. The compression pipeline subtracts the base, applies <strong>2:4 structured pruning</strong> (two of every four contiguous weights set to zero, which sparse tensor cores execute natively), quantizes the survivors to 2 or 4 bits, and optionally applies lossless GDeflate for disk. A layer-wise calibration over 256 samples picks masks and quantization levels and reconstructs activations after each layer so errors do not accumulate. Llama-2-70B deltas compress 13.96x at 2 bits with 50% sparsity; 7B and 13B reach 10.36x and 11.83x.</p>
<p><strong>Base-delta decoupled execution.</strong> For a batch mixing variants, Y = (W<sub>base</sub> + Delta) X is computed as W<sub>base</sub> X, one dense matmul shared by all requests, plus Delta X per variant, so the dense work is batched across variants and the deltas stay compressed in GPU memory.</p>
<p><strong>SBMM kernel.</strong> A Selective Batched Matrix Multiplication kernel reorders the requests of a batch to group them by delta, then launches one kernel (using CUDA dynamic parallelism) that multiplies each group by its sparse, low-bit delta on the sparse tensor cores. This removes per-variant kernel launches and random memory access, and runs 2x to 3x faster than a naive per-delta implementation.</p>
<p><strong>Serving system.</strong> Continuous batching admits up to K requests across at most N concurrent deltas, with N chosen by offline profiling to balance batching against memory pressure; a preemption rule prevents starvation of rare variants; tensor parallelism partitions deltas exactly as the base weights.</p>""",
                "method_diagrams": [
                    {"title": "Base-delta decoupled batch", "ascii": """requests: r1(var A) r2(var C) r3(var A) r4(var B)   -> reorder by delta
                 X (whole batch)
                 |------------------- W_base * X  (one dense GEMM, shared)
                 |
   SBMM kernel:  |--[A: r1 r3] * Delta_A (2:4 sparse, 2-bit)
                 |--[B: r4   ] * Delta_B       one launch, sparse tensor cores
                 |--[C: r2   ] * Delta_C
                 Y = base part + delta part, per request"""},
                    {"title": "Compression pipeline (offline)", "ascii": """W_ft - W_base = Delta -> 2:4 prune -> 2/4-bit quantize -> (GDeflate for disk)
calibrated layer by layer on 256 samples; ~10x to 14x smaller than FP16"""},
                ],
                "results_html": """<p>Evaluated on nodes with four A800 GPUs (NVLink), two Xeon 8358P CPUs and 2 TB of DRAM over a 50 Gbps RoCE network, with Llama-2 7B, 13B and 70B bases and Vicuna and chat fine-tunes, plus Pythia-2.8B and Gemma 2 for smaller studies. The serving baseline is vLLM-SCB, vLLM extended with model swapping and continuous batching per model; compression baselines are SparseGPT and AWQ. Workloads replay LMSys Chatbot Arena prompts over 32 variants with uniform, Zipf-1.5 and Azure serverless popularity distributions.</p>
<p>DeltaZip delivered <strong>2x to 12x</strong> higher throughput than vLLM-SCB and 1.6x to 16x lower average end-to-end latency, with the biggest gains at light or skewed load where swapping dominates the baseline; near 10x on the Azure trace at 0.5 requests per second. Compressed deltas kept accuracy comparable to FP16 full fine-tunes, for example 81.56% on the Llama-7B benchmark set at 10.36x compression where SparseGPT reached 67.59% at only 3.93x. Loading time fell 5x to 10x and queuing time shrank from cross-variant batching.</p>""",
                "results_chart": {"title": "Serving throughput relative to vLLM with swapping and continuous batching", "unit": "x", "note": "Abstract: 2x to 12x throughput improvement over the state-of-the-art baseline (vLLM-SCB); per-trace values in Section 6.",
                                  "bars": [{"label": "vLLM-SCB", "value": 1.0}, {"label": "DeltaZip (low end)", "value": 2.0}, {"label": "DeltaZip (high end)", "value": 12.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Full fine-tunes are not independent models: their difference from the base is small and compresses an order of magnitude better than the weights themselves.</li>
<li>Splitting Y = W X into base and delta parts recovers cross-variant batching, the property that made multi-LoRA serving efficient.</li>
<li>Compression format and kernel were designed together: 2:4 sparsity was chosen because the hardware executes it directly.</li>
<li>Limitation: compression is lossy and needs calibration per variant, and gains shrink when a few variants receive almost all traffic.</li>
</ul>""",
            },
        },
        {
            "slug": "samoyeds",
            "title": "Samoyeds: Accelerating MoE Models with Structured Sparsity Leveraging Sparse Tensor Cores",
            "authors": "Chenpeng Wu et al. (Shanghai Jiao Tong University, Shanghai Enflame Technology)",
            "url": "https://arxiv.org/abs/2503.10725",
            "pdf": "https://arxiv.org/pdf/2503.10725",
            "topics": ["MoE", "LLM serving"],
            "problem": "MoE layers are expensive in both memory and compute, and prior use of NVIDIA's Sparse Tensor Cores only exploited 2:4 sparsity in the weights. The routing of tokens to experts also leaves the activations sparse, but expressing both sides as sparse (as VENOM attempts) fragments memory access and amplifies I/O, so the hardware's benefit is lost.",
            "solution": "Samoyeds defines a dual-side structured sparse format, vector-wise N:M plus 2:4 on the weights and a vector-wise selection array on the inputs that matches the routing, and a sparse-sparse matmul kernel built on mma.sp instructions with hierarchical tiling, register-stationary accumulation, packed metadata and offline weight transposition so loads stay coalesced. The input sparsity encodes which tokens each expert receives, removing the permutation step of MoE.",
            "key_result": "Up to 1.99x kernel-level and 1.58x model-level speedup over state-of-the-art, with 4.41x larger maximum batch sizes on average (from the abstract and Section 5).",
            "detail": {
                "problem_html": """<p>In a Mixture-of-Experts layer every token is routed to a few experts, so for each expert the input matrix is a sparse selection of the token rows, and expert weights dominate the parameter count. Hardware help exists: since Ampere, Sparse Tensor Cores (SpTC) run a matmul at double rate if one operand has 2:4 structured sparsity. Prior work such as cuSPARSELt applies this to weights only, and the activation sparsity from routing is handled by gathering and permuting tokens into dense per-expert matrices, which costs extra memory traffic.</p>
<p>Making both operands sparse is harder than it looks. VENOM, the previous SpTC approach with a richer N:M format, suffers when the input is also sparse: skipped rows and sparse columns break the data into small tiles, memory accesses stop being coalesced and I/O is amplified, so the gain in arithmetic is paid back in bandwidth. The paper frames the two inefficiencies as redundancy in data flow (expert permutation) and redundancy in model parameters (dense expert weights).</p>""",
                "method_html": """<p><strong>Dual-side sparse format.</strong> Weights combine element-wise 2:4 sparsity (what SpTC consumes) with vector-wise N:M sparsity, stored as data, index and 2-bit metadata matrices. Inputs use a <em>selection array</em> that lists which token columns are present for an expert; this is exactly the routing decision, so the per-expert input is read directly from the shared token buffer without a permutation copy.</p>
<p><strong>Sparse-sparse kernel.</strong> The CUDA kernel stages the weight metadata and the selection array in shared memory, then runs fetch and compute stages in a software pipeline over <code>mma.sp</code> instructions. A three-level tiling (thread block, warp, SpTC fragment) is tuned to balance locality against parallelism for the thin, irregular shapes that experts produce.</p>
<p><strong>Keeping access coalesced.</strong> Outputs accumulate in registers and are shuffled according to the index matrix every few iterations so partial sums never spill; metadata is packed into 32-bit words; the weight matrix is transposed once offline and the input transposition is folded into the global-to-shared copy; the output keeps a compressed layout matching the input sparsity so the next layer needs no re-gather.</p>
<p><strong>Integration.</strong> The kernel replaces the expert GEMMs in Transformers and vLLM-style MoE execution, and the paper shows the format ports across NVIDIA generations (3090, 4090, A100) with much of its advantage intact.</p>""",
                "method_diagrams": [
                    {"title": "MoE expert matmul, dense pipeline versus Samoyeds", "ascii": """dense path:  tokens --router--> permute/gather per expert --> dense GEMM
             (copy traffic)      X_e dense  x  W_e dense (or W 2:4 only)

Samoyeds:    tokens --router--> selection array per expert (no copy)
             X_e = columns picked by selection array   (input side sparse)
             W_e = 2:4 + vector N:M, metadata 2-bit     (weight side sparse)
             mma.sp sparse-sparse kernel: smem{meta, sel} -> fetch/compute
             pipeline -> compressed output layout for the next layer"""},
                ],
                "results_html": """<p>Kernel benchmarks ran 238 synthetic shapes plus shapes extracted from Qwen2-MoE, DeepSeek-MoE, MiniCPM-MoE, OpenMoE-34B, Mixtral 8x7B and Mixtral 8x22B, primarily on an RTX 4070 Super with portability checks on RTX 3090, RTX 4090 and A100. Kernel baselines were cuBLAS, cuSPARSELt, Sputnik and VENOM; model-level baselines were Transformers v4.40, MegaBlocks and the fused MoE kernel in vLLM.</p>
<p>At kernel level Samoyeds reached up to <strong>1.99x</strong> over VENOM, 5.44x over cuBLAS and 3.18x over cuSPARSELt; at model level up to <strong>1.58x</strong> over the vLLM fused kernel and 1.42x on average over Transformers, with up to 1.73x in the MoE layer itself. Because sparse weights and inputs shrink memory, the maximum batch size grew 4.41x on average and up to 18.67x for OpenMoE-34B. Accuracy held within small margins (perplexity increases of 0.05 to 0.06 on GSM8K for the small models tested), and the kernel kept 65.2% of its relative speedup when ported across GPU generations where VENOM lost most of its advantage on A100.</p>""",
                "results_chart": {"title": "Samoyeds headline speedups over the best prior system", "unit": "x", "note": "Abstract: up to 1.99x at the kernel level (vs VENOM) and 1.58x at the model level (vs vLLM fused MoE); Section 5.",
                                  "bars": [{"label": "Best prior (per level)", "value": 1.0}, {"label": "Samoyeds, kernel level", "value": 1.99}, {"label": "Samoyeds, model level", "value": 1.58}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>MoE routing is a form of activation sparsity; encoding it in the operand format removes the token permutation instead of optimizing it.</li>
<li>Sparse hardware pays off only if memory access stays coalesced; the format and tiling exist to protect that, not just to skip zeros.</li>
<li>Memory savings translate into larger serving batches, which matters as much as the raw kernel speedup.</li>
<li>Limitation: the weights must be pruned to the structured pattern, which is a model change with some accuracy cost, and the kernel targets NVIDIA SpTC semantics.</li>
</ul>""",
            },
        },
        {
            "slug": "bubbleless-gpu-sharing",
            "title": "Improving GPU Sharing Performance through Adaptive Bubbleless Spatial-Temporal Sharing",
            "authors": "Shulai Zhang et al. (Shanghai Jiao Tong University, Microsoft, Alibaba Group)",
            "url": "https://jamesthez.github.io/files/bless-eurosys25.pdf",
            "pdf": "https://jamesthez.github.io/files/bless-eurosys25.pdf",
            "topics": ["GPU scheduling"],
            "problem": "Datacenters let several light applications share a GPU with provisioned quotas, but temporal sharing cannot hit a quota precisely because kernels are heterogeneous and non-preemptible, and spatial sharing (MPS, MIG) pins SMs to an application even while they are idle. Both leave bubbles of unused GPU time, so every tenant runs slower than its quota should allow.",
            "solution": "Bless profiles each application's kernels once under different SM shares, then at runtime forms kernel squads from the active requests of co-located applications, picks for each squad the spatial-temporal configuration that an estimator predicts to be fastest, and launches kernels into pre-created MPS contexts of different sizes. Requests get the whole GPU when it is idle and shrink to their quota the moment others arrive, so bubbles are filled without anyone falling behind its isolated latency.",
            "key_result": "21.1% to 37.3% lower average latency than state-of-the-art GPU sharing systems while meeting every application's quota (from the abstract).",
            "detail": {
                "problem_html": """<p>A single inference service or small training job rarely saturates an A100, so providers co-locate several of them with GPU quotas such as one third and two thirds. <strong>Temporal sharing</strong> hands out time slices by throttling kernel launches, but GPU kernels vary from microseconds to milliseconds and cannot be preempted, so the achieved share drifts from the quota and requests wait behind each other's kernels. <strong>Spatial sharing</strong> with MPS or MIG partitions SMs statically; an application that is between requests leaves its SMs idle and nobody else may use them, and MPS tenants still contend for memory bandwidth.</p>
<p>The paper's opening example runs VGG11 and ResNet50 on an A100 with a real trace: a marked request takes 17.1 ms under temporal sharing and 11.5 ms under spatial sharing, but 10.1 ms if the idle bubbles are squeezed, with no slowdown for the other tenant. The hardware scheduler can run kernels concurrently, but it knows nothing about kernel properties or quotas, so letting it fill bubbles freely produces interference and unfair slowdowns. Vendor primitives (CUDA streams, MPS active-thread percentages) are static and coarse, so there is no cheap way to re-partition resources inside a request.</p>""",
                "method_html": """<p><strong>Offline profiling and deployment.</strong> When an application registers, Bless runs it under MPS at N SM fractions (N = 18 on a 108-SM A100, so 6%, 12%, ..., 100%) and records each kernel's duration and the time from request start to the end of each kernel, in about 1.9 seconds per application. It uses the profile to avoid co-locating applications with very short kernels next to ones with very long kernels, and checks memory capacity before placement.</p>
<p><strong>Multi-task scheduler and kernel squads.</strong> Each application has a FIFO request queue and one active request at a time. In every scheduling round the scheduler compares each active request's real progress with the progress it would have under isolated execution at its quota, and picks the next kernels from the requests that are furthest behind, forming a <strong>kernel squad</strong>, a group of kernels from different applications that will run concurrently. Squads are far shorter than requests, so resource allocation is re-decided many times within a request, which is how quotas are enforced precisely and lagging tenants are compensated.</p>
<p><strong>Execution configuration determiner.</strong> For each squad Bless evaluates candidate spatial-temporal configurations (which kernels run together, with how many SMs, which run alone) using two low-cost latency estimators built from the profiles, and selects the shortest predicted squad duration. Figure 7 of the paper shows that restricting SMs for most of a squad and lifting the restriction for the tail beats both unbounded and purely spatial execution.</p>
<p><strong>Concurrent kernel manager.</strong> Bless pre-creates heterogeneous MPS GPU contexts with different SM limits and launches each kernel into the context matching its chosen share, so re-configuration costs a launch, not a context creation. Applications are built with TVM or PyTorch and issue work at kernel granularity.</p>""",
                "method_diagrams": [
                    {"title": "Bless runtime", "ascii": """App1 queue --> req R1: kernels k1 k2 k3 ...   progress vs isolated target T1
App2 queue --> req R2: kernels j1 j2 ...      progress vs isolated target T2
        |                       |
        v  multi-task scheduler: pick kernels of the most-lagging requests
     kernel squad {k2, j1}
        v  configuration determiner: estimate squad time for
           {k2:66 SMs, j1:42 SMs} vs {k2 alone then j1} vs {unbounded} ...
        v  concurrent kernel manager: launch into pre-made MPS contexts
     GPU [ k2 on ctx(66 SM) | j1 on ctx(42 SM) ] -> no idle SMs, quota kept"""},
                    {"title": "Where the bubbles are", "ascii": """temporal: |A A A|  . . |B B| . . |A A|   gaps = quota rounding + waiting
spatial : SMs 0-35 : A A . . . . A A      idle SMs stay reserved for A
          SMs 36-107: B B B . . . B B
Bless   : A grows to all SMs when B idle, shrinks to quota when B arrives"""},
                ],
                "results_html": """<p>Evaluated on one A100 (108 SMs, 40 GB) with CUDA 11.8, co-locating inference and training of VGG-11, ResNet50, ResNet101, NasNet and BERT, whose kernels range from 3 us to 3 ms, under high, medium and low closed-loop loads, a Twitter trace and an Azure function trace, and a biased load. Baselines were temporal round-robin sharing, MIG, GSlice (adaptive MPS partitioning), unbounded MPS/stream sharing, a Reef variant with even spatial partitioning for inference, and Zico for training; the isolated run of each application on exactly its quota serves as the reference latency.</p>
<p>For inference, Bless reduced average latency by <strong>37.3%, 34.2%, 21.1%, 16.5% and 13.5%</strong> against Temporal, MIG, GSlice, Unbound and Reef+, and by 26.5%, 7.5%, 12.5% and 9.9% per training epoch against Temporal, MIG, Unbound and Zico. Every application pair finished faster than its isolated reference under all quota splits, with an average latency deviation above the reference of 0.6 ms versus 14.3 ms for Temporal and 2.1 ms for GSlice. On the Azure trace, which is sparse and therefore full of bubbles, reductions were 49.3%, 41.2% and 32.1% against Temporal, MIG and GSlice; with the GPU fully saturated Bless matched GSlice within 3%. Co-locating four BERT instances cut latency 41.2%.</p>""",
                "results_chart": {"title": "Average inference latency reduction of Bless versus each sharing scheme", "unit": "%", "note": "Section 6.3, Figure 13: 37.3% vs Temporal, 34.2% vs MIG, 21.1% vs GSlice, 16.5% vs Unbound, 13.5% vs Reef+ on an A100.",
                                  "bars": [{"label": "vs Temporal", "value": 37.3}, {"label": "vs MIG", "value": 34.2}, {"label": "vs GSlice", "value": 21.1}, {"label": "vs Unbound", "value": 16.5}, {"label": "vs Reef+", "value": 13.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Quotas should bound a tenant's share only when others need the GPU; idle capacity is a bubble that someone can use without hurting anyone.</li>
<li>The unit of scheduling must be shorter than a request: squads of kernels let the system re-partition SMs many times per request.</li>
<li>Pre-created MPS contexts of different sizes turn resource re-configuration into a launch decision.</li>
<li>Limitation: it requires deterministic, profiled applications issuing kernels (not graphs) and a single GPU; dense loads leave few bubbles and the gain disappears.</li>
</ul>""",
            },
        },
    ],
}
