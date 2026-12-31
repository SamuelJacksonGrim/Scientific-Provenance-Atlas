# Training efficiency

`training-efficiency`

- [Mistral 7B](../../papers/machine-learning/architectures/paper-64b855cc28ea50aaf1394b3d.md) (2023, source verified) — Introduces a 7-billion-parameter language model that uses grouped-query attention for faster inference and sliding-window attention to handle longer sequences at lower inference cost.
- [Mixtral of Experts](../../papers/machine-learning/architectures/paper-2be3a164d6bbe70692cdb3b8.md) (2024, verified) — Introduces Mixtral 8x7B, a sparse mixture-of-experts language model. At each layer a router sends every token to two of eight feed-forward experts, so a token has access to 47B parameters while using 13B during inference.
- [Stochastic Subsampling for Factorizing Huge Matrices](../../papers/machine-learning/training-and-optimization/paper-26824609b62bde65b040daac.md) (2017, source verified) — Presents a matrix-factorization algorithm for inputs with very many rows and columns. It streams columns and subsamples rows at each iteration, which lowers the cost per step, and it comes with convergence guarantees to a stationary point.
- [Training Compute-Optimal Large Language Models](../../papers/machine-learning/training-and-optimization/paper-677985344c2e8bbcbd560465.md) (2022, source verified) — Studies how to split a fixed compute budget between model size and training tokens for transformer language models. From over 400 trained models, reports that the two should be scaled equally: doubling model size calls for doubling the…
