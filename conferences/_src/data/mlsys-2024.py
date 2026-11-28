CONF = {
    "conf": "mlsys", "year": 2024, "name": "MLSys 2024",
    "full_name": "Seventh Annual Conference on Machine Learning and Systems",
    "dates": "May 13 to 16, 2024, Santa Clara, CA",
    "url": "https://proceedings.mlsys.org/paper_files/paper/2024",
    "status": "held",
    "topics": ["LLM serving", "quantization", "KV cache", "multi-LoRA serving", "MoE", "GPU kernels"],
    "summary_html": """<p>MLSys 2024 (37 papers, Proceedings of Machine Learning and Systems volume 6) was the first edition of the conference dominated by large language model inference. Roughly a third of the program was about making a trained LLM cheaper to run: shrinking its weights, shrinking its KV cache, batching many fine-tuned variants on one GPU, or writing faster decode kernels. MLSys 2023 (46 papers) had been mostly about training (MegaBlocks, Tutel, activation recomputation, pipeline parallelism), federated learning and GNNs, with Google's Efficiently Scaling Transformer Inference as the main LLM serving paper; in 2024 the center of gravity moved to serving.</p>
<p>Three clusters stand out. <strong>Quantization as a systems problem</strong>: <strong>AWQ</strong> (weight-only 4-bit, widely adopted by vLLM, TGI and other serving stacks), <strong>Atom</strong> (4-bit weights and activations for throughput serving) and <strong>QMoE</strong> (sub-1-bit trillion-parameter MoE). <strong>Multi-tenant LoRA serving</strong>: <strong>Punica</strong> and <strong>S-LoRA</strong> both showed that thousands of adapters can share one base model in a single batch. <strong>KV cache and attention</strong>: <strong>Prompt Cache</strong> reused attention states across prompts, <strong>Keyformer</strong> evicted unimportant tokens, and <strong>FlashDecoding++</strong> rebuilt the decode kernels. <strong>Vidur</strong> added a simulator for picking serving configurations, and <strong>Lancet</strong> carried the MoE communication-overlap theme on the training side.</p>""",
    "papers": [
        {
            "slug": "awq",
            "title": "AWQ: Activation-aware Weight Quantization for On-Device LLM Compression and Acceleration",
            "authors": "Ji Lin et al. (MIT, Shanghai Jiao Tong University, NVIDIA, Tsinghua University, MIT-IBM Watson AI Lab, UMass Amherst)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/42a452cbafa9dd64e9ba4aa95cc1ef21-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/42a452cbafa9dd64e9ba4aa95cc1ef21-Paper-Conference.pdf",
            "topics": ["quantization", "LLM serving"],
            "problem": "Token generation on a single device is memory-bandwidth bound: every decode step streams all FP16 weights from DRAM. Round-to-nearest 4-bit quantization loses accuracy, and reconstruction methods such as GPTQ can overfit their calibration set and generalize poorly to other domains and modalities.",
            "solution": "Observe that a tiny fraction of weight channels matters most, and that they are identified by large activation magnitudes rather than large weights. Instead of keeping those channels in FP16 (which is hardware-unfriendly), scale them up before quantization with a per-channel factor found by a small grid search, then run 4-bit weights through TinyChat, an inference engine with fused dequantize-and-multiply kernels.",
            "key_result": "Better perplexity than round-to-nearest and GPTQ across LLaMA and Llama-2 sizes, and more than 3x speedup over the Hugging Face FP16 implementation on desktop and mobile GPUs, enough to run Llama-2-70B on a mobile GPU (from the abstract).",
            "detail": {
                "problem_html": """<p>On edge devices LLM inference runs at batch size 1. The paper profiles Llama-2-7B on an RTX 4090: generating 20 tokens takes 310 ms while processing a 200-token prompt takes only 10 ms, and the generation phase has very low arithmetic intensity. The cost is dominated by <strong>loading weights</strong>, not by activations, so weight-only quantization (W4A16) is the right lever: it quarters the bytes moved per step.</p>
<p>The obstacle is accuracy. Plain round-to-nearest (RTN) INT3 or INT4 hurts perplexity. GPTQ compensates errors with second-order information, but it reconstructs layer outputs on a calibration set and can overfit to it, which is a problem for generalist and multi-modal models. Keeping a small set of important weights in FP16 fixes accuracy but creates mixed-precision kernels that are slow.</p>""",
                "method_html": """<p><strong>Salient channels by activation.</strong> AWQ finds that protecting about 0.1% to 1% of weight channels sharply reduces quantization error, and that the right channels to protect are those whose <em>input activations</em> are large, because they process the most important features. Weight magnitude is a poor indicator.</p>
<p><strong>Scaling instead of mixed precision.</strong> The analysis of quantization error shows that multiplying a salient channel by a factor s greater than 1 before quantization, and dividing the corresponding activation by s, reduces that channel's relative error while every weight stays INT4. The inverse scale is folded into the preceding operator, so there is no runtime cost.</p>
<p><strong>Search, not training.</strong> The per-channel scales are parameterized by the average activation magnitude raised to a power alpha, and alpha is chosen by a grid search (20 points) that minimizes the output error of each layer on a small calibration set from the Pile. No backpropagation or reconstruction is involved, which is why the method generalizes to instruction-tuned and vision-language models.</p>
<p><strong>TinyChat.</strong> To turn memory savings into speed, the authors build an inference framework with on-the-fly dequantization fused into the matrix-vector and matrix-matrix kernels (dequantized weights never touch DRAM), SIMD-aware weight packing for ARM CPUs, and kernel fusion for attention, layer norm and projections. Grouped quantization with group size 128 is used throughout.</p>""",
                "method_diagrams": [
                    {"title": "Activation-aware scaling of salient channels", "ascii": """calibration activations X ---> per-channel mean |x_j|
                                    |
                     s_j = mean|x_j| ^ alpha   (alpha: grid search)
                                    |
   W (FP16)  --- multiply column j by s_j ---> W' --- INT4 group quant -->
   X         --- divide channel j by s_j ---> folded into previous op

   salient channel j: larger s_j -> smaller relative rounding error
   all weights stay INT4, no FP16 islands, no mixed-precision kernel"""},
                    {"title": "TinyChat decode step", "ascii": """DRAM: INT4 weights (1/4 bytes)
        |  load
        v
  [ fused kernel: unpack -> dequant to FP16 in registers -> GEMV ]
        |
  activations FP16 -> next layer (fused norm / attention kernels)"""},
                ],
                "results_html": """<p>Quantization quality is measured mainly by WikiText-2 perplexity on LLaMA and Llama-2 (7B to 70B) with INT3 and INT4 group-128 weights, against RTN and GPTQ with and without reordering. In Table 4 of the paper AWQ gives the best perplexity in every configuration, for example Llama-2-7B INT3: RTN 6.66, GPTQ 6.43, AWQ 6.24 (FP16 is 5.47). It also quantizes Mistral-7B and Mixtral-8x7B, instruction-tuned Vicuna and the multi-modal OpenFlamingo-9B and LLaVA-13B.</p>
<p>On the systems side, TinyChat with 4-bit AWQ reaches more than <strong>3x</strong> speedup over the Hugging Face FP16 implementation across model families on desktop and mobile GPUs. The paper reports running Llama-2-70B on a single Jetson Orin with 64 GB and a 13B model at about 30 tokens/s on a laptop RTX 4070 with 8 GB.</p>""",
                "results_chart": {"title": "Llama-2-7B INT3 g128 WikiText-2 perplexity (lower is better)", "unit": "PPL", "note": "Table 4 of the paper; FP16 reference is 5.47.",
                                  "bars": [{"label": "RTN", "value": 6.66}, {"label": "GPTQ", "value": 6.43}, {"label": "GPTQ-R", "value": 6.42}, {"label": "AWQ", "value": 6.24}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>For batch-1 generation, weight bytes are the bottleneck, so weight-only 4-bit quantization pays off directly in latency.</li>
<li>Importance is a property of activations: scale salient channels instead of keeping them in high precision.</li>
<li>No reconstruction means less overfitting to calibration data, which matters for general-purpose and multi-modal models.</li>
<li>AWQ became one of the most widely deployed LLM quantization formats; the paper notes adoption in FastChat, vLLM, Hugging Face TGI and LMDeploy.</li>
<li>Limitation: W4A16 does not speed up large-batch, compute-bound serving, which is what Atom and later QServe address.</li>
</ul>""",
            },
        },
        {
            "slug": "atom",
            "title": "Atom: Low-Bit Quantization for Efficient and Accurate LLM Serving",
            "authors": "Yilong Zhao et al. (Shanghai Jiao Tong University, University of Washington, Peking University, OctoAI, Carnegie Mellon University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/5edb57c05c81d04beb716ef1d542fe9e-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/5edb57c05c81d04beb716ef1d542fe9e-Paper-Conference.pdf",
            "topics": ["quantization", "LLM serving"],
            "problem": "Batched LLM serving is compute bound, so weight-only quantization does not help much, and INT8 weight-activation quantization cannot use the much faster INT4 tensor cores. Existing 4-bit weight-activation methods lose too much accuracy because activations contain outlier channels.",
            "solution": "Quantize both weights and activations to 4 bits with three accuracy tricks: reorder channels so a few outlier channels are kept in INT8, apply fine-grained group quantization to the rest, and quantize the KV cache too. Fuse reordering, quantization and dequantization into the GEMM and attention kernels so the low-bit arithmetic delivers real throughput.",
            "key_result": "Up to 7.73x higher end-to-end throughput than FP16 and 2.53x over INT8 quantization at the same latency target, with negligible accuracy loss (from the abstract).",
            "detail": {
                "problem_html": """<p>Serving providers batch many requests to amortize weight loading. At large batch sizes the linear layers are compute bound, so the precision of the arithmetic matters. An A100 offers 1248 TOPS of INT4, 624 TOPS of INT8 and 312 TFLOPS of FP16 tensor-core throughput. Weight-only schemes (AWQ, GPTQ) must dequantize weights back to FP16 before multiplying, so they still run FP16 math and lose their edge as batch size grows.</p>
<p>INT8 weight-activation quantization (LLM.int8(), SmoothQuant) is accurate but leaves the INT4 units idle and only halves the memory of weights and KV cache. Prior 4-bit weight-activation methods (OmniQuant, QLLM) show large perplexity increases, mainly because a few activation channels carry outliers that dominate the quantization range.</p>""",
                "method_html": """<p><strong>Mixed precision through reordering.</strong> Outlier channels are identified offline from calibration data (128 channels with the largest square sums). At runtime the activation matrix is reordered so those channels are contiguous; the weight matrix is reordered once, statically. The outlier block is kept in INT8 and the rest in INT4, so the GEMM becomes a regular low-bit GEMM plus a small high-bit part.</p>
<p><strong>Fine-grained group quantization.</strong> Normal channels are quantized in groups of 128 with their own scales, for both weights (with GPTQ) and activations (dynamically, per token). Clipping factors are found by grid search.</p>
<p><strong>Quantized KV cache.</strong> Keys and values are stored in 4 bits with asymmetric quantization, which shrinks the memory bound attention traffic and leaves room for bigger batches.</p>
<p><strong>Fused kernels.</strong> Reordering and quantization are fused into the preceding operators, dequantization is fused into the INT4 GEMM epilogue, and the attention kernel (built on FlashInfer) reads the low-bit KV cache directly. These fusions keep the overhead of the extra steps small relative to the INT4 speedup.</p>""",
                "method_diagrams": [
                    {"title": "Atom linear layer", "ascii": """activation X (FP16, per token)
   |
   | reorder channels (outlier indices known from calibration)
   v
 [ normal channels | outlier channels ]
   | group quant INT4  | INT8
   v                   v
 [ fused INT4 GEMM ] + [ INT8 GEMM ]  <- weights reordered + quantized offline
   |
   +--> dequant in epilogue --> FP16 output
KV cache stored in INT4 -> fused attention reads it directly"""},
                ],
                "results_html": """<p>Accuracy is measured on Llama models from 7B to 65B. With W4A4, Atom loses only 2.3%, 1.7%, 0.4% and 1.4% average zero-shot accuracy at 7B, 13B, 30B and 65B relative to FP16, while SmoothQuant, OmniQuant and QLLM lose 9.6% to 23.8% in the same setting. Perplexity on Llama-65B rises by less than 0.4 on WikiText2, PTB and C4.</p>
<p>Efficiency is measured on a 24 GB RTX 4090. For end-to-end numbers Atom is integrated into the Punica serving framework, with request lengths drawn from ShareGPT and batch sizes from 8 to 256 (batches that exceed GPU memory are simulated by reusing smaller KV caches with the same access pattern). End-to-end throughput reaches up to <strong>7.73x</strong> over FP16 and <strong>2.53x</strong> over INT8 at a similar per-token latency target; under a fixed memory budget Atom fits larger batches, which is where much of the gain over W8A8 comes from. An ablation on Llama-7B shows that plain W4A4 round-to-nearest gives perplexity 2315, while outlier handling, grouping, clipping and GPTQ bring it to 6.16 with an INT4 KV cache (FP16 is 5.68).</p>""",
                "results_chart": {"title": "End-to-end serving throughput (higher is better)", "unit": "x vs FP16", "note": "Abstract: up to 7.73x over FP16 and 2.53x over INT8; INT8 bar derived as 7.73 / 2.53.",
                                  "bars": [{"label": "FP16", "value": 1.0}, {"label": "INT8 (W8A8)", "value": 3.06}, {"label": "Atom W4A4", "value": 7.73}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Which quantization helps depends on the regime: weight-only for small batches, weight-activation for large batches.</li>
<li>Outliers can be handled with regular kernels if channels are reordered so the high-precision part is a contiguous block.</li>
<li>Quantizing the KV cache is as important for serving throughput as quantizing weights, because it sets the batch size.</li>
<li>Limitation: W4A4 needs INT4 tensor cores and per-token dynamic quantization; follow-up work (QServe, MLSys 2025) argued W4A8KV4 is a better trade-off on data-center GPUs.</li>
</ul>""",
            },
        },
        {
            "slug": "punica",
            "title": "Punica: Multi-Tenant LoRA Serving",
            "authors": "Lequn Chen et al. (University of Washington, Duke University, OctoAI)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/054de805fcceb78a201f5e9d53c85908-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/054de805fcceb78a201f5e9d53c85908-Paper-Conference.pdf",
            "topics": ["multi-LoRA serving", "GPU kernels", "LLM serving"],
            "problem": "Providers host many LoRA fine-tunes of the same base model. Serving each as an independent model wastes GPUs: n adapters seem to need n copies of the base weights, and batching only works for requests to the same model.",
            "solution": "Keep a single copy of the base model per GPU and add each request's low-rank delta with a new CUDA kernel, Segmented Gather Matrix-Vector multiplication (SGMV), that batches requests for different adapters together. A cluster scheduler packs requests onto as few GPUs as possible and migrates requests to consolidate load.",
            "key_result": "12x higher throughput than state-of-the-art LLM serving systems on a fixed GPU cluster when serving multiple LoRA models, adding only 2 ms latency per token (from the abstract).",
            "detail": {
                "problem_html": """<p>LoRA fine-tuning adds two small matrices A and B per layer (rank around 16) and leaves the base weights W unchanged, so each adapter is only 0.1% to 1% of the model. A natural serving approach is to merge W + AB and treat each fine-tune as its own model, which forfeits the sharing: n models need n times the GPU memory, and requests for different adapters cannot share a batch.</p>
<p>Batching matters most in the decode stage. On an A100, raising the decode batch from 1 to 32 increases step latency only from 11 ms to 13 ms for short sequences. Without cross-adapter batching, a multi-tenant workload where each request targets a different adapter gets batch size 1 and wastes the GPU.</p>""",
                "method_html": """<p><strong>Split the computation.</strong> For a batch of requests, the backbone projection x W is computed once for everyone with a normal GEMM. The LoRA addon x A_i B_i differs per request; Punica computes it with SGMV.</p>
<p><strong>SGMV kernel.</strong> Requests are ordered so those using the same adapter are contiguous, forming segments. The kernel gathers each segment's adapter matrices and computes Y[s_i:s_(i+1)] += X[s_i:s_(i+1)] @ W_i for all segments in one launch, using tensor cores. Grouping by adapter raises arithmetic intensity when several requests share an adapter, and the paper finds batching different adapters costs almost the same as batching the same one.</p>
<p><strong>Scheduling.</strong> A new request goes to the GPU with the largest current batch that still has room (max batch 32) and enough KV cache memory; this keeps busy GPUs busy and lets idle ones be released. Missing adapters are loaded asynchronously from host memory (about 2 ms for a whole adapter over PCIe Gen4) while the GPU keeps running other requests. When a GPU runs out of KV cache space, the newest request is migrated by cancelling it and re-running prefill on another GPU.</p>
<p><strong>Runtime details.</strong> A paged, batch-outermost KV cache layout enables continuous batching, FlashInfer handles batched prefill and decode attention, and prefill and decode requests share one batch for the dense projections.</p>""",
                "method_diagrams": [
                    {"title": "One batch, many adapters", "ascii": """batch rows (sorted by adapter):  r1 r2 | r3 | r4 r5 r6
                                   LoRA1   LoRA2  LoRA3
           +------------------------------+
x  ------->|  x @ W   (one GEMM, shared)  |--------+
           +------------------------------+        |
           +------------------------------+        v
x  ------->| SGMV: segment i uses A_i,B_i |----> y = xW + x A_i B_i
           +------------------------------+
GPU memory: 1 base model + many small A,B + paged KV cache"""},
                    {"title": "Cluster scheduling", "ascii": """new request (adapter k)
      |
scheduler --> pick GPU with LARGEST batch that has room + KV memory
      |            (adapter k missing? async H2D copy, ~2 ms)
      v
 GPU1 [32/32]  GPU2 [27/32] <-- goes here   GPU3 [0/32] -> can be released
KV memory full -> evict newest request -> re-prefill on another GPU"""},
                ],
                "results_html": """<p>Testbeds are a single A100 80GB server and two HGX A100 40GB servers (16 GPUs), with LoRA rank 16 on Llama-2 7B, 13B and 70B, and ShareGPT prompt and response lengths. Workloads vary adapter popularity from Distinct (every request a different adapter) to Identical. Baselines are Hugging Face Transformers with PEFT, DeepSpeed, FasterTransformer and vLLM; the latter two run backbone-only because they lacked LoRA support, and switching costs are ignored for all baselines.</p>
<p>The abstract's headline: on a fixed-size cluster Punica achieves <strong>12x higher throughput</strong> than state-of-the-art serving systems for multi-LoRA workloads, at a cost of about <strong>2 ms</strong> extra latency per token. Its throughput stays nearly flat across the Distinct, Uniform, Skewed and Identical distributions, while baselines collapse when requests target many different adapters.</p>""",
                "results_chart": {"title": "Multi-LoRA serving throughput (headline, abstract)", "unit": "x", "note": "Abstract: 12x higher throughput than state-of-the-art serving systems on the same GPUs.",
                                  "bars": [{"label": "Best baseline", "value": 1.0}, {"label": "Punica", "value": 12.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Fine-tuned variants of one base model should be served as one model plus per-request deltas.</li>
<li>A segmented gather kernel makes heterogeneous LoRA batches nearly as cheap as homogeneous ones.</li>
<li>Cheap adapter loading lets the scheduler ignore which adapters are resident and simply consolidate load.</li>
<li>SGMV-style kernels were adopted widely; multi-LoRA support in vLLM and SGLang builds on Punica and S-LoRA kernels.</li>
<li>Limitation: migration recomputes prefill rather than moving KV cache, and evaluation uses random adapter weights (fine for latency, silent on quality).</li>
</ul>""",
            },
        },
        {
            "slug": "s-lora",
            "title": "SLoRA: Scalable Serving of Thousands of LoRA Adapters",
            "authors": "Ying Sheng et al. (UC Berkeley, Stanford University, Shanghai Jiao Tong University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/906419cd502575b617cc489a1a696a67-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/906419cd502575b617cc489a1a696a67-Paper-Conference.pdf",
            "topics": ["multi-LoRA serving", "KV cache", "LLM serving"],
            "problem": "A base model can have thousands of LoRA adapters, far more than fit in GPU memory. Dynamically loading adapters of different ranks next to KV cache tensors of different lengths fragments GPU memory, and batching adapters of different ranks in non-contiguous memory needs new kernels and a new tensor-parallel layout.",
            "solution": "Keep all adapters in host memory and fetch only those needed by running requests. Manage adapter weights and KV cache in one paged memory pool (Unified Paging), compute batched LoRA with custom kernels that read non-contiguous pages directly, and add a tensor-parallel scheme that keeps LoRA communication small.",
            "key_result": "Up to 4x higher throughput than vLLM with naive LoRA support and HuggingFace PEFT, and several orders of magnitude more adapters served, up to two thousand concurrently (from the abstract and Section 7).",
            "detail": {
                "problem_html": """<p>The original LoRA paper suggests merging the adapter into the base weights for zero extra latency, and swapping adapters by adding and subtracting them. That gives serial execution across adapters: throughput drops and latency rises as soon as several adapters are in use at once.</p>
<p>Separating the shared base computation from per-adapter computation enables batching, but raises three systems problems. <strong>Memory</strong>: adapters must live in host memory and be paged in, and adapters of varying rank plus KV caches of varying length fragment GPU memory. <strong>Compute</strong>: adapters of different ranks in scattered memory are hard to batch with standard GEMMs; padding wastes work. <strong>Parallelism</strong>: on multiple GPUs the LoRA weights and computation must be partitioned in a way that does not add heavy communication.</p>""",
                "method_html": """<p><strong>Unified Paging.</strong> One GPU memory pool stores both KV cache and adapter weights in pages whose size equals the hidden dimension H. A KV cache entry for one token and one row of a rank-r adapter matrix both occupy H-sized slots, so an adapter of rank r takes r pages and a sequence of length s takes s pages. Both kinds of tensors are allocated and freed without fragmentation, which keeps batch sizes high.</p>
<p><strong>Adapter fetching.</strong> All adapters stay in main memory. When the scheduler forms a batch, the adapters it needs are copied into the pool; prefetching overlaps the copy with computation of the current batch.</p>
<p><strong>Heterogeneous batching kernels.</strong> Custom kernels (in Triton, plus a modified Punica-style MBGMV for decode) gather adapter rows directly from non-contiguous pages and handle different ranks in one launch, avoiding the copy-and-pad approach of batched matmul.</p>
<p><strong>S-LoRA tensor parallelism.</strong> The LoRA computation is partitioned to align with Megatron-style partitioning of the base model, so the extra communication is on small rank-sized intermediates and can be fused with the base model's existing collectives.</p>""",
                "method_diagrams": [
                    {"title": "Unified memory pool on the GPU", "ascii": """host memory: adapter 1 ... adapter 2000   (all ranks, all adapters)
                    |  fetch adapters used by current batch
                    v
GPU pool (page = H elements)
+----+----+----+----+----+----+----+----+----+----+
| K1 | K1 | A7 | A7 | A7 | K2 | A3 | K1 | K2 | .. |
+----+----+----+----+----+----+----+----+----+----+
 KV pages of req 1/2 and rank-r adapter pages share one allocator
 -> no fragmentation between the two kinds of tensors"""},
                ],
                "results_html": """<p>S-LoRA is built on LightLLM and evaluated with Llama-7B, 13B, 30B and 70B base models and adapter ranks from 8 to 64, on a single A10G (24 GB), single A100 (40 and 80 GB) and multiple A100s. Workloads are synthetic Gamma-process traces with power-law adapter popularity plus a real production trace. Baselines are HuggingFace PEFT, a vLLM variant that runs one merged model per adapter under NVIDIA MPS, and ablations without unified memory or custom kernels.</p>
<p>The abstract reports up to <strong>4x</strong> higher throughput than these baselines and an increase of several orders of magnitude in the number of adapters that can be served; the evaluation scales to two thousand adapters on one machine, where the vLLM-packed approach runs out of memory with only a few adapters.</p>""",
                "results_chart": {"title": "Serving throughput (headline, abstract)", "unit": "x", "note": "Abstract: up to 4x throughput versus HuggingFace PEFT and vLLM with naive LoRA support.",
                                  "bars": [{"label": "vLLM / PEFT", "value": 1.0}, {"label": "S-LoRA", "value": 4.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Treat adapter weights like KV cache: page them in and out of one shared pool.</li>
<li>With host memory as the backing store, the number of adapters is limited by main memory, not GPU memory.</li>
<li>S-LoRA and Punica, published at the same venue, together established cross-adapter batching as the standard approach, later built into vLLM and SGLang.</li>
<li>Limitation: adapter fetches add latency for cold adapters, and early-abort scheduling was needed to keep first-token SLOs under bursty load.</li>
</ul>""",
            },
        },
        {
            "slug": "prompt-cache",
            "title": "Prompt Cache: Modular Attention Reuse for Low-Latency Inference",
            "authors": "In Gim et al. (Yale University, Google)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/a66caa1703fe34705a4368c3014c1966-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/a66caa1703fe34705a4368c3014c1966-Paper-Conference.pdf",
            "topics": ["KV cache", "LLM serving"],
            "problem": "Many prompts contain the same text segments: system messages, templates, documents for question answering. The standard KV cache only reuses attention states within one request, so every request recomputes these shared segments in prefill, which dominates time to first token for long prompts.",
            "solution": "Precompute and store the attention states of frequently reused text segments, called prompt modules, and splice them into new prompts. A markup language defines the modules and assigns each a fixed range of position IDs, relying on the finding that LLMs tolerate discontinuous position IDs as long as relative order within a module is kept.",
            "key_result": "Time-to-first-token reductions of 8x for GPU inference and 60x for CPU inference on long-context benchmarks, without changing model parameters and while maintaining output accuracy (from the abstract).",
            "detail": {
                "problem_html": """<p>Prefill cost grows with prompt length, and in long-context applications (legal analysis, document QA, recommendations, robotics prompts built from templates) much of the prompt is text the server has seen before. The KV cache, as used by every serving system at the time, only saves recomputation across decoding steps of the same request.</p>
<p>Reusing attention states across requests has two problems. First, attention states depend on position: the same document at a different offset gets different positional encodings. Second, the system must recognize which segments in an incoming prompt have cached states, which is hard for arbitrary text.</p>""",
                "method_html": """<p><strong>Prompt Markup Language (PML).</strong> Developers write a <em>schema</em> that declares reusable prompt modules (a system message, a document, a few-shot block) and optional parameters inside them. A prompt is derived from a schema by selecting modules and filling parameters. This makes reusable segments explicit instead of discovered.</p>
<p><strong>Fixed position IDs per module.</strong> Each module in a schema is assigned its own range of position IDs. When a prompt uses modules 1 and 3 but not 2, the cached states are concatenated with a gap in the position IDs. The paper's empirical finding is that LLMs operate correctly on such discontinuous positions as long as the relative positions within each module are preserved.</p>
<p><strong>Encoding and reuse.</strong> When a schema is loaded, the attention states (keys and values) of every module are computed once and stored in GPU or CPU memory. For a new prompt the server copies the states of the selected modules, computes attention states only for uncached text such as the user's question and parameter values, and starts decoding. Parameters inside modules are handled by leaving placeholder slots whose states are computed at request time.</p>""",
                "method_diagrams": [
                    {"title": "Splicing cached modules into a prompt", "ascii": """schema (PML):   [system msg pos 0-99][doc A pos 100-899][doc B pos 900-1699]
                       |  precompute K,V once, store in GPU/CPU memory
                       v
cache:          KV(system)          KV(doc A)          KV(doc B)

prompt = system + doc B + "question?"
  prefill input = KV(system) ++ KV(doc B) ++ compute("question?")
  position IDs:   0..99        900..1699      1700..
                    (gap 100..899 is fine: relative order kept)"""},
                ],
                "results_html": """<p>Evaluation uses Llama2, CodeLlama, MPT and Falcon models that fit on one 40 GB GPU, on Intel i9-13900K and AMD Ryzen 9 7950X CPUs with 128 GB RAM, and on RTX 4090, A40 and A100 GPUs. LongBench datasets with 4K to 10K token contexts supply the workloads; documents are defined as modules and task directives stay as uncached text. The baseline is the same pipeline with a regular KV cache.</p>
<p>Time to first token drops by up to <strong>8x</strong> on GPUs and <strong>60x</strong> on CPUs, with larger gains for longer cached segments since prefill attention is quadratic while copying cached states is linear. Output quality on LongBench stays close to the baseline. The paper also measures the memory cost of storing module states and discusses applications such as code generation and personalization that fit the module structure.</p>""",
                "results_chart": {"title": "Time-to-first-token speedup over KV-cache baseline", "unit": "x", "note": "Abstract: improvements range from 8x on GPU to 60x on CPU.",
                                  "bars": [{"label": "Baseline", "value": 1.0}, {"label": "Prompt Cache (GPU)", "value": 8.0}, {"label": "Prompt Cache (CPU)", "value": 60.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Attention states can be reused across requests, not only across decoding steps; this is the core idea behind modern prefix caching.</li>
<li>Explicit structure (a schema) sidesteps the problem of discovering reusable text automatically.</li>
<li>Models tolerate gaps in position IDs, which allows non-prefix reuse; later work such as CacheBlend revisited the accuracy side of non-prefix reuse.</li>
<li>Limitation: developers must write schemas, and storing states for many large modules costs substantial memory.</li>
</ul>""",
            },
        },
        {
            "slug": "keyformer",
            "title": "Keyformer: KV Cache reduction through key tokens selection for Efficient Generative Inference",
            "authors": "Muhammad Adnan et al. (University of British Columbia, d-Matrix)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/48fecef47b19fe501d27d338b6d52582-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/48fecef47b19fe501d27d338b6d52582-Paper-Conference.pdf",
            "topics": ["KV cache", "LLM serving"],
            "problem": "Token generation is memory-bandwidth bound, and the KV cache grows with context until it exceeds the model weights. The paper measures that about 40% of inference time for MPT-7B at long sequence lengths is KV cache data movement, and window-based eviction loses accuracy.",
            "solution": "Keep a fixed-size KV cache made of a recent window plus a set of key tokens that receive most of the attention. Choose key tokens with a score function that adds Gumbel noise to the unnormalized attention logits, compensating for the distortion caused by already-discarded tokens.",
            "key_result": "2.1x lower inference latency and 2.4x higher token generation throughput while preserving accuracy (from the abstract).",
            "detail": {
                "problem_html": """<p>In MPT-7B on an A100, growing the sequence from 512 to 8K tokens raises inference latency more than 50x, and the KV cache becomes larger than the model itself past 8K. Each decoding step reads the whole cache from HBM, so cache size translates directly into time.</p>
<p>The paper observes that about 90% of attention weight concentrates on a small subset of tokens. Window attention keeps only recent tokens and loses distant important ones. H2O-style accumulation of attention scores picks heavy hitters, but once tokens are discarded, softmax over the remaining tokens is renormalized and the scores shift, so the selection becomes biased over long generations.</p>""",
                "method_html": """<p><strong>Fixed budget.</strong> After prompt processing, Keyformer drops n minus k tokens so that the KV cache holds k tokens during generation, and keeps it at k from then on.</p>
<p><strong>Recent window plus key tokens.</strong> The k slots are split: w go to the most recent tokens, and k minus w go to key tokens selected from the rest.</p>
<p><strong>Logit regularization with Gumbel noise.</strong> To score tokens, Keyformer takes the unnormalized logits QK<sup>T</sup> and adds noise drawn from a Gumbel distribution before a softmax with temperature tau. The argument is that the added distribution smooths the effect of missing (discarded) tokens on the normalized scores; the Gumbel choice is motivated by its role as the limiting distribution of maxima. With tau near one during the prompt phase the score is close to a standard softmax, and tau is raised step by step during decoding as more tokens have been discarded. Scores are accumulated across steps and the top tokens stay in the cache.</p>
<p><strong>Per layer, no retraining.</strong> Selection is done independently per decoder layer at inference time and works across positional encodings (RoPE, learned embeddings, ALiBi).</p>""",
                "method_diagrams": [
                    {"title": "Keyformer cache maintenance per decoder layer", "ascii": """logits = Q K^T / sqrt(d)  over n cached tokens
          |
          + Gumbel noise  (regularize scores for discarded tokens)
          |
     softmax(./tau) -> accumulate score per token
          |
 keep:  [ top (k - w) key tokens ] + [ w most recent tokens ]
 drop:  everything else  -> KV cache stays at k entries"""},
                ],
                "results_html": """<p>Models are GPT-J (RoPE), Cerebras-GPT (learned positions) and MPT (ALiBi), including MPT-storywriter for long-document summarization, evaluated with beam size 4 on CNN/DailyMail, GovReport, SODA conversations and several lm-eval tasks, on A100 80GB GPUs. Accuracy is measured with ROUGE against full attention, with a target of 99% to 99.9% of full attention; window attention and H2O are compared at KV cache budgets from 20% to 90% of the prompt.</p>
<p>In the paper's comparisons at reduced cache budgets (for example, 50% of the KV cache on CNN/DailyMail summarization), Keyformer stays closer to full-attention ROUGE than window attention and H2O. The cache reduction yields <strong>2.1x</strong> lower latency and <strong>2.4x</strong> higher generation throughput according to the abstract.</p>""",
                "results_chart": {"title": "Token generation throughput (headline, abstract)", "unit": "x", "note": "Abstract: 2.4x throughput and 2.1x latency improvement from KV cache reduction.",
                                  "bars": [{"label": "Full attention", "value": 1.0}, {"label": "Keyformer", "value": 2.4}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Attention is sparse in practice, so a small, well-chosen cache recovers most of full-attention quality.</li>
<li>Eviction changes the softmax distribution; scoring needs to account for tokens that are already gone.</li>
<li>Belongs to the eviction family with H2O, SnapKV and later query-aware methods; complementary to KV quantization.</li>
<li>Limitation: discarded tokens are gone for good, which can hurt tasks needing precise recall of far-away details.</li>
</ul>""",
            },
        },
        {
            "slug": "flashdecoding-pp",
            "title": "FlashDecoding++: Faster Large Language Model Inference with Asynchronization, Flat GEMM Optimization, and Heuristics",
            "authors": "Ke Hong et al. (Tsinghua University, Infinigence-AI, Shanghai Jiao Tong University, Peking University)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/5321b1dabcd2be188d796c21b733e8c7-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/5321b1dabcd2be188d796c21b733e8c7-Paper-Conference.pdf",
            "topics": ["GPU kernels", "LLM serving"],
            "problem": "Three kernel-level inefficiencies slowed LLM inference: split attention needs a synchronized rescaling of partial softmax results (about 20% overhead), decode-phase GEMMs are flat and lose about 50% of performance when padded to tile sizes, and a single static dataflow loses up to 50% across the varied shapes seen during inference.",
            "solution": "Use one unified max value for all partial softmax computations so partial results never need synchronized rescaling, write flat-GEMM kernels with double buffering for small batch dimensions, and pick the kernel implementation (Tensor Core or CUDA core, GEMM or GEMV style) per shape with a heuristic built from offline profiling.",
            "key_result": "Up to 4.86x speedup on NVIDIA and 2.18x on AMD GPUs over Hugging Face, and an average 1.37x over FlashDecoding across Llama2, OPT and ChatGLM2 (from the abstract).",
            "detail": {
                "problem_html": """<p><strong>Synchronized partial softmax.</strong> FlashAttention and FlashDecoding split the KV sequence into chunks, compute a partial softmax per chunk using that chunk's maximum, and then rescale every partial result once the global maximum is known. This synchronization costs about 20% of attention time.</p>
<p><strong>Flat GEMMs.</strong> In decoding, the activation matrix has only batch-size rows (often 1 to 16), so linear layers are flat GEMMs. Libraries such as cuBLAS and CUTLASS pad to tile size 64 or 128, wasting up to half the computation.</p>
<p><strong>Static dataflow.</strong> The best implementation for a linear layer depends on its shape and the hardware: GEMV-like for batch 1, flat GEMM for small batches, regular GEMM for prefill. A single fixed choice loses up to 50.25% across the shapes of one model.</p>""",
                "method_html": """<p><strong>Asynchronized softmax with a unified max value.</strong> The paper observes that the inputs to softmax in LLMs lie in a narrow range for most cases. FlashDecoding++ picks a fixed value phi per model, computes exp(x minus phi) for all chunks independently, and sums the partial results directly with no rescaling. If a value falls outside the safe range, the kernel falls back to the synchronized method for that case. This removes the synchronization and allows fine-grained pipelining of the two attention GEMMs.</p>
<p><strong>Flat GEMM with double buffering.</strong> Tiles are padded only to 8 rows instead of 64, and because flat GEMMs are memory bound at small N, the kernel double-buffers shared memory so loading the next weight tile overlaps with computing the current one.</p>
<p><strong>Heuristic dataflow.</strong> For each linear layer shape, offline profiling determines inflection points of the batch dimension at which to switch between a CUDA-core GEMV, a Tensor Core flat GEMM, and a Tensor Core GEMM. At runtime a lookup selects the implementation. The same design is implemented for NVIDIA (CUDA) and AMD (ROCm).</p>""",
                "method_diagrams": [
                    {"title": "Synchronized versus asynchronized partial softmax", "ascii": """FlashDecoding (synchronized)
  chunk1: m1, sum(exp(x-m1)) --+
  chunk2: m2, sum(exp(x-m2)) --+--> wait for max(m1,m2,m3) -> rescale all
  chunk3: m3, sum(exp(x-m3)) --+                                -> combine
FlashDecoding++ (unified max phi, chosen offline per model)
  chunk1: sum(exp(x-phi)) --+
  chunk2: sum(exp(x-phi)) --+--> add directly (fallback if x-phi overflows)
  chunk3: sum(exp(x-phi)) --+"""},
                    {"title": "Shape-dependent kernel choice", "ascii": """batch dim M:   1 ........ M1 ............ M2 ...............>
kernel:      [ GEMV, CUDA core ][ flat GEMM, TC, ][ GEMM, Tensor Core ]
                                [ double buffer  ]
M1, M2 = inflection points profiled offline per (N, K, GPU)"""},
                ],
                "results_html": """<p>Experiments run on NVIDIA A100 and RTX 3090 and AMD MI210 and RX7900XTX, with Llama2 (7B and 13B), OPT-6.7B and ChatGLM2-6B. Baselines are Hugging Face, vLLM, DeepSpeed, TensorRT-LLM, OpenPPL, FlashAttention v2 and FlashDecoding.</p>
<p>The individual techniques give 1.05x (prefill) and 1.14x (decode) from asynchronized softmax, up to 52% from flat-GEMM optimization and up to 29% from the heuristic dataflow. End to end, FlashDecoding++ reaches up to <strong>4.86x</strong> speedup on NVIDIA GPUs and <strong>2.18x</strong> on AMD GPUs over Hugging Face, and an average <strong>1.37x</strong> over FlashDecoding.</p>""",
                "results_chart": {"title": "Average decode speedup over FlashDecoding (abstract)", "unit": "x", "note": "Abstract: average 1.37x over FlashDecoding; up to 4.86x (NVIDIA) and 2.18x (AMD) over Hugging Face.",
                                  "bars": [{"label": "FlashDecoding", "value": 1.0}, {"label": "FlashDecoding++", "value": 1.37}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Decode kernels have different bottlenecks than prefill kernels: synchronization and padding matter more than raw FLOPs.</li>
<li>Exploiting the narrow numeric range of real models can remove synchronization, with a fallback to keep results exact.</li>
<li>Shape-aware dispatch between GEMV and GEMM variants is a cheap, general win.</li>
<li>Limitation: the unified max value is a per-model statistic; models with wide logit ranges hit the fallback path more often.</li>
</ul>""",
            },
        },
        {
            "slug": "qmoe",
            "title": "QMoE: Sub-1-Bit Compression of Trillion Parameter Models",
            "authors": "Elias Frantar et al. (Institute of Science and Technology Austria)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/c74b624843218d9b6713fcf299d6d5e4-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/c74b624843218d9b6713fcf299d6d5e4-Paper-Conference.pdf",
            "topics": ["MoE", "quantization", "GPU kernels"],
            "problem": "Mixture-of-Experts models are cheap per token but enormous: SwitchTransformer-c2048 has 1.6 trillion parameters and needs 3.2 TB of accelerator memory in bfloat16. Existing quantization methods did not scale to that size, and 2 to 4 bit formats still leave the model far too large for commodity servers.",
            "solution": "Compress the experts with a scalable GPTQ implementation to ternary values, exploit the resulting sparsity with a custom dictionary-based entropy code that reaches below 1 bit per parameter, and decode it on the fly with bespoke GPU kernels during inference.",
            "key_result": "SwitchTransformer-c2048 compressed to under 160 GB (20x, 0.8 bits per parameter) in less than a day on one GPU with minor accuracy loss, running on 4x A6000 or 8x RTX 3090 at less than 5% overhead versus ideal uncompressed inference (from the abstract).",
            "detail": {
                "problem_html": """<p>In MoE models nearly all parameters sit in thousands of experts, of which each token uses only a few. Running SwitchTransformer-c2048 efficiently needs hundreds of gigabytes per server times many servers; offloading experts to CPU memory is slow.</p>
<p>Data-dependent quantization (GPTQ) is accurate but had only been applied to dense models of up to hundreds of billions of parameters; at trillion scale the calibration data, Hessians and per-expert bookkeeping no longer fit. And even 2-bit storage of 1.6 trillion parameters is 400 GB, still beyond a single commodity server.</p>""",
                "method_html": """<p><strong>Why ternary works for MoE.</strong> The paper argues MoEs are unusually robust to quantization: only experts are compressed while other layers stay in full precision, very large models tolerate noise better, and routing stochasticity during training may add robustness. Ternary quantization (three values) of expert weights leaves the model accurate, and a large fraction of weights becomes exactly zero.</p>
<p><strong>Scalable compression.</strong> A carefully engineered GPTQ pipeline processes one Transformer block at a time. The large calibration activation set lives in a single CPU buffer (a list buffer with sample delimiters); for each expert only the tokens routed to it are fetched to the GPU, the expert is compressed and run, and its outputs overwrite the inputs in the buffer. Weights are fetched lazily from disk because 3.2 TB does not fit in CPU RAM, several experts are grouped into one batched GPTQ call to keep the GPU busy, and MoE-specific fixes such as masking special separator tokens out of the calibration data improve accuracy. The whole trillion-parameter model compresses in under a day on one GPU.</p>
<p><strong>Sub-1-bit format.</strong> Because ternary weights are highly skewed toward zero, they are entropy-coded. Instead of variable-length Huffman codes, which are slow to decode on GPUs, QMoE uses a dictionary code with fixed-length 16-bit codewords that each expand to a variable number of ternary symbols (up to 2<sup>16</sup> dictionary entries, generated from symbol-pair probabilities). The dictionary fits in GPU L2 cache.</p>
<p><strong>Decoding kernels.</strong> Each weight-matrix row is encoded independently and decoded by one warp, which processes one codeword at a time and extracts many weights in parallel, avoiding slow bit operations. Decoding is fused with the matrix-vector product so weights are decompressed on the fly from the 160 GB representation.</p>""",
                "method_diagrams": [
                    {"title": "QMoE pipeline", "ascii": """1.6T params bf16 (3.2 TB)
     |  scalable GPTQ, experts only, ternary {-s, 0, +s}
     v
ternary experts, mostly zeros
     |  dictionary code: fixed 16-bit codeword -> variable symbol run
     v
< 160 GB  (~0.8 bits/param)  fits 4x A6000 or 8x RTX 3090
     |  inference: one warp per row, dictionary in L2
     v
[ fused decode + matvec kernel ] -> < 5% overhead vs ideal bf16"""},
                ],
                "results_html": """<p>The models are SwitchTransformer variants trained on masked language modeling, up to switch-c2048 with 1.6 trillion parameters. Accuracy is measured as loss on pretraining validation data and zero-shot tasks: ternary compression adds only a minor increase in validation loss relative to bfloat16.</p>
<p>The compressed c2048 is less than <strong>160 GB</strong>, about <strong>20x</strong> smaller than bfloat16 at roughly 0.8 bits per parameter, and the paper describes this as the first time a trillion-parameter model runs on a single commodity server (4x NVIDIA A6000 or 8x RTX 3090), with end-to-end overhead below <strong>5%</strong> relative to an idealized uncompressed execution that would need about 20x more GPUs.</p>""",
                "results_chart": {"title": "SwitchTransformer-c2048 model size", "unit": "GB", "note": "Abstract: 3.2 TB in bfloat16, under 160 GB compressed (upper bound shown).",
                                  "bars": [{"label": "bfloat16", "value": 3200.0}, {"label": "QMoE (< 160 GB)", "value": 160.0}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>MoE experts tolerate far more aggressive quantization than dense layers; sub-1-bit is possible.</li>
<li>When weights are sparse after quantization, entropy coding beats fixed-width packing, if the decoder is designed for GPUs.</li>
<li>Fixed-length codewords with variable-length outputs are the trick that makes GPU decoding fast.</li>
<li>Limitation: results are on encoder-decoder SwitchTransformers trained with masked language modeling; modern decoder-only MoE LLMs may be less robust to ternary weights.</li>
</ul>""",
            },
        },
        {
            "slug": "vidur",
            "title": "VIDUR: A Large-Scale Simulation Framework for LLM Inference",
            "authors": "Amey Agrawal et al. (Georgia Institute of Technology, Microsoft Research India)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/b74a8de47d2b3c928360e0a011f48351-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/b74a8de47d2b3c928360e0a011f48351-Paper-Conference.pdf",
            "topics": ["LLM serving", "GPU scheduling"],
            "problem": "LLM serving performance depends on many knobs: tensor and pipeline parallel degree, replica count, scheduler (vLLM, Orca, Sarathi-Serve), batch size limits and chunk sizes, and the best setting changes with the workload. Testing hundreds of configurations on real GPUs is prohibitively expensive.",
            "solution": "Build a simulator that decomposes any LLM into a small set of token-level, sequence-level and communication operators, profiles them on a single GPU, fits random-forest runtime estimators for unprofiled sizes, and replays request traces through pluggable global, replica and batch schedulers. Vidur-Search uses it to find the cheapest configuration that meets latency targets.",
            "key_result": "Latency and throughput predicted with under 9% error (PDF abstract; the proceedings page states under 5%), and the best LLaMA2-70B deployment found in one CPU hour instead of an estimated 42K GPU hours costing 218K dollars (from the abstract).",
            "detail": {
                "problem_html": """<p>An inference provider must choose a parallelization strategy, a scheduling algorithm and its parameters, and a GPU SKU for every model and workload. The paper shows that the optimal configuration is specific to a model-trace pair: applying the optimum from one trace to another can cost up to 2x more for LLaMA2-70B.</p>
<p>Simulators existed for training, but inference is harder to simulate. Iterations last milliseconds, so per-iteration errors compound; batch composition changes every step as prefills and decodes of different lengths interleave; and the schedulers themselves are part of what is being evaluated.</p>""",
                "method_html": """<p><strong>Operator taxonomy.</strong> Vidur's key observation is that most LLMs share an architecture that decomposes into three classes of operators. <em>Token-level</em> operators (linear layers, activations, norms) depend only on the total number of tokens in the batch. <em>Sequence-level</em> operators (attention) also depend on each request's context length. <em>Communication</em> operators (all-reduce, all-gather, send/recv) depend only on bytes moved. A model spec determines which shapes to profile, and parallel configurations can be simulated from single-GPU profiles plus collective benchmarks.</p>
<p><strong>Runtime estimator.</strong> Profiled points are fed to random-forest regression models that predict kernel times for unprofiled input sizes; the paper finds this balances data frugality and fidelity better than simple interpolation given tile and wave quantization effects. Attention prefill and decode are modeled separately.</p>
<p><strong>Hierarchical scheduler.</strong> A three-tier scheduler mirrors real systems: a global scheduler routes requests to replicas (round robin, least outstanding requests, or stateful deferred routing), a replica scheduler with a memory planner handles batching and KV cache memory, and a third tier schedules work across pipeline stages. Five batching policies are implemented: FasterTransformer, Orca, Sarathi-Serve, vLLM and LightLLM.</p>
<p><strong>Vidur-Search and Vidur-Bench.</strong> Vidur-Search sweeps configurations in simulation to maximize QPS per dollar under TTFT and TBT constraints. Vidur-Bench supplies workload traces (LMSys-Chat-1M, Arxiv-Summarization, Bilingual-Web-Book) and metrics.</p>""",
                "method_diagrams": [
                    {"title": "Vidur workflow", "ascii": """model spec --> operator list --> profile on 1 GPU
                 | token-level  (linear, norm)  ~ f(#tokens)
                 | sequence-lvl (attention)     ~ f(#tokens, ctx lens)
                 | communication (all-reduce)   ~ f(bytes)
                 v
          random-forest runtime estimators
                 |
trace ----> [global sched] -> [replica sched] -> [stage sched] -> events
                 |
     TTFT, TBT, throughput, MFU, memory  ---> Vidur-Search: best QPS/$"""},
                ],
                "results_html": """<p>Fidelity is checked against an optimized vLLM fork on LLaMA2-7B and 70B, InternLM-20B and Qwen-72B, on Azure VMs with 4x A100 80GB (pairwise NVLink) and 4x H100. Across models, parallel configurations and traces, predicted end-to-end latency and throughput track the real system with under 9% error in the PDF (the proceedings abstract quotes under 5%).</p>
<p>The what-if study shows that the optimal configuration (TP and PP degree, scheduler, batch size, SKU) differs across 12 model-trace pairs, and that Vidur-Search finds the best LLaMA2-70B configuration in about one hour on a CPU machine, versus an estimated 42K GPU hours and 218K dollars for exploring the same space on real hardware.</p>""",
                "results_chart": None,
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Most LLMs reduce to three operator classes, which makes profile-based simulation cheap and general.</li>
<li>The best serving configuration depends on the workload; one setting per model is a costly simplification.</li>
<li>Simulation is accurate enough to search configurations offline, saving orders of magnitude in GPU time.</li>
<li>Limitation: accuracy depends on profiling each new GPU SKU and new kernel version; novel architectures (for example, MoE routing) need new operator models.</li>
</ul>""",
            },
        },
        {
            "slug": "lancet",
            "title": "Lancet: Accelerating Mixture-of-Experts Training via Whole Graph Computation-Communication Overlapping",
            "authors": "Chenyu Jiang et al. (The University of Hong Kong, Amazon Web Services, Boson AI)",
            "url": "https://proceedings.mlsys.org/paper_files/paper/2024/hash/339caf45a6fa281cae8adc6465343464-Abstract-Conference.html",
            "pdf": "https://proceedings.mlsys.org/paper_files/paper/2024/file/339caf45a6fa281cae8adc6465343464-Paper-Conference.pdf",
            "topics": ["MoE", "collective communication", "compilation for ML"],
            "problem": "Expert parallelism requires all-to-all exchanges of tokens around every MoE layer, taking up to 40% of training time. Prior systems overlap the all-to-all only with expert computation, which is usually shorter than the communication, so much of the all-to-all stays exposed.",
            "solution": "Widen the overlap window to the whole training graph. In the backward pass, schedule weight-gradient computations, which do not depend on the all-to-all, to run during it; in the forward pass, partition and pipeline non-MoE computation such as attention along the batch dimension so it overlaps the all-to-all, while keeping gating mathematically equivalent.",
            "key_result": "Non-overlapped communication time reduced by up to 77% and end-to-end training speedup of up to 1.3x over state-of-the-art solutions (from the abstract).",
            "detail": {
                "problem_html": """<p>An MoE layer places experts on different devices. A gate assigns each token to experts, an all-to-all sends tokens to the devices holding them, experts compute, and a second all-to-all sends results back. Because the all-to-all sits directly on the data path, the generic trick of overlapping gradient synchronization with backward computation does not apply.</p>
<p>Tutel, FasterMoE and similar systems split the all-to-all and the expert computation into chunks and pipeline them. Their <em>focus region</em> includes only the all-to-all and the experts. Since the all-to-all usually takes longer than expert computation, execution remains communication bound even with perfect overlap inside that region.</p>""",
                "method_html": """<p><strong>Backward: weight-gradient scheduling.</strong> In the backward pass, the computation of weight gradients (dW) of nearby layers has no dependency on the all-to-all of the MoE layer. Lancet reorders the graph so these dW operations execute concurrently with the all-to-all, filling communication time with useful work.</p>
<p><strong>Forward: partition and pipeline non-MoE operators.</strong> Operators before and after the MoE layer (attention, layer norm, the gate) are partitioned along the batch dimension so that the first partition's all-to-all starts while later partitions are still computing. A naive batch partition would change gating results, because some gating methods (for example, capacity-limited routing) depend on the whole batch; Lancet's partitioning scheme for MoE layers keeps routing equivalent to the unpartitioned model.</p>
<p><strong>Choosing partitions.</strong> More partitions mean more overlap but more small kernels, launch overhead and lower SM utilization. Lancet is implemented as compiler passes in the RAF deep learning compiler: a greedy pass assigns each weight-gradient operator to an all-to-all of comparable duration, and an operator-partition pass uses dynamic programming to pick the range of non-MoE operators to partition, with a constraint-programming partition-axis inferencer and a pipeline cost model fed by a caching operator profiler. All transformations keep the model mathematically equivalent.</p>""",
                "method_diagrams": [
                    {"title": "Focus region: prior work versus Lancet", "ascii": """prior (Tutel-style): overlap only inside the MoE layer
  comp: [attn][gate]    [exp1][exp2]            [next layer]
  comm:             [a2a 1  ][a2a 2   ][a2a back ]   <- still exposed
Lancet forward: pipeline attention partitions with the all-to-all
  comp: [attn p1][attn p2][gate][exp ...]
  comm:          [a2a p1 ][a2a p2 ]
Lancet backward: run independent weight-grad ops during all-to-all
  comp: [dX ...][dW layer k][dW layer k-1]
  comm:         [  a2a backward          ]"""},
                ],
                "results_html": """<p>Experiments run on AWS clusters of 8 p4de.24xlarge nodes (8x A100 80GB, 4x100 Gbps NICs each) and 8 p3dn.24xlarge nodes (8x V100, one 100 Gbps NIC), training MoE versions of GPT-2 (12-layer, hidden 768 and 24-layer, hidden 1024) with two experts per GPU under weak scaling. Baselines are DeepSpeed, Tutel with its best overlap degree, and RAF without Lancet.</p>
<p>Lancet cuts non-overlapped communication time by up to <strong>77%</strong> and delivers up to <strong>1.3x</strong> end-to-end speedup over the best baseline.</p>""",
                "results_chart": {"title": "End-to-end MoE training speedup (abstract)", "unit": "x", "note": "Abstract: up to 1.3x over state-of-the-art solutions.",
                                  "bars": [{"label": "Best baseline", "value": 1.0}, {"label": "Lancet", "value": 1.3}]},
                "results_ascii": None,
                "takeaways_html": """<ul>
<li>Overlap is bounded by the work available in the overlap window; widen the window beyond the MoE layer.</li>
<li>Weight gradients are free filler during backward communication because nothing waits on them immediately.</li>
<li>Partitioning across the batch must respect operators whose semantics depend on the batch, such as capacity-based gating.</li>
<li>The fine-grained overlap theme continued in COMET and TileLink (MLSys 2025), which moved overlap inside fused kernels.</li>
</ul>""",
            },
        },
    ],
}
