# Sparse computation

`sparse-computation`

- [Mixtral of Experts](../../papers/machine-learning/architectures/paper-2be3a164d6bbe70692cdb3b8.md) (2024, verified) — Introduces Mixtral 8x7B, a sparse mixture-of-experts language model. At each layer a router sends every token to two of eight feed-forward experts, so a token has access to 47B parameters while using 13B during inference.
- [Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](../../papers/machine-learning/architectures/paper-a419dd17d47978d26b375344.md) (2017, source verified) — Introduces a layer in which a trainable gate selects a small number of expert subnetworks for each example, so model capacity can grow greatly with little added computation.
