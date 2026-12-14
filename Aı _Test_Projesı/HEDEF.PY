FREE_SHIPPING_THRESHOLD = 1000.0
SHIPPING_FEE = 49.90


def siparis_tutari_hesapla(birim_fiyat: float, adet: int, indirim_orani: float = 0.0) -> float:
    """Birim fiyat, adet ve indirim oranına (0-100) göre kargo dahil toplam tutarı hesaplar."""
    if not isinstance(birim_fiyat, (int, float)) or isinstance(birim_fiyat, bool) or birim_fiyat <= 0:
        raise ValueError("Birim fiyat pozitif bir sayı olmalıdır.")
    if not isinstance(adet, int) or isinstance(adet, bool) or adet <= 0:
        raise ValueError("Adet pozitif bir tam sayı olmalıdır.")
    if not isinstance(indirim_orani, (int, float)) or isinstance(indirim_orani, bool) or not (0 <= indirim_orani <= 100):
        raise ValueError("İndirim oranı 0 ile 100 arasında olmalıdır.")

    ara_toplam = float(birim_fiyat) * adet
    indirimli_tutar = ara_toplam * (1.0 - float(indirim_orani) / 100.0)
    indirimli_tutar = round(indirimli_tutar, 2)

    if indirimli_tutar >= FREE_SHIPPING_THRESHOLD:
        return round(indirimli_tutar, 2)
    return round(indirimli_tutar + SHIPPING_FEE, 2)