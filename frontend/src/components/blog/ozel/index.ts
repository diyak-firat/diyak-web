// Gövdesi panelin editörüyle değil repodaki bir bileşenle yazılan blog yazıları (K-52). Anahtar, yazının
// paneldeki adresidir (slug; başlıktan ilk kayıtta üretilir ve sonra değişmez). Başlık, özet, konular,
// yazar ve makale künyesi yine panelden gelir; paneldeki metin bileşenin sonundaki yuvaya konur.
// Panelde bu adreste yazı yoksa bileşen hiç kullanılmaz; yazı silinirse sayfa da kalkar.
import HerSeyMasktaGizli from './HerSeyMasktaGizli.astro';

export const ozelGovdeler: Record<string, typeof HerSeyMasktaGizli> = {
  'her-sey-maskta-gizli-bert-benzeri-modellerle-uretken-siniflandirma': HerSeyMasktaGizli,
};
