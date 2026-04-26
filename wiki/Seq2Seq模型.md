# Seq2Seq模型
Seq2Seq（Sequence-to-Sequence）模型是一种用于序列转换任务的架构，包含编码器（Encoder）和解码器（Decoder）。它最初广泛应用于机器翻译，但存在一个瓶颈：需要将整个输入序列压缩成一个固定长度的上下文向量，导致长序列信息丢失。[[Attention机制]]的引入解决了这一问题。