// Henüz doldurulmamış bağlantıları ayırt eder: '#' veya köşeli parantezli yer tutucu ('[ad@firat.edu.tr]').
// Bunlar sitede bağlantı olarak gösterilmez; gerçek değer girilince kendiliğinden görünür.
export function dolu(adres?: string | null): adres is string {
  const a = (adres ?? '').trim();
  return a !== '' && a !== '#' && !a.startsWith('[');
}
