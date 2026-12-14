import ast
import os
import re
import subprocess
import sys
from datetime import datetime
from typing import Optional

from google import genai
from google.genai import types
from google.genai.errors import APIError

# ==============================================================================
# API ANAHTARINIZI AŞAĞIDAKİ TIRNAK İÇİNE YAZIN:
GEMINI_API_KEY = "AQ.Ab8RN6J1Z_zq9kXsukqf5i8Cd7o2SLq_lByZHxK_JeKYcSE9Sw"
# ==============================================================================

HEDEF_DOSYA = "hedef.py"
TEST_DOSYASI = "test_uretilen.py"
RAPOR_DOSYASI = "rapor.txt"
MODEL_ADI = "gemini-3.8-flash"


def baslik_yaz() -> None:
    """Program başlığını ve menüyü düzenli biçimde gösterir."""
    print("\n" + "=" * 62)
    print("   YAPAY ZEKÂ DESTEKLİ OTOMATİK BİRİM TEST VE HATA ANALİZİ")
    print("=" * 62)
    print("1 - Kaynak kodu göster")
    print("2 - Kaynak kodu sözdizimi kontrolü yap")
    print("3 - Yapay zekâ ile test üret")
    print("4 - Üretilen testleri göster")
    print("5 - Testleri çalıştır")
    print("6 - Test sonuçlarını analiz et")
    print("7 - Yapay zekâ ile hata analizi yap")
    print("8 - Rapor oluştur / göster")
    print("9 - Tüm işlemleri sırayla otomatik çalıştır")
    print("0 - Çıkış")
    print("=" * 62)


def kaynak_kodu_oku(dosya_yolu: str = HEDEF_DOSYA) -> Optional[str]:
    """Hedef Python dosyasının varlığını kontrol eder ve UTF-8 olarak okur."""
    print(f"\n[AŞAMA] {dosya_yolu} okunuyor...")
    if not os.path.isfile(dosya_yolu):
        print(f"[HATA] '{dosya_yolu}' dosyası bulunamadı. Lütfen dosyanın mevcut olduğundan emin olun.")
        return None

    try:
        with open(dosya_yolu, "r", encoding="utf-8") as f:
            icerik = f.read()
        if not icerik.strip():
            print(f"[UYARI] '{dosya_yolu}' dosyası boş.")
            return None
        print("[OK] Kaynak kod başarıyla okundu.")
        return icerik
    except OSError as exc:
        print(f"[HATA] Dosya okunurken hata oluştu: {exc}")
        return None


def kaynak_kodu_goster(kaynak_kod: Optional[str]) -> None:
    """Okunan kaynak kodu ekranda gösterir."""
    if not kaynak_kod:
        print("[UYARI] Önce kaynak kodu okumalısınız (Seçenek 1 veya 2).")
        return
    print("\n--- hedef.py İçeriği ---")
    for idx, satir in enumerate(kaynak_kod.splitlines(), start=1):
        print(f"{idx:3d} | {satir}")
    print("-" * 30)


def kod_kontrol(kaynak_kod: Optional[str], etiket: str = "Kaynak kod") -> bool:
    """ast.parse() ile Python sözdizimini kontrol eder."""
    print(f"\n[AŞAMA] {etiket} sözdizimi kontrol ediliyor...")
    if not kaynak_kod:
        print("[UYARI] Kontrol edilecek kod bulunamadı.")
        return False

    try:
        ast.parse(kaynak_kod)
        print("[OK] Sözdizimi geçerli (SyntaxError yok).")
        return True
    except SyntaxError as exc:
        print(f"[HATA] Sözdizimi hatası bulundu -> Satır {exc.lineno}: {exc.msg}")
        if exc.text:
            print(f"       Satır içeriği: {exc.text.strip()}")
        return False


