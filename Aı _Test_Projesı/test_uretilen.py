import unittest
import hedef


class TestSiparisTutariHesapla(unittest.TestCase):

    def test_normal_siparis_kargo_ucretli(self):
        """Kargo eşiğinin altında kalan standart bir siparişte kargo ücretinin eklendiğini doğrular."""
        # 100.0 * 2 = 200.0, %10 indirim = 180.0. 180.0 + 49.90 = 229.90
        sonuc = hedef.siparis_tutari_hesapla(birim_fiyat=100.0, adet=2, indirim_orani=10.0)
        self.assertEqual(sonuc, 229.90)

    def test_normal_siparis_ucretsiz_kargo(self):
        """Kargo eşiğini aşan standart bir siparişte kargo ücretinin eklenmediğini doğrular."""
        # 600.0 * 2 = 1200.0, indirim yok. 1200.0 >= 1000.0 kargo bedava
        sonuc = hedef.siparis_tutari_hesapla(birim_fiyat=600.0, adet=2)
        self.assertEqual(sonuc, 1200.00)

    def test_sinir_deger_kargo_esigi(self):
        """Ücretsiz kargo eşiğinin (1000.0) tam üstü, tam altı ve tam sınır değerlerini test eder."""
        # Tam sınır (1000.0) -> Kargo bedava olmalı
        self.assertEqual(hedef.siparis_tutari_hesapla(1000.0, 1, 0.0), 1000.00)

        # Sınırın hemen altı (999.99) -> Kargo ücreti eklenmeli (999.99 + 49.90 = 1049.89)
        self.assertEqual(hedef.siparis_tutari_hesapla(999.99, 1, 0.0), 1049.89)

        # Sınırın hemen üstü (1000.01) -> Kargo bedava olmalı
        self.assertEqual(hedef.siparis_tutari_hesapla(1000.01, 1, 0.0), 1000.01)

    def test_sinir_deger_indirim_oranlari(self):
        """%0 ve %100 indirim sınır değerlerinin doğru çalıştığını test eder."""
        # %0 indirim: 200.0 * 1 = 200.0 + 49.90 = 249.90
        self.assertEqual(hedef.siparis_tutari_hesapla(200.0, 1, 0.0), 249.90)

        # %100 indirim: 2000.0 * 1 = 0.0 tutar. 0.0 < 1000.0 olduğu için kargo ücreti eklenir: 49.90
        self.assertEqual(hedef.siparis_tutari_hesapla(2000.0, 1, 100.0), 49.90)

    def test_ondalikli_degerler_ve_yuvarlama(self):
        """Küsurlu fiyat ve indirim oranlarında iki basamağa doğru yuvarlama yapıldığını test eder."""
        # 19.99 * 3 = 59.97. %15.5 indirim: 59.97 * (1 - 0.155) = 50.67465 -> round 50.67
        # 50.67 + 49.90 = 100.57
        sonuc = hedef.siparis_tutari_hesapla(birim_fiyat=19.99, adet=3, indirim_orani=15.5)
        self.assertEqual(sonuc, 100.57)

    def test_gecersiz_birim_fiyat_hatalari(self):
        """Sıfır, negatif, geçersiz tip veya boolean birim fiyat verildiğinde ValueError fırlatıldığını test eder."""
        gecersiz_fiyatlar = [0, -1, -50.5, "100", None, [50], True, False]
        for fiyat in gecersiz_fiyatlar:
            with self.subTest(fiyat=fiyat):
                with self.assertRaises(ValueError):
                    hedef.siparis_tutari_hesapla(birim_fiyat=fiyat, adet=1)

    def test_gecersiz_adet_hatalari(self):
        """Sıfır, negatif, float, geçersiz tip veya boolean adet verildiğinde ValueError fırlatıldığını test eder."""
        gecersiz_adetler = [0, -1, 1.5, "2", None, {'adet': 1}, True, False]
        for adet in gecersiz_adetler:
            with self.subTest(adet=adet):
                with self.assertRaises(ValueError):
                    hedef.siparis_tutari_hesapla(birim_fiyat=100.0, adet=adet)

    def test_gecersiz_indirim_orani_hatalari(self):
        """0-100 aralığı dışındaki veya geçersiz tipteki indirim oranlarında ValueError fırlatıldığını test eder."""
        gecersiz_indirimler = [-0.01, -10, 100.01, 150, "10", None, True, False]
        for indirim in gecersiz_indirimler:
            with self.subTest(indirim=indirim):
                with self.assertRaises(ValueError):
                    hedef.siparis_tutari_hesapla(birim_fiyat=100.0, adet=1, indirim_orani=indirim)

    def test_buyuk_ve_yuksek_degerler(self):
        """Çok büyük sipariş miktarları ve fiyatlar için doğru hesaplama yapıldığını doğrular."""
        # 500_000.0 * 20 = 10_000_000.0, %25 indirim -> 7_500_000.00 (Kargo bedava)
        sonuc = hedef.siparis_tutari_hesapla(birim_fiyat=500_000.0, adet=20, indirim_orani=25.0)
        self.assertEqual(sonuc, 7_500_000.00)


if __name__ == "__main__":
    unittest.main()
