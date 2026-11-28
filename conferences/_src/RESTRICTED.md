# Restricted papers to revisit

Papers behind the ACM Digital Library paywall or otherwise not fully readable when the pages were written.
Read the official version, update the entry in `data/<conf-year>.py` in your own words, run
`python3 check_overlap.py <conf-year> <slug> <paper.pdf>`, validate, build, then tick the box.
Keep the PDFs outside the repo.

## 1. Written without the abstract or PDF (highest priority)

| Edition | Slug | Title | Why | Done |
|---|---|---|---|---|
| eurosys-2024 | `aceso` | Aceso: Efficient Parallel DNN Training through Iterative Bottleneck Alleviation | no abstract or PDF was reachable; check every claim | [ ] |
| eurosys-2024 | `jit-checkpointing` | Just-In-Time Checkpointing: Low Cost Error Recovery from Deep Learning Training Failures | no abstract or PDF was reachable; check every claim | [ ] |
| eurosys-2024 | `schemoe` | ScheMoE: An Extensible Mixture-of-Experts Distributed Training System with Tasks Scheduling | no abstract or PDF was reachable; check every claim | [ ] |
| eurosys-2024 | `gmorph` | GMorph: Accelerating Multi-DNN Inference via Model Fusion | no abstract or PDF was reachable; check every claim | [ ] |

## 2. Written from the abstract only

| Edition | Slug | Title | Why | Done |
|---|---|---|---|---|
| sigcomm-2026 | `preccl` | PReCCL: Performant and Resilient Collective Communication via Integrated Inband Telemetry and Workload Reallocation | only the abstract and a summary page; no full text; url points to a discussion page, replace with the ACM DL link | [ ] |

## 3. ACM papers read from an author-hosted copy

Content is from the full paper, but the link is the authors' copy because dl.acm.org blocked automated access. Swap in the ACM DL link (DOI) and check the camera-ready numbers.

| Edition | Slug | Title | Why | Done |
|---|---|---|---|---|
| eurosys-2024 | `orion-gpu-sharing` | Orion: Interference-aware, Fine-grained GPU Sharing for ML Applications | author copy; replace url with the ACM DOI | [ ] |
| eurosys-2025 | `mepipe` | MEPipe: Democratizing LLM Training with Memory-Efficient Slice-Level Pipeline Scheduling on Cost-Effective Accelerators | author copy; replace url with the ACM DOI | [ ] |
| eurosys-2025 | `flowcheck` | FlowCheck: Decoupling Checkpointing and Training of Large-Scale Models | author copy; replace url with the ACM DOI | [ ] |
| eurosys-2025 | `bubbleless-gpu-sharing` | Improving GPU Sharing Performance through Adaptive Bubbleless Spatial-Temporal Sharing | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2024 | `alibaba-hpn` | Alibaba HPN: A Data Center Network for Large Language Model Training | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2024 | `crux` | Crux: GPU-Efficient Communication Scheduling for Deep Learning Training | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2024 | `meta-roce-training` | RDMA over Ethernet for Distributed Training at Meta Scale | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2024 | `mccs` | MCCS: A Service-based Approach to Collective Communication for Multi-Tenant Cloud | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2024 | `stellatrain` | Accelerating Model Training in Multi-cluster Environments with Consumer-grade GPUs | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2025 | `syccl` | SyCCL: Exploiting Symmetry for Efficient Collective Communication Scheduling | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2025 | `resccl` | ResCCL: Resource-Efficient Scheduling for Collective Communication | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2025 | `alibaba-stellar` | Alibaba Stellar: A New Generation RDMA Network for Cloud AI | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2025 | `dcp-rdma` | Revisiting RDMA Reliability for Lossy Fabrics | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2025 | `skeletonhunter` | SkeletonHunter: Diagnosing and Localizing Network Failures in Containerized Large Model Training | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2026 | `meta-100k-gpus` | Connecting 100K+ GPUs: Building the Communication Stack for Large-Scale LLM Training | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2026 | `optccl` | OptCCL: Scalable Synthesis of Optimal Collective Communication Algorithms | author copy; replace url with the ACM DOI | [ ] |
| sigcomm-2026 | `alibaba-epic-moe` | Balancing and Beyond: Communication-Centric Optimizations in Expert Parallelism | author copy; replace url with the ACM DOI | [ ] |

## 4. Papers to add (your list)

Add a row for each paper you want to include, then add its entry to the edition's data file.

| Edition | Slug | Title | Source you have | Done |
|---|---|---|---|---|
|  |  |  |  | [ ] |