def _genai_istemci_al() -> Optional[genai.Client]:
    """Kodun en üstündeki GEMINI_API_KEY değeriyle Gemini istemcisi döndürür."""
    anahtar = GEMINI_API_KEY.strip()
    if not anahtar or "BURAYA_GEMINI_API_KEY_YAZIN" in anahtar:
        print("[HATA] Lütfen main.py dosyasının üstündeki GEMINI_API_KEY alanına geçerli API anahtarınızı yazın.")
        return None
    return genai.Client(api_key=anahtar)


def _markdown_kod_temizle(metin: str) -> str:
    """Model yanıtındaki ```python ... ``` bloklarını temizler."""
    temiz = metin.strip()
    eslesme = re.search(r"```(?:python)?\s*\n(.*?)```", temiz, flags=re.DOTALL | re.IGNORECASE)
    if eslesme:
        return eslesme.group(1).strip() + "\n"
    return temiz + "\n"


def _ai_istek_gonder(sistem_mesaji: str, kullanici_mesaji: str) -> Optional[str]:
    """Google GenAI SDK üzerinden içerik üretim çağrısını güvenli şekilde yapar."""
    client = _genai_istemci_al()
    if client is None:
        return None

    try:
        print("[AI] Google Gemini ile iletişim kuruluyor...")
        response = client.models.generate_content(
            model=MODEL_ADI,
            contents=kullanici_mesaji,
            config=types.GenerateContentConfig(
                system_instruction=sistem_mesaji,
                temperature=0.2,
            ),
        )
        icerik = response.text
        if not icerik or not icerik.strip():
            print("[HATA] Yapay zekâdan boş yanıt döndü.")
            return None
        return icerik
    except APIError as exc:
        print(f"[HATA] Gemini API hatası: {exc}")
        return None
    except Exception as exc:
        print(f"[HATA] Beklenmeyen bağlantı veya API hatası: {exc}")
        return None


def test_kodu_uret(kaynak_kod: Optional[str]) -> Optional[str]:
    """Kaynak kodu yapay zekâya göndererek unittest kodu üretir; sözdizimi bozuksa 1 kez düzeltir."""
    print("\n[AŞAMA] Yapay zekâ unittest kodları üretiyor...")
    if not kaynak_kod:
        print("[UYARI] Test üretmek için önce kaynak kod okunmalıdır.")
        return None

    if not kod_kontrol(kaynak_kod, etiket="Hedef kaynak kod"):
        print("[UYARI] Sözdizimi hatalı kaynak kod yapay zekâya gönderilmedi.")
        return None

    sistem_mesaji = (
        "Sen kıdemli bir Python QA ve Test Otomasyon mühendisisin. "
        "Verilen hedef modül için standart kütüphane `unittest` kullanan kapsamlı birim testleri üret. "
        "En az 8 anlamlı test metodu (`test_...`) yaz. "
        "Şu senaryoları kapsa: normal durum, sınır değerler (%0, %100 indirim ve ücretsiz kargo eşiği 1000.0 altı/üstü), "
        "hatalı girdiler, geçersiz indirim oranları, ondalıklı değerler, ValueError istisna testleri ve yüksek/büyük değerler. "
        "Hedef modülü `import hedef` şeklinde içe aktar. "
        "ÇIKTI KURALI: Yalnızca doğrudan çalıştırılabilir saf Python kodu döndür. "
        "Markdown kod bloğu (```), açıklama metni veya yorum dışı ekstra yazı ekleme."
    )
    kullanici_mesaji = f"Aşağıdaki `hedef.py` kaynak kodu için birim testleri üret:\n\n{kaynak_kod}"

    ham_yanit = _ai_istek_gonder(sistem_mesaji, kullanici_mesaji)
    if not ham_yanit:
        return None

    test_kodu = _markdown_kod_temizle(ham_yanit)

    if not kod_kontrol(test_kodu, etiket="Üretilen test kodu"):
        print("[AI] Üretilen test kodunda sözdizimi hatası algılandı; tek seferlik otomatik düzeltme isteniyor...")
        duzeltme_istegi = (
            f"Aşağıdaki unittest kodunda sözdizimi hatası var. Hatayı düzelt ve yalnızca geçerli Python kodu döndür:\n\n"
            f"HEDEF KOD:\n{kaynak_kod}\n\n"
            f"HATALI TEST KODU:\n{test_kodu}"
        )
        ikinci_yanit = _ai_istek_gonder(sistem_mesaji, duzeltme_istegi)
        if not ikinci_yanit:
            print("[HATA] Otomatik düzeltme yanıtı alınamadı.")
            return None
        test_kodu = _markdown_kod_temizle(ikinci_yanit)
        if not kod_kontrol(test_kodu, etiket="Düzeltilmiş test kodu"):
            print("[HATA] Otomatik düzeltmeye rağmen üretilen test kodunda sözdizimi hatası sürüyor.")
            return None

    print("[OK] Geçerli unittest kodu başarıyla üretildi.")
    return test_kodu


