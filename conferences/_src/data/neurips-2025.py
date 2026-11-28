CONF = {
    "conf": "neurips", "year": 2025, "name": "NeurIPS 2025",
    "full_name": "39th Annual Conference on Neural Information Processing Systems",
    "dates": "December 2 to 7, 2025, San Diego, CA (satellite site in Mexico City, November 30 to December 5)",
    "url": "https://neurips.cc/virtual/2025/papers.html",
    "status": "held",
    "topics": ["KV cache", "speculative decoding", "low-precision training", "MoE systems", "LLM serving", "distributed training"],
    "summary_html": """<p>NeurIPS 2025 grew to roughly 6,000 accepted papers, and the systems work inside it shifted from making a single long prompt cheap to making repeated, agentic and reasoning workloads cheap. KV-cache compression had to become reusable across queries: the oral <strong>KVzip</strong> scored cache entries by how well they let the model reconstruct its own context, so one compressed cache serves many future questions. Speculative decoding moved in two directions: <strong>EAGLE-3</strong> rebuilt the draft head so it finally improves with more training data, and <strong>SuffixDecoding</strong> (spotlight) dropped the draft model entirely and speculated from suffix trees over prior agent outputs.</p>
<p>Blackwell's FP4 Tensor Cores were the hardware story. <strong>SageAttention3</strong> (spotlight) ran attention in microscaled FP4 at 1038 TOPS on an RTX 5090, and <strong>Quartet</strong> showed that fully MXFP4 training of LLMs can sit on the accuracy-versus-compute optimum. On the distributed side, Google's <strong>DiLoCo scaling laws</strong> (spotlight) found that low-communication training beats data parallelism at 4B and 10B parameters while sending 100x less, and <strong>FlashMoE</strong> fused the whole distributed MoE layer, dispatch, experts and combine, into one persistent GPU kernel.</p>
<p>Two orals stand out as signs of the field maturing: <strong>ElasticMM</strong> brought disaggregation and elastic parallelism to multimodal serving, and a study of <strong>numerical nondeterminism</strong> showed that batch size, GPU count and GPU type alone can move a reasoning model's accuracy by up to 9% under greedy BF16 decoding. <strong>RetrievalAttention</strong> rounded out the long-context theme by turning decode-time attention into vector search over a CPU-resident index.</p>""",
    "papers": [
        {
            "slug": "kvzip",
            "title": "KVzip: Query-Agnostic KV Cache Compression with Context Reconstruction",
            "authors": "Jang-Hyun Kim et al. (Seoul National University, NAVER AI Lab)",
            "url": "https://openreview.net/forum?id=JFygzwx8SJ",
            "pdf": "https://arxiv.org/pdf/2505.23416",
            "topics": ["KV cache", "long-context serving"],
            "problem": "KV-cache eviction methods such as SnapKV and H2O score cache entries by their relevance to the current question. When the same context (a document, a chat history, a system prompt) is reused for many later questions, a cache pruned for the first question loses what the others need, so these methods degrade sharply even when keeping 90% of the cache.",
            "solution": "Score each KV pair by how much the model relies on it to reconstruct the original context: prefill the context, then run the model on a prompt asking it to repeat the context, and record the maximum attention each cached pair receives. Evict the lowest-scoring pairs once and reuse the compressed cache for all future queries.",
            "key_result": "KV cache size reduced 3 to 4x and FlashAttention decoding latency about 2x with negligible loss on QA, retrieval, reasoning and code tasks, for contexts up to 170K tokens on LLaMA3.1, Qwen2.5 and Gemma3 (from the abstract).",
            "detail": {
                "problem_html": """<p>Caching 120K tokens for Qwen2.5-14B in FP16 takes about 33 GB, more than the model's 28 GB of weights. Eviction methods reduce this by keeping only the entries a query attends to. They compute importance online from the immediate query, which works when one context is followed by one question.</p>
<p>Real deployments often prepare a context once and query it many times: an agent's instructions and history, an enterprise document cache for retrieval. Query-aware eviction then has two bad options: re-prefill and re-evict for every query, which wastes compute, or reuse the cache pruned for the first query, which overfits to it. The authors show the second option breaks down even at a 90% cache budget in multi-query benchmarks.</p>""",
                "method_html": """<p><strong>Context reconstruction as the importance signal.</strong> KVzip treats the LLM as an encoder (prefill writes the context into KV pairs) and a decoder (generation reads them). If a small subset of KV pairs is enough for the model to reproduce the whole context, that subset is a good query-independent summary. After prefilling the context, KVzip feeds a repeat prompt followed by the context text itself, and for each cached KV pair records the maximum attention weight it receives from any of these reconstruction queries.</p>
<p><strong>Chunked scoring.</strong> Running reconstruction over a 170K context at once would be expensive, so the context is reconstructed chunk by chunk, each chunk attending to the full cache; the cost scales linearly with context length and roughly doubles prefill compute.</p>
<p><strong>Non-uniform eviction.</strong> Scores are compared across all heads and layers, and the top r% are kept, so heads that need many entries get them. The initial system prompt is always retained. The compressed cache is then used with standard FlashAttention for every later query.</p>
<p><strong>Context-independent mode.</strong> The same scores can be aggregated offline into per-head decisions (in the style of DuoAttention), giving a zero-overhead variant at a lower compression ratio.</p>""",
                "method_diagrams": [
                    {"title": "Query-aware eviction versus KVzip", "ascii": """query-aware (SnapKV):  CTX + Q1 -> prefill -> evict for Q1 -> answer Q1
                       reuse for Q2..Qn  -> misses what Q2..Qn need

KVzip:  CTX -> prefill -> KV cache
             -> feed "repeat the context:" + CTX (chunked)
             -> score(kv) = max attention received during reconstruction
             -> keep top r% across all heads -> compressed KV (once)
        Q1, Q2, ..., Qn all decode from the same compressed cache"""},
                ],
                "results_html": """<p>Evaluated on a single A100 80GB with Qwen2.5-7B-1M, LLaMA3.1-8B and Gemma3-12B in BF16, on SQuAD, GSM8K, Needle in a Haystack and nine SCBench multi-query tasks with contexts from 100 to 170K tokens. Baselines are H2O, SnapKV and PyramidKV run in the same query-agnostic setting, plus DuoAttention for the context-independent variant; KVzip is also combined with QServe 8-bit weights and activations and 4-bit KV cache.</p>
<p>On retrieval-heavy tasks KVzip keeps full performance at a 30% cache ratio while baselines degrade already at 90%; on contextual tasks such as GSM8K it is near lossless down to 20 to 30%; redundant tasks tolerate 10%. The smaller cache halves FlashAttention decode latency.</p>""",
                "results_chart": {"title": "Effect of KVzip on the KV cache and decode latency", "unit": "x reduction", "note": "Abstract: 3 to 4x smaller KV cache and about 2x lower FlashAttention decoding latency; the upper end of the cache range is shown.",
                                  "bars": [{"label": "KV cache size reduction", "value": 4.0}, {"label": "Decode latency reduction", "value": 2.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>A cache that will serve many queries must be compressed without knowing them; the model's ability to reconstruct its context is a good query-free proxy.</li>
<li>The trade is one extra prefill-sized pass at compression time for a cache that is reusable indefinitely.</li>
<li>Non-uniform budgets across heads matter as much as the scoring rule.</li>
<li>Fast KVzip (NeurIPS 2026) distilled these scores into lightweight gates to remove the doubled prefill cost.</li>
<li>Limitation: the compression overhead makes it best suited to contexts prepared offline or reused often.</li>
</ul>""",
            },
        },
        {
            "slug": "sageattention3",
            "title": "SageAttention3: Microscaling FP4 Attention for Inference and An Exploration of 8-Bit Training",
            "authors": "Jintao Zhang et al. (Tsinghua University, Nanjing University)",
            "url": "https://openreview.net/forum?id=JbJVWljk7r",
            "pdf": "https://arxiv.org/pdf/2505.11594",
            "topics": ["attention kernels", "quantization"],
            "problem": "Blackwell GPUs add FP4 Tensor Cores that are far faster than FP16, but FP4 has only 15 representable values, so per-tensor or per-token quantization of attention inputs loses too much accuracy. The softmax probabilities are especially hard because they sit in [0, 1] and their scales must themselves be stored in FP8. Low-bit attention had also never been tried for training.",
            "solution": "Quantize Q, K, V and the probability matrix with FP4 microscaling in 1x16 groups so outliers are confined to small blocks, use a two-level scheme for the probabilities that first rescales each row to use the full FP8 scale range, and for training build an 8-bit attention (SageBwd) that keeps the one most sensitive backward matrix multiply in FP16.",
            "key_result": "FP4 attention reaches 1038 TOPS on an RTX 5090, 5x faster than the fastest FlashAttention on that GPU, and works plug-and-play for inference; 8-bit trainable attention is lossless for fine-tuning but converges more slowly in pretraining (from the abstract).",
            "detail": {
                "problem_html": """<p>Attention dominates the cost of long-sequence generation for language, image and video models. Earlier SageAttention versions used INT8 and FP8 Tensor Cores. Blackwell's FP4 Tensor Cores offer much more throughput, but FP4 (E2M1) has so few levels that a single outlier in a row or tensor destroys the resolution for everything else.</p>
<p>The probability matrix P after softmax is a second difficulty: its entries are mostly tiny, so the per-block scale factors fall in a narrow range that the hardware-mandated FP8 scale format represents poorly. For training, the authors find that the gradient of the attention map is particularly sensitive to quantization error, which then accumulates into the input gradients.</p>""",
                "method_html": """<p><strong>Microscaling FP4 for both GEMMs.</strong> QK^T and PV are computed with NVFP4-style microscaling: every group of 16 consecutive values shares one FP8 scale. A large value now only affects its own 16-element group. K is first smoothed (its mean over tokens is subtracted, as in earlier SageAttention) to reduce channel outliers.</p>
<p><strong>Two-level quantization of P.</strong> Each row of P is first rescaled per token so its maximum maps to 448 x 6, the product of the largest FP8 scale and the largest FP4 value; then FP4 microscaling is applied. This spreads the block scales across the representable FP8 range instead of squeezing them near zero.</p>
<p><strong>Kernel.</strong> Implemented in CUTLASS and CUDA for SM120 Blackwell GPUs, with the online softmax of FlashAttention fused between the two FP4 GEMMs.</p>
<p><strong>SageBwd for training.</strong> A Triton implementation of 8-bit (INT8) attention for forward and backward. Of the five matrix multiplies in the backward pass, the one producing dP (dO V^T) is kept in FP16 because its errors propagate into every input gradient; the others run in 8 bits.</p>""",
                "method_diagrams": [
                    {"title": "SageAttention3 forward data path", "ascii": """Q  --smooth?--> FP4 microscale (1x16 groups, FP8 scales) --+
K  --smooth---> FP4 microscale -----------------------------+--> FP4 GEMM QK^T
                                                                    |
                                          online softmax (FP32) <---+
                                                  |
P --per-row rescale to 448*6--> FP4 microscale --+--> FP4 GEMM PV --> O
V --> FP4 microscale -----------------------------+"""},
                ],
                "results_html": """<p>Tested on Qwen2.5 and Llama3.2 (text), CogVideoX, HunyuanVideo and Mochi (text to video), and Flux and Stable-Diffusion 3.5 (text to image), against FlashAttention2 (FlashAttention3 does not run on these GPUs), xformers, SageAttention and SageAttention2, on RTX 5090 for inference and RTX 4090 for SageBwd.</p>
<p>SageAttention3 kernels are 4 to 5x faster than FlashAttention2 and 8 to 11x faster than xformers on the RTX 5090, with almost no end-to-end quality loss; end-to-end generation is about 3x faster on HunyuanVideo and 2.4x on CogVideoX. SageBwd is up to 1.67x faster than FlashAttention2 on the RTX 4090, matches BF16 when fine-tuning Qwen2.5 and Llama3.2 on GSM8K, DROP, MMLU and HellaSwag, speeds up Llama 1B training by about 1.15x, but converges more slowly when pretraining a 400M Llama on FineWeb-Edu.</p>""",
                "results_chart": {"title": "Attention kernel speed on RTX 5090 relative to FlashAttention2", "unit": "x", "note": "Abstract and Section 5.2: SageAttention3 reaches 1038 TOPS on RTX 5090, about 5x the fastest FlashAttention on that GPU.",
                                  "bars": [{"label": "FlashAttention2", "value": 1.0}, {"label": "SageAttention3 (FP4)", "value": 5.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>FP4 attention is viable only with fine-grained microscaling; 16-element groups contain outliers that would ruin per-tensor or per-token scales.</li>
<li>Scale factors have their own precision budget; rescaling P before quantizing is what makes FP8 scales usable for softmax outputs.</li>
<li>Low-bit attention helps fine-tuning today but not pretraining, where small gradient errors accumulate.</li>
<li>Together with FlashAttention-3's FP8 path, this set the pattern for low-precision attention on Blackwell.</li>
<li>Limitation: results are on consumer Blackwell (RTX 5090), and video and image models dominate the end-to-end evaluation.</li>
</ul>""",
            },
        },
        {
            "slug": "quartet",
            "title": "Quartet: Native FP4 Training Can Be Optimal for Large Language Models",
            "authors": "Roberto Castro et al. (IST Austria, MIT, ETH Zurich, NeuralMagic)",
            "url": "https://openreview.net/forum?id=XMzxZ6h68o",
            "pdf": "https://arxiv.org/pdf/2505.14669",
            "topics": ["low-precision training", "quantization"],
            "problem": "Blackwell GPUs execute MXFP4 matrix multiplies at nearly twice the rate of FP8, but existing 4-bit training methods either lose accuracy and stability or fall back to higher precision for some matrix multiplies. There was also no principled way to decide whether a cheaper but less accurate precision actually wins at a fixed compute budget.",
            "solution": "Compare quantized training methods by the scaling law they induce, separating a parameter-efficiency factor (tied to forward-pass compression error) from a data-efficiency factor (tied to gradient bias). Use this to design Quartet, which runs all linear-layer matrix multiplies in MXFP4 with a QuEST-based, Hadamard-rotated forward pass that minimizes error and a round-to-nearest backward pass that balances error against gradient misalignment, implemented with Blackwell CUDA kernels.",
            "key_result": "Quartet makes fully MXFP4 training competitive with FP16 and FP8; its kernels reach up to about 2x over FP8 on the forward pass and about 1.6x for overall training on an RTX 5090 (paper), with no headline number in the abstract.",
            "detail": {
                "problem_html": """<p>Frontier training compute doubles every few months, and the most direct lever on its cost is the precision of the matrix multiplies that dominate it. Training has moved from FP16 to FP8 (DeepSeek-V3 is an example). Blackwell adds hardware MXFP4 and NVFP4, where moving from 8 to 4 bits roughly doubles arithmetic throughput and halves energy.</p>
<p>Prior 4-bit training schemes (LUQ, HALO, Jetfire, LSS) either degrade badly, become unstable on long runs, or keep some matrix multiplies in higher precision, which forfeits the speedup. And because a 4-bit model needs more parameters or data for the same loss, a raw throughput gain does not by itself say whether 4-bit training is worth it.</p>""",
                "method_html": """<p><strong>Precision-aware scaling law.</strong> The authors fit a Chinchilla-style law L(N, D) on FP8 baselines and model each quantized method as an effective parameter count effN x N and an effective data count effD x D. Fitting effN and effD per method gives a single comparison, and combined with measured speedups it predicts which precision reaches a target loss fastest.</p>
<p><strong>What controls each factor.</strong> effN tracks the mean squared error of the forward-pass quantization, and effD tracks the bias of the backward gradient estimator, measured with a misalignment metric. A good 4-bit method must therefore have a low-error forward pass and a backward pass whose gradients stay well aligned with the true ones.</p>
<p><strong>Quartet.</strong> Forward: weights and activations are Hadamard-rotated and quantized to MXFP4 with a clipping rule from QuEST, minimizing error. Backward: gradients are quantized to MXFP4 with round-to-nearest, which the authors found to balance quadratic error and magnitude alignment better than stochastic rounding (an earlier draft concluded the opposite because of an implementation bug, which the final paper corrects). All three matrix multiplications of each linear layer run in MXFP4.</p>
<p><strong>Kernels.</strong> Custom CUDA kernels for the Blackwell RTX 5090 fuse the Hadamard transform, quantization and scale computation with CUTLASS MXFP4 GEMMs so that the extra work does not eat the precision gain.</p>""",
                "method_diagrams": [
                    {"title": "Quartet linear layer, forward and backward", "ascii": """forward:  X --Hadamard--> QuEST clip+round --> MXFP4 --+
          W --Hadamard--> QuEST clip+round --> MXFP4 --+--> MXFP4 GEMM -> Y
          (low MSE -> high parameter efficiency effN)

backward: dY --> round-to-nearest --> MXFP4 --> MXFP4 GEMMs -> dX, dW
          (low error AND aligned gradients -> high data efficiency effD)"""},
                ],
                "results_html": """<p>Llama-style models are pretrained on C4 at several tokens-per-parameter ratios, with a 7B stability run and few-shot evaluations (HellaSwag, WinoGrande, ARC-easy) on 100M to 1.6B models. Baselines are LUQ in INT4 and FP4, HALO, Jetfire adapted to FP4, and LSS in INT4, all with identical setups.</p>
<p>Quartet has the lowest loss at every data ratio; against LUQ-INT4, the strongest prior method, it improves relative loss by 10% at 100 tokens per parameter and reaches the same loss with roughly 15% fewer parameters and 5x less data. Jetfire and HALO are unstable in FP4 and LSS diverges beyond 50 tokens per parameter. On an RTX 5090 the forward pass is up to 2x faster than CUTLASS MXFP8 and 4x faster than BF16; the backward pass is up to 1.5x and 2.6x faster, giving overall training speedups of about 1.6x over FP8 and 2.9x over BF16.</p>""",
                "results_chart": {"title": "Training speedup of Quartet on RTX 5090 (transformer block)", "unit": "x", "note": "Section 5: overall training speedup up to about 1.6x over FP8 and 2.9x over BF16 (batch 64, sequence 512).",
                                  "bars": [{"label": "BF16", "value": 1.0}, {"label": "FP8 (relative to BF16)", "value": 1.81}, {"label": "Quartet MXFP4", "value": 2.9}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Judge low-precision training by its scaling law, not by speed or loss alone: effective parameters and effective data are the two numbers that matter.</li>
<li>Forward precision should minimize error; backward precision should keep gradients aligned. The two passes are tuned for different goals.</li>
<li>With both, plus kernels that fuse the rotations, MXFP4 can be the compute-optimal choice on Blackwell.</li>
<li>Limitation: tested on a single consumer GPU, one data format and models up to 7B; large-scale distributed FP4 training is left open.</li>
</ul>""",
            },
        },
        {
            "slug": "diloco-scaling-laws",
            "title": "Communication-Efficient Language Model Training Scales Reliably and Robustly: Scaling Laws for DiLoCo",
            "authors": "Zachary Charles et al. (Google Research, Google)",
            "url": "https://openreview.net/forum?id=X4SCxcgb3O",
            "pdf": "https://arxiv.org/pdf/2503.09799",
            "topics": ["distributed training", "communication efficiency"],
            "problem": "Data-parallel training synchronizes gradients every step, which becomes a major slowdown when replicas are spread over low-bandwidth links such as separate datacenters. DiLoCo, which syncs only every H steps with an outer optimizer, had been shown to match data parallelism only up to about 1B parameters, and its extra hyperparameters were too costly to tune at scale.",
            "solution": "Fit scaling laws from the ground up for both data-parallel training and DiLoCo (with M replicas, H = 30) over 9 model sizes from 35M to 2.4B, predicting both evaluation loss and optimal hyperparameters as functions of model size, then validate the predictions by training 4B and 10B models.",
            "key_result": "DiLoCo scales predictably and, when well tuned, better than data-parallel training with model size, outperforming it even at small sizes; the 4B and 10B runs confirmed the predictions while cutting total communication by over 100x (abstract and paper).",
            "detail": {
                "problem_html": """<p>Large-batch data parallelism all-reduces gradients every step. Inside one datacenter that is fine; across datacenters, or when bandwidth is scarce, synchronization dominates. DiLoCo (Douillard et al.) trains M replicas independently with an inner optimizer (AdamW) and every H steps averages their parameter deltas and applies an outer optimizer (SGD with Nesterov momentum). This cuts communication by roughly a factor of H.</p>
<p>Two questions blocked adoption. Does DiLoCo's quality hold at multi-billion scale, since it changes the training dynamics rather than just compressing messages? And how should its extra knobs (M, H, outer learning rate) be set without sweeping them at full scale? Existing data-parallel scaling laws cannot answer either, because they have no notion of replicas or outer steps.</p>""",
                "method_html": """<p><strong>Experimental grid.</strong> Chinchilla-style decoder-only transformers with QK-LayerNorm and z-loss, sequence length 2048, trained on C4 at the Chinchilla token budget D = 20N. Nine sizes from 35M to 2.4B parameters, with full sweeps over learning rate, batch size and, for DiLoCo, M in 1, 2, 4, 8 and outer learning rate in 0.2 to 1.0, H fixed at 30. Training runs in JAX on TPUv5e and TPUv6e, with replicas expressed through DrJAX and the outer step implemented as an all-reduce.</p>
<p><strong>Scaling laws.</strong> From the sweeps, the authors fit power laws for the best achievable loss and for the optimal learning rate and batch size as functions of N (and of N and M for DiLoCo), using both independent per-M fits and a joint fit.</p>
<p><strong>Idealized wall-clock model.</strong> Each run is also costed under a model with high-bandwidth links inside a datacenter and high, medium or low bandwidth between datacenters, so communication savings can be translated into time.</p>
<p><strong>Validation.</strong> The laws are extrapolated to 4B and 10B, which are trained once with the predicted hyperparameters.</p>""",
                "method_diagrams": [
                    {"title": "DiLoCo versus data-parallel synchronization", "ascii": """data parallel: every step   g1..gM --all-reduce--> update --> broadcast
DiLoCo (M replicas, H=30):
  replica 1:  AdamW step x30 ---\\
  replica 2:  AdamW step x30 ----+-> outer grad = mean(theta_old - theta_m)
  ...                            |   outer Nesterov SGD step (lr eta)
  replica M:  AdamW step x30 ---/    broadcast new theta, repeat
  -> one all-reduce per 30 steps instead of per step"""},
                ],
                "results_html": """<p>Four findings. <strong>Scale:</strong> DiLoCo's loss relative to data parallelism improves as N grows; the laws predict DiLoCo with M = 2 beats data parallelism above several billion parameters, which the 4B and 10B runs confirm. <strong>Single replica:</strong> DiLoCo with M = 1 beats data parallelism at every size, so the outer optimizer helps even without any communication saving. <strong>Batch size:</strong> DiLoCo raises the optimal global batch size, more so as M grows, which improves horizontal scalability. <strong>Outer learning rate:</strong> its optimum is essentially independent of model size but depends on M.</p>
<p>The predicted hyperparameters transferred to 4B and 10B without tuning, and those runs reduced total communication by over 100x relative to data parallelism while matching or improving loss. DiLoCo also showed better downstream generalization with scale and lower loss at fixed token budgets in overtraining ablations on Dolma.</p>""",
                "results_chart": None,
                "results_ascii": """eval loss of DiLoCo relative to data-parallel (sign only, Finding 1)
model size:   35M ........ 2.4B ...... 4B ...... 10B
M=1        :  better       better      better    better
M=2        :  worse  -->   ~equal -->  better    better   (as predicted)
communication: one sync per H=30 steps, over 100x less in total""",
                "takeaways_html": """<ul>
<li>Low-communication training is not only a fallback for bad networks; tuned DiLoCo can beat data parallelism on loss.</li>
<li>Scaling laws can predict the extra hyperparameters, so DiLoCo can be configured at 10B without a sweep.</li>
<li>The outer optimizer itself is beneficial: M = 1 already wins.</li>
<li>This gave empirical footing for cross-datacenter and decentralized pretraining (Streaming DiLoCo, AsyncMesh at NeurIPS 2026).</li>
<li>Limitation: experiments are on TPUs with an idealized wall-clock model, and H is fixed at 30 for the laws.</li>
</ul>""",
            },
        },
        {
            "slug": "eagle-3",
            "title": "EAGLE-3: Scaling up Inference Acceleration of Large Language Models via Training-Time Test",
            "authors": "Yuhui Li et al. (Peking University, Microsoft Research, University of Waterloo)",
            "url": "https://openreview.net/forum?id=4exx1hUffq",
            "pdf": "https://arxiv.org/pdf/2503.01840",
            "topics": ["speculative decoding", "LLM serving"],
            "problem": "EAGLE-style draft heads predict the target model's next top-layer feature and decode it with the target's LM head. The authors found that feeding them more training data helped very little, because the feature-prediction loss constrains the draft and because at inference the draft consumes its own imperfect predictions, a distribution it never saw in training.",
            "solution": "Drop feature prediction and train the draft to predict tokens directly; fuse low, middle and high-layer features of the target instead of only the top layer; and simulate multi-step drafting during training (training-time test), feeding the draft's own outputs back as inputs with the matching attention mask so training matches inference.",
            "key_result": "Speedup ratios up to 6.5x, about 1.4x over EAGLE-2, across chat and reasoning models on five tasks, and 1.38x higher throughput at batch size 64 inside SGLang (from the abstract).",
            "detail": {
                "problem_html": """<p>Speculative decoding lets a cheap draft propose several tokens that the target verifies in one pass. EAGLE made drafts accurate by reusing the target's top-layer hidden state: the draft autoregressively predicts the next feature and the target's LM head turns it into a token. EAGLE-2 added dynamic draft trees.</p>
<p>Modern LLMs improve by scaling training data, so the authors tried the same for the draft and found the gains flat. Two causes: the feature-regression loss is an extra constraint that limits what the draft can learn, and the top-layer feature is specialized for predicting the next token only, so it carries little information about the token after it. Removing the feature loss improved first-token acceptance but made the second token much worse, because at step two the draft's input is its own predicted feature, which is far from the true one.</p>""",
                "method_html": """<p><strong>Direct token prediction.</strong> The draft outputs token distributions, trained only with a token loss. Without a feature target, its internal state is free to carry whatever helps future tokens.</p>
<p><strong>Multi-layer feature fusion.</strong> Instead of the top layer, the draft receives a concatenation of low, middle and high-layer hidden states from the target, projected down by a linear layer, giving it information beyond the next token.</p>
<p><strong>Training-time test.</strong> During training, the draft is unrolled for several steps exactly as it is at inference: at step k its inputs include its own outputs from steps 1 to k-1 rather than ground-truth features. A custom tree-style attention mask lets all unrolled steps be computed in one forward pass. Because training now sees the inference-time input distribution, acceptance of later draft positions stays high and benefits from more data.</p>
<p><strong>Inference.</strong> Drafting uses EAGLE-2's context-aware dynamic tree; verification is the standard lossless procedure.</p>""",
                "method_diagrams": [
                    {"title": "EAGLE versus EAGLE-3 draft inputs", "ascii": """EAGLE:    f_top(t) --draft--> f_hat(t+1) --LM head--> token t+1
          step 2 input: f_hat(t+1)  (never seen in training -> drift)

EAGLE-3:  [f_low ; f_mid ; f_top](t) --fc--> draft --> token t+1 (token loss)
          training unrolls steps 1..k: step k reads draft's own outputs
          one forward pass with a tree attention mask ("training-time test")"""},
                ],
                "results_html": """<p>Evaluated on Vicuna 13B, LLaMA-Instruct 3.1 8B, LLaMA-Instruct 3.3 70B and DeepSeek-R1-Distill-LLaMA 8B over five tasks including MT-bench and GSM8K, against standard speculative sampling, PLD, Medusa, Lookahead, Hydra, HASS, EAGLE and EAGLE-2.</p>
<p>EAGLE-3 reaches speedups up to 6.5x at temperature 0, about 1.4x better than EAGLE-2, with longer average acceptance lengths, and its acceptance rate continues to rise with training data where EAGLE plateaus. In the SGLang framework on an H100 with LLaMA-Instruct 3.1 8B on MT-bench, it still delivers 1.38x throughput at batch size 64, where speculative decoding usually loses its benefit.</p>""",
                "results_chart": {"title": "Best-case speedup over vanilla decoding", "unit": "x", "note": "Abstract: EAGLE-3 up to 6.5x, about 1.4x over EAGLE-2; EAGLE-2 value derived as 6.5 / 1.4.",
                                  "bars": [{"label": "Vanilla decoding", "value": 1.0}, {"label": "EAGLE-2 (derived)", "value": 4.6}, {"label": "EAGLE-3", "value": 6.5}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>A draft model should be trained on the inputs it will see at inference, including its own mistakes; that single change unlocks data scaling.</li>
<li>Top-layer features are too specialized for multi-token drafting; mixing in intermediate layers helps.</li>
<li>EAGLE-3 became the default speculative method in SGLang and vLLM; P-EAGLE (NeurIPS 2026) parallelized its drafting.</li>
<li>Limitation: the draft must be trained per target model, and gains shrink at large batch sizes.</li>
</ul>""",
            },
        },
        {
            "slug": "suffixdecoding",
            "title": "SuffixDecoding: Extreme Speculative Decoding for Emerging AI Applications",
            "authors": "Gabriele Oliaro et al. (Carnegie Mellon University, Snowflake, Zipf AI)",
            "url": "https://openreview.net/forum?id=uwL0vbeEVn",
            "pdf": "https://arxiv.org/pdf/2411.04975",
            "topics": ["speculative decoding", "LLM serving"],
            "problem": "Agentic workloads (multi-agent pipelines, self-refinement loops, coding agents) issue highly repetitive requests whose outputs repeat long token sequences from prompts and earlier outputs. Model-based drafters spend GPU time per drafted token so they cannot speculate very far, and model-free n-gram methods speculate a fixed length regardless of how likely acceptance is.",
            "solution": "Cache prompts and previous outputs in suffix trees on the CPU, match the most recent generated tokens against them, and build a speculation tree from the most frequent continuations, adapting the number of drafted tokens to the length of the pattern match. Fall back to, or combine with, a model-based drafter such as EAGLE-3 when matches are weak.",
            "key_result": "Up to 3.9x speedup on agentic benchmarks such as SWE-Bench and Text-to-SQL, 2.2x faster than EAGLE-2/3 and 1.6x faster than Token Recycling (from the abstract).",
            "detail": {
                "problem_html": """<p>Agents do not look like chatbot traffic. An SQL agent runs the same classify, extract, generate and correct steps for every question; a coding agent repeatedly rewrites files it has already printed; refinement loops reproduce most of the previous draft. Outputs contain long spans that already exist in earlier prompts or outputs.</p>
<p>Exploiting this needs speculation that is both very cheap per drafted token, so long drafts are affordable, and adaptive, so long drafts are only proposed when they will likely be accepted. Model-based drafters (EAGLE) cost GPU time per token and have context limits; prompt-lookup decoding is cheap but always proposes a fixed number of tokens, wasting verification on improbable drafts.</p>""",
                "method_html": """<p><strong>Two suffix trees.</strong> A per-request tree indexes the current prompt and its generated tokens; a global tree indexes outputs of previous requests. Each node is a token and every path is a previously seen subsequence, with frequency counts. Lookup and update take about 20 microseconds per token on the CPU, so drafting uses no GPU.</p>
<p><strong>Pattern matching.</strong> At each step the last p generated tokens are matched in both trees. A long match means the model is likely repeating a known sequence.</p>
<p><strong>Adaptive speculation tree.</strong> From the matched node, SuffixDecoding greedily expands the most probable continuations using the frequency statistics, building a tree whose size grows with match length (alpha times p tokens), and scores candidate trees by estimated accepted tokens. Short matches yield tiny trees; long matches yield trees of dozens of tokens.</p>
<p><strong>Hybrid mode.</strong> When the suffix-tree confidence is low, the system uses EAGLE-3's drafts instead, so open-ended chat does not lose speed.</p>
<p>The method is implemented in vLLM and runs end to end inside the OpenHands agent.</p>""",
                "method_diagrams": [
                    {"title": "SuffixDecoding step", "ascii": """recent tokens: "... SELECT name FROM"
         |
         v  match last p tokens (CPU, ~20 us/token)
+------------------+   +-----------------------+
| per-request tree |   | global tree of past   |
| (prompt + output)|   | outputs (all requests)|
+------------------+   +-----------------------+
         \\ frequency-scored continuations /
          v                               v
   speculation tree, size ~ alpha * match length
          |
          v  one target forward pass verifies the tree -> accept prefix"""},
                ],
                "results_html": """<p>Run on an AWS p5.48xlarge (8x H100 80GB) with Llama-3.1-8B-Instruct at batch size 1. Workloads: SWE-Bench traces from OpenHands, AgenticSQL (a proprietary multi-agent text-to-SQL pipeline), and Spec-Bench as a non-agentic control. Baselines: EAGLE, EAGLE-2, EAGLE-3, prompt-lookup decoding and Token Recycling.</p>
<p>On agentic workloads SuffixDecoding reaches up to 3.9x speedup over vanilla decoding, 2.2x faster than EAGLE-2/3 and 1.6x faster than Token Recycling; EAGLE-family drafters could not run some SWE-Bench tasks beyond 8192 tokens of context. On Spec-Bench, where little repeats, the hybrid mode recovers EAGLE-3's speed. Live OpenHands runs also show faster end-to-end task completion including prefill and tool execution.</p>""",
                "results_chart": {"title": "Speedup over vanilla decoding on agentic workloads (best case)", "unit": "x", "note": "Abstract: SuffixDecoding up to 3.9x, 2.2x faster than EAGLE-2/3 and 1.6x faster than Token Recycling; baseline values derived from those ratios.",
                                  "bars": [{"label": "Vanilla", "value": 1.0}, {"label": "EAGLE-2/3 (derived)", "value": 1.77}, {"label": "Token Recycling (derived)", "value": 2.44}, {"label": "SuffixDecoding", "value": 3.9}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Agent traffic is repetitive, and the cheapest draft model is a data structure over what the system has already generated.</li>
<li>Speculation length should follow confidence: long matches justify long drafts, short ones do not.</li>
<li>Model-free and model-based drafting combine well; a hybrid avoids regressions on open-ended text.</li>
<li>Limitation: gains depend on repetition; single-turn, diverse requests see little benefit without the hybrid.</li>
</ul>""",
            },
        },
        {
            "slug": "elasticmm",
            "title": "ElasticMM: Efficient Multimodal LLMs Serving with Elastic Multimodal Parallelism",
            "authors": "Zedong Liu et al. (Institute of Computing Technology CAS, National University of Singapore, University of Chinese Academy of Sciences)",
            "url": "https://openreview.net/forum?id=Zd6VyjmN1S",
            "pdf": "https://arxiv.org/pdf/2507.10069",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "Multimodal LLMs add image preprocessing and encoding stages and much longer contexts, yet serving systems run every stage of every request type on the same instances. Image encoding and long multimodal prefills then inflate time to first token, text-only and multimodal requests batch poorly together, and fixed parallelism cannot match stages with very different scaling behaviour.",
            "solution": "Elastic Multimodal Parallelism: split requests into modality groups (text-only and multimodal) with their own instances and a modality-aware load balancer that moves GPUs between groups as load shifts; decouple encoding, prefill and decode into stages whose parallelism and instance count are adjusted by elastic partition scheduling; and add unified multimodal prefix caching and non-blocking encoding.",
            "key_result": "Compared with state-of-the-art serving systems, TTFT reduced by up to 4.2x and throughput 3.2 to 4.5x higher while meeting SLOs (from the abstract).",
            "detail": {
                "problem_html": """<p>A multimodal request passes through image preprocessing, a vision encoder, then the language model's prefill and decode. The extra stages add computation and multiply context length because each image expands into many tokens. Encoder-decoder MLLMs such as Llama-3.2-Vision also add cross-attention layers, so text-only and multimodal requests have different compute shapes and batch inefficiently together.</p>
<p>Existing serving systems (vLLM and its relatives) couple everything on one instance. Under heavy multimodal load, encoding and long prefills block other work and TTFT climbs. Multimodal traffic is also bursty, with sudden spikes in image requests, and the stages scale differently: encoding and prefill benefit from many GPUs, decode does not. Static allocation, even with prefill-decode disaggregation as in DistServe, cannot follow these shifts.</p>""",
                "method_html": """<p><strong>Modality groups.</strong> Text-only and multimodal requests are served by separate instance groups. A modality-aware load balancer monitors per-group load and reallocates GPUs between groups, scaling the multimodal group up during image bursts and back down afterwards.</p>
<p><strong>Stage decoupling with elastic partition scheduling.</strong> Within the multimodal group, encoding, prefill and decode run on separate instances. The scheduler chooses, per stage, how many instances and what degree of parallelism to use, and can expand compute-heavy stages (encode, prefill) across more GPUs while shrinking decode, then rebalance as the request mix changes.</p>
<p><strong>Unified multimodal prefix cache.</strong> Both image embeddings and KV caches of shared prefixes are cached and reused, so repeated images or prompts skip encoding and prefill and avoid transfers between stages.</p>
<p><strong>Non-blocking encoding.</strong> Encoding runs asynchronously so a request's text prefill and other requests' work are not stalled waiting for the vision encoder.</p>""",
                "method_diagrams": [
                    {"title": "ElasticMM resource layout", "ascii": """requests --> modality-aware load balancer
               |                         |
        text-only group             multimodal group
        [prefill+decode]     [encode] -> [prefill] -> [decode]
                               ^  elastic partition scheduling:
                               |  GPUs/parallelism per stage change with load
        <---- GPUs move between groups when image traffic bursts ---->
prefix cache: image embeddings + KV of shared prefixes, reused across stages"""},
                ],
                "results_html": """<p>Testbed: one server with eight A800 80GB GPUs linked by 400 GB/s NVLink. Models: Llama3.2-Vision-11B (encoder-decoder) and Qwen2.5-VL-7B (decoder-only). Workloads: VisualWebInstruct and ShareGPT-4o with Poisson arrivals and production trace shapes. Baselines: vLLM v0.6.6 (coupled) and DistServe extended to multimodal inference (encode and prefill colocated, decode separated, static allocation).</p>
<p>ElasticMM has the lowest input and output latency at every load. On ShareGPT-4o it reduces TTFT by up to 4.2x for Qwen2.5-VL and 3.5x for Llama3.2-Vision; on VisualWebInstruct by up to 3.7x and 2.9x. Maximum throughput under SLO is 3.2 to 4.5x that of vLLM; DistServe helps somewhat but its static split saturates at high request rates.</p>""",
                "results_chart": {"title": "TTFT reduction over vLLM, ShareGPT-4o and VisualWebInstruct", "unit": "x", "note": "Section 4.2: up to 4.2x (Qwen2.5-VL) and 3.5x (Llama3.2-Vision) on ShareGPT-4o; 3.7x and 2.9x on VisualWebInstruct.",
                                  "bars": [{"label": "Qwen2.5-VL, ShareGPT-4o", "value": 4.2}, {"label": "Llama3.2-Vision, ShareGPT-4o", "value": 3.5}, {"label": "Qwen2.5-VL, VisualWebInstruct", "value": 3.7}, {"label": "Llama3.2-Vision, VisualWebInstruct", "value": 2.9}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Disaggregation generalizes beyond prefill and decode: for MLLMs the encoder is a third stage with its own scaling.</li>
<li>Static splits fail under bursty modality mixes; resources must move between modality groups and stages at runtime.</li>
<li>Caching image embeddings alongside KV is a cheap win for repeated images.</li>
<li>Limitation: evaluated on a single 8-GPU node; multi-node elasticity is future work.</li>
</ul>""",
            },
        },
        {
            "slug": "flashmoe",
            "title": "FlashMoE: Fast Distributed MoE in a Single Kernel",
            "authors": "Osayamen Aimuyo et al. (Stanford University, Cornell University)",
            "url": "https://openreview.net/forum?id=EZfDHprhZM",
            "pdf": "https://arxiv.org/pdf/2506.04667",
            "topics": ["MoE systems", "collective communication", "GPU kernels"],
            "problem": "Distributed MoE layers alternate gating, an all-to-all dispatch, expert FFNs and an all-to-all combine. Existing implementations launch many kernels per layer from the CPU and use bulk-synchronous collectives, so GPUs sit idle between kernels, one straggler stalls everyone, and padded payloads waste network bandwidth; communication can take 68% of runtime.",
            "solution": "Fuse the whole distributed MoE layer into one persistent GPU kernel. Inside it, thread blocks act as schedulers, processors and communicators: tokens are sent to remote experts with one-sided, device-initiated RDMA as soon as they are ready, expert tiles are computed as their inputs arrive, and results are written back directly, pipelining dispatch, compute and combine at tile granularity with no CPU involvement.",
            "key_result": "On an 8-H100 node with up to 128 experts and 16K-token sequences, compared with the best existing baselines, throughput rises up to 5.7x and latency falls up to 6x, with GPU utilization up to 9x and overlap of compute and communication up to 4x better, despite running in FP32 against their FP16 (from the abstract).",
            "detail": {
                "problem_html": """<p>With expert parallelism each GPU hosts a subset of experts, and every MoE layer needs two all-to-all exchanges: dispatch tokens to experts and combine the results. All-to-all is hard to optimize and sensitive to stragglers, and prior work reports it can take up to 68% of runtime.</p>
<p>Systems such as FasterMoE, Comet and Megatron overlap communication with computation by splitting work into chunks, but they launch many kernels per layer from the host. Each launch adds jitter that differs across GPUs (worsening stragglers), introduces synchronization points, and forces round trips through global memory at kernel boundaries. CUDA graphs cannot help because the routing is dynamic. Bulk-synchronous collectives also send padded buffers sized to capacity, so sparse routing still moves dense payloads.</p>""",
                "method_html": """<p><strong>One persistent kernel.</strong> FlashMoE launches a single kernel that lives for the whole MoE layer. Its thread blocks and warps take three actor roles: Processors perform the compute (GEMM tiles and element-wise work), a Scheduler assigns ready tasks to free thread blocks, and a Subscriber decodes tile packets arriving from peer GPUs into new tasks.</p>
<p><strong>Device-initiated one-sided communication.</strong> Instead of NCCL all-to-all, tokens are written to remote GPUs' symmetric buffers with NVSHMEM put operations issued from the GPU, with flags to signal arrival. Only the tokens actually routed to an expert are sent, removing padding (the paper calls this payload efficiency).</p>
<p><strong>Tile-level pipelining.</strong> As soon as a tile of tokens for a local expert arrives, a processor block computes that tile of the expert FFN and immediately sends the result back toward its source. Dispatch, compute and combine for different tiles run concurrently, so there are no idle gaps between phases and no CPU in the loop.</p>
<p><strong>Task abstraction.</strong> Work is expressed as typed tasks in queues, which lets the kernel adapt to dynamic routing within one launch.</p>""",
                "method_diagrams": [
                    {"title": "Baseline MoE layer versus FlashMoE", "ascii": """baseline (host-driven, many kernels):
CPU:  launch gate | launch A2A | launch experts | launch A2A | ...
GPU:  [gate]  idle [  wait  ] [expert][expert]  [  wait  ]
NIC:          [ A2A dispatch ]                [ A2A combine ]

FlashMoE (one persistent kernel, device-initiated RDMA):
GPU:  [gate|tile1 send|tile1 FFN|tile1 return|tile2 FFN|tile3 ...]
NIC:       [put t1][put t2][put t3][ret t1][ret t2]...  overlapped
CPU:  launch once"""},
                ],
                "results_html": """<p>Single server with 8 H100 80GB GPUs over NVLink, PyTorch 2.6 and CUDA 12.8; MoE layers with 16 heads, embedding 2048, FFN size 2048, top-2 routing, capacity factor 1.0, forward pass only, compared with Comet, FasterMoE, Megatron-CUTLASS and Megatron with Transformer Engine (and DeepEP plus Megatron for utilization). FlashMoE runs in FP32 while baselines use FP16, which doubles its data volume.</p>
<p>Forward latency is up to 4.6x lower than Megatron-TE on 4 GPUs at 16K tokens and up to 6.4x lower on 8 GPUs. Average SM utilization is 93.17%, versus 9.67% for FasterMoE, 13.55% for DeepEP plus Megatron and 42.31% for Comet. Throughput scales linearly to 17.7 million tokens per second on 8 GPUs, 5.7x FasterMoE and 4.9x Megatron.</p>""",
                "results_chart": {"title": "Average SM utilization during the MoE forward pass", "unit": "%", "note": "Section 4.2 and Figure 9 (E = 64, k = 2).",
                                  "bars": [{"label": "FasterMoE", "value": 9.67}, {"label": "DeepEP + Megatron", "value": 13.55}, {"label": "Comet", "value": 42.31}, {"label": "FlashMoE", "value": 93.17}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>For sparse, dynamic layers, kernel launches and bulk-synchronous collectives are the bottleneck, not FLOPs.</li>
<li>Device-initiated, one-sided transfers let communication follow the routing exactly, removing padding and host synchronization.</li>
<li>Megakernel designs (one persistent kernel per layer or model) became an active direction for both MoE and dense inference.</li>
<li>Limitation: single-node evaluation, forward pass only, and FP16 support was incomplete at publication.</li>
</ul>""",
            },
        },
        {
            "slug": "retrievalattention",
            "title": "RetrievalAttention: Accelerating Long-Context LLM Inference via Vector Retrieval",
            "authors": "Di Liu et al. (Shanghai Jiao Tong University, Fudan University, Microsoft Research)",
            "url": "https://openreview.net/forum?id=8z3cOVER4z",
            "pdf": "https://arxiv.org/pdf/2409.10516",
            "topics": ["long-context serving", "KV cache"],
            "problem": "Long contexts make the KV cache huge (Llama-3-8B needs about 125 GB per million tokens) and make each decode step read all of it. Each query attends strongly to only a few keys, but static or heuristic selection (StreamingLLM, SnapKV, Quest, InfLLM) misses the dynamically important ones, and off-the-shelf nearest-neighbour indexes fail because attention queries and keys come from different distributions.",
            "solution": "Keep a small static set of KV entries (initial tokens and a recent window) on the GPU, offload the rest to CPU memory under an approximate nearest-neighbour index, and at each decode step retrieve the keys with the largest inner product with the current query. The index is attention-aware: it is built using query vectors observed during prefill so that out-of-distribution queries still find their keys. GPU and CPU partial attentions are merged.",
            "key_result": "Near full-attention accuracy while accessing only 1 to 3% of the KV data, and an 8B model handles 128K tokens on a single 24 GB RTX 4090 at 0.107 seconds per token (from the abstract).",
            "detail": {
                "problem_html": """<p>Two costs grow with context: KV memory, which exceeds GPU capacity at hundreds of thousands of tokens, and per-token decode latency, which is proportional to the number of keys read. Attention is dynamically sparse: each query interacts strongly with a small and changing subset of keys. Methods that exploit this either fix the subset statically (StreamingLLM, SnapKV) or estimate it heuristically per block or page (InfLLM, Quest, InfiniGen), and both lose accuracy on tasks such as KV retrieval where the needed tokens shift with each query.</p>
<p>Finding the keys with maximum inner product with a query is exactly maximum inner product search, which ANNS indexes solve in sublinear time. But standard indexes assume queries and data share a distribution. Attention queries and keys come from different projection matrices; the authors measure queries more than 10x farther (Mahalanobis distance) from keys than in-distribution queries, and an off-the-shelf index then needs to scan 30% or more of the keys to be accurate.</p>""",
                "method_html": """<p><strong>CPU-GPU split.</strong> Following StreamingLLM's observation that initial tokens and a recent window are always important, those KV entries stay on the GPU and are attended to exactly. All other KV vectors are moved to CPU memory after prefill.</p>
<p><strong>Attention-aware index.</strong> For the offloaded keys of each head, a proximity-graph index is built using the query vectors from prefill as guides: each prefill query is linked to its true top keys, and the key graph is constructed from these query-to-key relationships (the projection technique of the cross-modal RoarGraph index). Searches by decode-time queries then follow edges that reflect how queries actually reach keys, avoiding the OOD failure.</p>
<p><strong>Decode step.</strong> The GPU computes attention over its resident keys while the CPU searches the index for the top-k (for example 100) keys of the current query and computes attention over them. The two partial results are combined with the usual log-sum-exp rescaling, which yields the attention over the union of both sets.</p>""",
                "method_diagrams": [
                    {"title": "Decode step in RetrievalAttention", "ascii": """query q_t (per head)
   |                                   |
   v                                   v
GPU: static KV (first tokens +      CPU: ANNS index over offloaded KV
     recent window), exact attn          built with prefill queries
   |                                     top-k inner-product search (~1-3%)
   |                                     partial attention on retrieved KV
   +------------> merge (log-sum-exp) <--+
                       |
                 attention output, full-attention accuracy"""},
                ],
                "results_html": """<p>Main testbed: one RTX 4090 (24 GB) with an Intel i9-10900X and 128 GB DRAM, single-batch decoding, with A100 results in the appendix. Models are long-context versions of Llama-3-8B, Yi-6B and Yi-9B; benchmarks are InfiniteBench, RULER and Needle in a Haystack. Baselines: full attention with and without KV cache (vLLM), StreamingLLM, SnapKV, InfLLM, Quest, InfiniGen, and Faiss Flat and IVF indexes.</p>
<p>RetrievalAttention matches full-attention accuracy on InfiniteBench and RULER, and with more retrieved tokens reaches nearly full accuracy on KV retrieval, where InfLLM and Quest collapse. Flat and IVF must scan 100% and 30% of keys for the same accuracy, versus 1 to 3%. An 8B model decodes 128K-token contexts on the 4090 at 0.107 s per token, where vLLM runs out of memory.</p>""",
                "results_chart": None,
                "results_ascii": """fraction of keys scanned per decode step for full-attention accuracy
Faiss Flat (exact)   |##################################################| 100%
Faiss IVF            |###############                                   |  30%
RetrievalAttention   |#                                                 | 1-3%""",
                "takeaways_html": """<ul>
<li>Decode-time attention is a vector search problem; using an index turns per-token cost from linear to sublinear in context.</li>
<li>Attention queries are out of distribution for keys, so the index must be built with real queries in mind.</li>
<li>Splitting static-important tokens (GPU) from dynamic retrieval (CPU) lets a consumer GPU serve 128K contexts.</li>
<li>Follow-ups (RetroInfer, MagicPIG and others) combined retrieval with sampling and GPU-side indexes.</li>
<li>Limitation: index construction adds prefill-time cost and the evaluation is single batch.</li>
</ul>""",
            },
        },
        {
            "slug": "llm-nondeterminism",
            "title": "Understanding and Mitigating Numerical Sources of Nondeterminism in LLM Inference",
            "authors": "Jiayi Yuan et al. (Rice University, University of Minnesota, Adobe)",
            "url": "https://openreview.net/forum?id=Q3qAsZAEZw",
            "pdf": "https://arxiv.org/pdf/2506.09501",
            "topics": ["LLM serving", "numerical precision"],
            "problem": "Benchmark results are assumed reproducible under greedy decoding with a fixed seed, but floating-point addition is not associative, so changing batch size, GPU count or GPU type changes the reduction order and the logits. Under BF16 these tiny differences flip early tokens, and in long reasoning chains they cascade into different answers.",
            "solution": "Systematically measure output divergence across 12 runtime configurations (2 GPU types, 2 GPU counts, 3 batch sizes) and three precisions, for greedy decoding and sampling, with metrics for accuracy spread, length spread, divergence position and top-1 probability noise; then propose LayerCast, an inference pipeline that stores weights in 16-bit but computes everything in FP32.",
            "key_result": "Under BF16 greedy decoding, DeepSeek-R1-Distill-Qwen-7B can swing by as much as 9% in accuracy, and its answers by as much as 9,000 tokens in length, purely as a function of GPU count, GPU type and batch size; FP32 makes runs near deterministic (from the abstract).",
            "detail": {
                "problem_html": """<p>Researchers commonly report one greedy run, or a mean and standard deviation over sampled runs, and assume system configuration does not matter. In practice the order of floating-point reductions inside matrix multiplies and attention depends on tensor-parallel degree, batch size (which changes kernel tiling) and GPU architecture. With finite precision, (a + b) + c differs from a + (b + c).</p>
<p>In BF16, with only 8 bits of mantissa, these differences are large enough to change which token has the highest probability when two candidates are close. For reasoning models generating tens of thousands of tokens, one flipped early token sends the chain of thought elsewhere, so the final answer and its length change.</p>""",
                "method_html": """<p><strong>Controlled study.</strong> Four models (DeepSeek-R1-Distill-Qwen-7B, DeepSeek-R1-Distill-Llama-8B, Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct, plus Qwen3-32B in the appendix) on AIME'24, MATH500, LiveCodeBench easy, medium and hard and GPQA Diamond, served by vLLM (with Transformers as a check), across all 12 combinations of L40S or A100, 2 or 4 GPUs, and batch size 8, 16 or 32, in BF16, FP16 and FP32.</p>
<p><strong>Metrics.</strong> For greedy decoding: standard deviation of accuracy across the 12 configurations, standard deviation of output length per example, the divergence index (first token position where responses differ), and the standard deviation of the top-1 token probability before divergence. For sampling: Pass@1 mean and spread across configurations.</p>
<p><strong>LayerCast.</strong> Keep weights in BF16 in memory to retain the memory savings, but cast each layer's weights to FP32 just in time and perform all arithmetic in FP32. This gives FP32-level reproducibility at close to BF16 memory cost.</p>""",
                "method_diagrams": [
                    {"title": "How a reduction-order change becomes a different answer", "ascii": """same prompt, same seed, greedy
config A (bs=32, 4 GPUs) : logits  p(x)=0.501  p(y)=0.499  -> picks x
config B (bs=8,  4 GPUs) : logits  p(x)=0.499  p(y)=0.501  -> picks y
                                  ^ BF16 rounding, different sum order
token 200: x ... long chain ... answer 480
token 200: y ... "Wait, no" ... different chain, different answer
LayerCast: weights stored BF16 -> cast per layer -> FP32 math -> stable"""},
                ],
                "results_html": """<p>FP32 yields near-zero accuracy spread across the 12 configurations, FP16 moderate spread, and BF16 substantial spread. The effect is strongest for reasoning models: DeepSeek-R1-Distill-Qwen-7B in BF16 varies by up to 9% in AIME'24 accuracy and by up to 9,000 tokens in response length. Responses diverge earlier in BF16, and the top-1 probability noise before divergence is largest in BF16. Under sampling, the variance attributed to the model is inflated by numerical variance, so reported error bars overstate model uncertainty.</p>
<p>LayerCast achieves reproducibility close to full FP32 while keeping 16-bit weight storage.</p>""",
                "results_chart": None,
                "results_ascii": """std of AIME'24 accuracy over 12 configs, DeepSeek-R1-Distill-Qwen-7B
BF16  |##########################  (up to 9%)
FP16  |########
FP32  |  ~0""",
                "takeaways_html": """<ul>
<li>Greedy decoding is not deterministic across system configurations; batch size, GPU count and GPU type must be reported with results.</li>
<li>BF16 is the main culprit; FP16 helps and FP32 nearly eliminates the variation.</li>
<li>Store in 16-bit, compute in 32-bit (LayerCast) is a cheap fix when reproducibility matters.</li>
<li>Batch-invariant kernels in serving engines later targeted the same issue from the kernel side.</li>
<li>Limitation: FP32 compute is slower; the study covers models up to 32B on two GPU types.</li>
</ul>""",
            },
        },
    ],
}
