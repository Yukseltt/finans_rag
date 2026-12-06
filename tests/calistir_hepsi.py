# Tum testleri calistirir: tests/test_*.py dosyalarinin her biri ayri surecte kosar.
# Testler sahte istemci kullanir; API'ye ve GEMINI_API_KEY'e dokunulmaz.
#
# Durumlar:
#   PASS         cikis kodu 0
#   SKIP (ortam) eksik paket veya veri yuzunden test hic calisamadi. Tani, stderr'in SON satirindaki
#                hata TURU adiyla konur (metin tahmin edilmez):
#                  ModuleNotFoundError                      -> SKIP
#                  FileNotFoundError ve yol data/ham iceriyor -> SKIP
#   FAIL         diger her sey (AssertionError, baska istisna, baska yol icin FileNotFoundError)
# Sinir: ModuleNotFoundError her modul icin SKIP sayilir; repo ici bir modul adi yanlis yazilirsa da
# SKIP gorunur. Ozet satiri modul adini gosterir, oradan fark edilir.
#
# Cikis kodu: FAIL varsa 1; yalniz SKIP varsa 0; suzgec eslesmezse 2.
# CI'da SKIP basari sayilmaz: CI'da ortam kurulu olmali, SKIP sayisi 0 beklenir.
#
# Kullanim:
#   python tests/calistir_hepsi.py            hepsi
#   python tests/calistir_hepsi.py yargic     adinda "yargic" gecen testler
import subprocess
import sys
import time
from pathlib import Path

TESTLER = Path(__file__).resolve().parent


def ortam_eksigi(stderr):
    """stderr'in son satirindaki hata turune bakar. Ortam eksigiyse hata satirini, degilse None doner."""
    satirlar = [s for s in stderr.splitlines() if s.strip()]
    if not satirlar:
        return None
    son = satirlar[-1].strip()
    tur, _, mesaj = son.partition(":")
    if tur == "ModuleNotFoundError":
        return son
    if tur == "FileNotFoundError" and ("data/ham" in mesaj or "data\\ham" in mesaj):
        return son
    return None


def main():
    suzgec = sys.argv[1] if len(sys.argv) > 1 else ""
    dosyalar = sorted(p for p in TESTLER.glob("test_*.py") if suzgec in p.name)
    if not dosyalar:
        print(f"eslesen test yok (suzgec: {suzgec!r})")
        return 2

    sonuclar = []  # (ad, durum, sure, ayrinti)
    for dosya in dosyalar:
        print(f"\n=== {dosya.name} ===", flush=True)
        t0 = time.time()
        s = subprocess.run([sys.executable, str(dosya)], stderr=subprocess.PIPE, text=True)
        sure = time.time() - t0
        sys.stdout.flush()
        sys.stderr.write(s.stderr)
        sys.stderr.flush()
        if s.returncode == 0:
            durum, ayrinti = "PASS", ""
        else:
            eksik = ortam_eksigi(s.stderr)
            durum, ayrinti = ("SKIP", eksik) if eksik else ("FAIL", "")
        sonuclar.append((dosya.name, durum, sure, ayrinti))

    print("\n=== OZET ===")
    for ad, durum, sure, ayrinti in sonuclar:
        etiket = "SKIP (ortam)" if durum == "SKIP" else durum
        print(f"{etiket:<13} {ad:<28} {sure:6.1f} s" + (f"  {ayrinti}" if ayrinti else ""))
    gecen = [r for r in sonuclar if r[1] == "PASS"]
    kalan = [r[0] for r in sonuclar if r[1] == "FAIL"]
    atlanan = [r[0] for r in sonuclar if r[1] == "SKIP"]
    print(f"\n{len(gecen)} gecti, {len(kalan)} FAIL, {len(atlanan)} SKIP (toplam {len(sonuclar)})")
    if kalan:
        print("FAIL: " + ", ".join(kalan))
    if atlanan:
        print("SKIP: " + ", ".join(atlanan) + "  (ortam eksik; CI'da basari sayilmaz)")
    return 1 if kalan else 0


if __name__ == "__main__":
    sys.exit(main())