def test_dosyasini_kaydet(test_kodu: Optional[str], dosya_yolu: str = TEST_DOSYASI) -> bool:
    """Üretilen test kodunu test_uretilen.py dosyasına kaydeder ve boş olmadığını doğrular."""
    print(f"\n[AŞAMA] {dosya_yolu} dosyasına kaydediliyor...")
    if not test_kodu or not test_kodu.strip():
        print("[HATA] Kaydedilecek test kodu boş. Sonraki aşamalar durduruldu.")
        return False

    try:
        with open(dosya_yolu, "w", encoding="utf-8") as f:
            f.write(test_kodu)

        if not os.path.isfile(dosya_yolu) or os.path.getsize(dosya_yolu) == 0:
            print(f"[HATA] '{dosya_yolu}' dosyası oluşturulamadı veya boş.")
            return False

        print(f"[OK] '{dosya_yolu}' başarıyla kaydedildi.")
        return True
    except OSError as exc:
        print(f"[HATA] Test dosyası kaydedilemedi: {exc}")
        return False


def testleri_goster(dosya_yolu: str = TEST_DOSYASI) -> None:
    """Üretilen test dosyasının içeriğini ekranda gösterir."""
    if not os.path.isfile(dosya_yolu) or os.path.getsize(dosya_yolu) == 0:
        print(f"[UYARI] '{dosya_yolu}' henüz oluşturulmamış veya boş. Önce test üretip kaydedin.")
        return
    with open(dosya_yolu, "r", encoding="utf-8") as f:
        icerik = f.read()
    print(f"\n--- {dosya_yolu} İçeriği ---")
    print(icerik)
    print("-" * 30)


def testleri_calistir(dosya_yolu: str = TEST_DOSYASI) -> Optional[dict]:
    """Testleri subprocess aracılığıyla çalıştırır ve returncode, stdout, stderr bilgilerini döndürür."""
    print(f"\n[AŞAMA] '{dosya_yolu}' testleri çalıştırılıyor...")
    if not os.path.isfile(dosya_yolu) or os.path.getsize(dosya_yolu) == 0:
        print(f"[UYARI] Çalıştırılacak geçerli bir '{dosya_yolu}' dosyası bulunamadı.")
        return None

    env = os.environ.copy()
    calisma_dizini = os.path.dirname(os.path.abspath(dosya_yolu)) or os.getcwd()
    env["PYTHONPATH"] = calisma_dizini + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    try:
        sonuc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", calisma_dizini, "-p", os.path.basename(dosya_yolu), "-v"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=60,
        )
        cikti_metni = (sonuc.stdout or "") + "\n" + (sonuc.stderr or "")
        print(cikti_metni.strip())

        if sonuc.returncode == 0:
            print("[OK] Tüm birim testler başarıyla geçti.")
        else:
            print("[UYARI] Test çalıştırma tamamlandı; başarısızlık veya hata tespit edildi.")

        return {
            "returncode": sonuc.returncode,
            "stdout": sonuc.stdout or "",
            "stderr": sonuc.stderr or "",
            "combined_output": cikti_metni,
        }
    except subprocess.TimeoutExpired:
        print("[HATA] Test çalıştırma zaman aşımına uğradı (60 sn).")
        return None
    except OSError as exc:
        print(f"[HATA] Test süreci başlatılamadı: {exc}")
        return None


