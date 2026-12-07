---
baslik: 'Attention Is All You Need: dikkat mekanizmasına kısa bir bakış'
tarih: 2026-12-01
ozet: '[Yazının bir iki cümlelik özeti: makale neyi öneriyor, neden önemli]'
yazar: '[Ad Soyad]'
konular: ['NLP', 'Transformer']
makale:
  baslik: 'Attention Is All You Need'
  yazarlar: 'A. Vaswani ve diğerleri'
  yer: 'NeurIPS'
  yil: 2017
  baglanti: 'https://arxiv.org/abs/1706.03762'
ornek: true
---

[Makalenin çözdüğü problem ve önerdiği yöntem]

## Ölçeklenmiş nokta çarpımı dikkati

[Formülün açıklaması]

```python
import torch


def dikkat(q, k, v):
    """q, k, v: (toplu, uzunluk, boyut) boyutlu tensörler."""
    skor = q @ k.transpose(-2, -1) / k.size(-1) ** 0.5
    return torch.softmax(skor, dim=-1) @ v
```

[Sonuçlar ve topluluk için çıkarımlar]
