"""Blog testleri için ortak yardımcılar. Yalnızca sahte veri kullanılır."""

from apps.blog import servisler
from apps.onay import akis

KOD = '<pre><code class="language-python">def f(x):\n    return x &lt; 2\n</code></pre>'


def veri(**alanlar) -> dict:
    return {
        "baslik": "Transformer mimarisine kısa bakış",
        "ozet": "Dikkat mekanizmasının özeti.",
        "govde": "<p>Giriş.</p>" + KOD,
        "yazar": "Ayşe Yılmaz",
        "konular": ["NLP", "Transformer"],
        "makale_baslik": "Attention Is All You Need",
        "makale_yazarlar": "A. Vaswani ve diğerleri",
        "makale_yer": "NeurIPS",
        "makale_yil": 2017,
        "makale_baglanti": "https://arxiv.org/abs/1706.03762",
        **alanlar,
    }


def yayimla(hazirlayan, yk, **alanlar):
    y = servisler.kaydet_yazi(hazirlayan, veri(**alanlar))
    return akis.onayla(yk, akis.onaya_gonder(hazirlayan, y))