def test_sonucu_analiz_et(test_sonucu: Optional[dict]) -> Optional[dict]:
    """Test çıktısından toplam, başarılı, başarısız ve hata veren test sayılarını çıkarır."""
    print("\n[AŞAMA] Test sonuçları analiz ediliyor...")
    if not test_sonucu:
        print("[UYARI] Analiz edilecek test sonucu yok. Önce testleri çalıştırın (Seçenek 5).")
        return None

    birlesik = test_sonucu.get("combined_output", "")
    returncode = test_sonucu.get("returncode", 1)

    ran_eslesme = re.search(r"Ran\s+(\d+)\s+tests?", birlesik)
    toplam = int(ran_eslesme.group(1)) if ran_eslesme else 0

    fail_eslesme = re.search(r"failures=(\d+)", birlesik)
    error_eslesme = re.search(r"errors=(\d+)", birlesik)

    basarisiz = int(fail_eslesme.group(1)) if fail_eslesme else 0
    hata = int(error_eslesme.group(1)) if error_eslesme else 0

    if returncode == 0 and toplam > 0 and basarisiz == 0 and hata == 0:
        basarili = toplam
    else:
        basarili = max(0, toplam - basarisiz - hata)

    ozet = (
        f"{toplam} testin {basarili}'i geçti, {basarisiz}'i başarısız, {hata}'i hata verdi."
        if toplam > 0
        else "Test sayısı çıktıdan ayrıştırılamadı."
    )

    analiz = {
        "toplam": toplam,
        "basarili": basarili,
        "basarisiz": basarisiz,
        "hata": hata,
        "gecerli_mi": returncode == 0 and toplam > 0 and basarisiz == 0 and hata == 0,
        "ozet": ozet,
    }

    print(f"[OK] {ozet}")
    return analiz


def hata_analizi(kaynak_kod: Optional[str], test_sonucu: Optional[dict], analiz: Optional[dict]) -> Optional[str]:
    """Başarısız test çıktısını kaynak kodla birlikte yapay zekâya gönderip analiz alır."""
    print("\n[AŞAMA] Yapay zekâ hata analizi yapıyor...")
    if not kaynak_kod or not test_sonucu:
        print("[UYARI] Hata analizi için kaynak kod ve çalıştırılmış test sonucu gereklidir.")
        return None

    if analiz and analiz.get("gecerli_mi"):
        print("[OK] Tüm testler başarılı olduğu için hata analizi gerekmedi.")
        return "Tüm testler başarılı geçti; kritik hata tespit edilmedi."

    sistem_mesaji = (
        "Sen bir yazılım kalite güvence (QA) ve hata ayıklama uzmanısın. "
        "Sana verilen Python kaynak kodunu ve unittest başarısızlık/hata çıktısını incele. "
        "Şu soruyu açıkça yanıtla: 'Hata kaynak kodda mı, testte mi, yoksa her ikisinde mi?' "
        "Kök nedeni kısa ve net açıkla, ardından düzeltme önerisi sun."
    )
    kullanici_mesaji = (
        f"KAYNAK KOD (hedef.py):\n```python\n{kaynak_kod}\n```\n\n"
        f"TEST ÇIKTISI (stdout + stderr):\n{test_sonucu.get('combined_output', '')}"
    )

    yanit = _ai_istek_gonder(sistem_mesaji, kullanici_mesaji)
    if not yanit:
        print("[HATA] Yapay zekâ hata analizi alınamadı.")
        return None

    print("[AI] Hata Analizi Sonucu:\n" + yanit.strip())
    return yanit.strip()


def rapor_olustur(
    kaynak_kod: Optional[str],
    test_sonucu: Optional[dict],
    analiz: Optional[dict],
    ai_analiz_metni: Optional[str],
    rapor_yolu: str = RAPOR_DOSYASI,
    ekleyerek_yaz: bool = True,
) -> bool:
    """Tarih/saat, test sonucu ve AI analizini rapor.txt dosyasına yazar."""
    print(f"\n[AŞAMA] '{rapor_yolu}' dosyasına rapor yazılıyor...")
    if not test_sonucu and not analiz and not ai_analiz_metni:
        print("[UYARI] Rapora yazılacak test sonucu veya analiz bulunamadı.")
        return False

    zaman_damgasi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ozet_satiri = analiz["ozet"] if analiz else "Analiz yapılmadı."
    ai_bolumu = ai_analiz_metni if ai_analiz_metni else "AI hata analizi yapılmadı."
    ham_cikti = test_sonucu.get("combined_output", "").strip() if test_sonucu else ""

    bolum = (
        "\n" + "=" * 65 + "\n"
        f"ÇALIŞTIRMA ZAMANI : {zaman_damgasi}\n"
        f"HEDEF DOSYA       : {HEDEF_DOSYA}\n"
        f"TEST ÖZETİ        : {ozet_satiri}\n"
        "-" * 65 + "\n"
        "[AI HATA ANALİZİ]\n"
        f"{ai_bolumu}\n"
        "-" * 65 + "\n"
        "[TEST ÇIKTISI]\n"
        f"{ham_cikti if ham_cikti else '(Çıktı yok)'}\n"
        + "=" * 65 + "\n"
    )

    mod = "a" if ekleyerek_yaz else "w"
    try:
        with open(rapor_yolu, mod, encoding="utf-8") as f:
            f.write(bolum)
        print(f"[OK] Rapor '{rapor_yolu}' dosyasına kaydedildi.")
        return True
    except OSError as exc:
        print(f"[HATA] Rapor dosyasına yazılamadı: {exc}")
        return False


def rapor_goster(rapor_yolu: str = RAPOR_DOSYASI) -> None:
    """Mevcut rapor.txt dosyasını ekranda gösterir."""
    if not os.path.isfile(rapor_yolu) or os.path.getsize(rapor_yolu) == 0:
        print(f"[UYARI] '{rapor_yolu}' henüz oluşturulmamış.")
        return
    with open(rapor_yolu, "r", encoding="utf-8") as f:
        print(f"\n--- {rapor_yolu} ---")
        print(f.read())


def otomatik_tam_akis(durum: dict) -> None:
    """9 numaralı seçenek: Tüm aşamaları doğru sırada otomatik çalıştırır."""
    print("\n[AŞAMA 1] hedef.py okunuyor...")
    kaynak_kod = kaynak_kodu_oku(HEDEF_DOSYA)
    durum["kaynak_kod"] = kaynak_kod
    if not kaynak_kod:
        print("[HATA] Otomatik akış durduruldu: kaynak kod okunamadı.")
        return

    print("\n[AŞAMA 2] Python sözdizimi kontrol ediliyor...")
    if not kod_kontrol(kaynak_kod, etiket=HEDEF_DOSYA):
        print("[HATA] Otomatik akış durduruldu: kaynak kodda sözdizimi hatası var.")
        return

    print("\n[AŞAMA 3] Yapay zekâ testleri üretiyor...")
    test_kodu = test_kodu_uret(kaynak_kod)
    durum["test_kodu"] = test_kodu
    if not test_kodu:
        print("[HATA] Otomatik akış durduruldu: test kodu üretilemedi.")
        return

    print("\n[AŞAMA 4] test_uretilen.py kaydediliyor...")
    if not test_dosyasini_kaydet(test_kodu, TEST_DOSYASI):
        print("[HATA] Otomatik akış durduruldu: test dosyası kaydedilemedi.")
        return

    print("\n[AŞAMA 5] Testler çalıştırılıyor...")
    test_sonucu = testleri_calistir(TEST_DOSYASI)
    durum["test_sonucu"] = test_sonucu
    if not test_sonucu:
        print("[HATA] Otomatik akış durduruldu: testler çalıştırılamadı.")
        return

    print("\n[AŞAMA 6] Test sonuçları analiz ediliyor...")
    analiz = test_sonucu_analiz_et(test_sonucu)
    durum["analiz"] = analiz

    ai_analiz = None
    if analiz and not analiz.get("gecerli_mi"):
        print("\n[AŞAMA 7] Yapay zekâ hata analizi yapıyor...")
        ai_analiz = hata_analizi(kaynak_kod, test_sonucu, analiz)
    else:
        ai_analiz = "Tüm testler başarılı geçti; hata analizi gerekmedi."
    durum["ai_analiz"] = ai_analiz

    print("\n[AŞAMA 8] rapor.txt oluşturuluyor...")
    rapor_olustur(kaynak_kod, test_sonucu, analiz, ai_analiz, RAPOR_DOSYASI, ekleyerek_yaz=True)


def menu() -> None:
    """Uygulamanın ana döngüsünü ve kullanıcı seçimlerini yönetir."""
    durum = {
        "kaynak_kod": None,
        "test_kodu": None,
        "test_sonucu": None,
        "analiz": None,
        "ai_analiz": None,
    }

    while True:
        baslik_yaz()
        secim = input("Seçiminiz (0-9): ").strip()

        if secim == "0":
            print("[OK] Programdan çıkılıyor. İyi çalışmalar!")
            break
        elif secim == "1":
            if durum["kaynak_kod"] is None:
                durum["kaynak_kod"] = kaynak_kodu_oku(HEDEF_DOSYA)
            kaynak_kodu_goster(durum["kaynak_kod"])
        elif secim == "2":
            if durum["kaynak_kod"] is None:
                durum["kaynak_kod"] = kaynak_kodu_oku(HEDEF_DOSYA)
            kod_kontrol(durum["kaynak_kod"], etiket=HEDEF_DOSYA)
        elif secim == "3":
            if durum["kaynak_kod"] is None:
                durum["kaynak_kod"] = kaynak_kodu_oku(HEDEF_DOSYA)
            durum["test_kodu"] = test_kodu_uret(durum["kaynak_kod"])
            if durum["test_kodu"]:
                test_dosyasini_kaydet(durum["test_kodu"], TEST_DOSYASI)
        elif secim == "4":
            testleri_goster(TEST_DOSYASI)
        elif secim == "5":
            if not os.path.isfile(TEST_DOSYASI):
                print(f"[UYARI] '{TEST_DOSYASI}' bulunamadı. Önce Seçenek 3 ile test üretin.")
                continue
            durum["test_sonucu"] = testleri_calistir(TEST_DOSYASI)
            durum["analiz"] = None
            durum["ai_analiz"] = None
        elif secim == "6":
            durum["analiz"] = test_sonucu_analiz_et(durum["test_sonucu"])
        elif secim == "7":
            if durum["kaynak_kod"] is None:
                durum["kaynak_kod"] = kaynak_kodu_oku(HEDEF_DOSYA)
            if durum["test_sonucu"] is None:
                print("[UYARI] Önce testleri çalıştırmalısınız (Seçenek 5).")
                continue
            if durum["analiz"] is None:
                durum["analiz"] = test_sonucu_analiz_et(durum["test_sonucu"])
            durum["ai_analiz"] = hata_analizi(durum["kaynak_kod"], durum["test_sonucu"], durum["analiz"])
        elif secim == "8":
            if durum["test_sonucu"] is None and durum["analiz"] is None:
                print("[UYARI] Henüz yeni bir test sonucu yok; mevcut rapor varsa gösteriliyor.")
                rapor_goster(RAPOR_DOSYASI)
            else:
                rapor_olustur(
                    durum["kaynak_kod"],
                    durum["test_sonucu"],
                    durum["analiz"],
                    durum["ai_analiz"],
                    RAPOR_DOSYASI,
                    ekleyerek_yaz=True,
                )
                rapor_goster(RAPOR_DOSYASI)
        elif secim == "9":
            otomatik_tam_akis(durum)
        else:
            print("[UYARI] Geçersiz seçim! Lütfen 0 ile 9 arasında bir değer girin.")


def main() -> None:
    """Uygulama giriş noktası."""
    menu()


if __name__ == "__main__":
    main()