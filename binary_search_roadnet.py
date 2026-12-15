"""Binary Search Iteratif vs Rekursif pada graf jalan roadNet-CA (program terminal)."""
import csv
import gc
import gzip
import math
import random
import statistics
import sys
import time
from pathlib import Path

try:
    import matplotlib.pyplot as plt
except ImportError:
    sys.exit("matplotlib belum terpasang. Jalankan: pip install matplotlib")

FOLDER = Path(__file__).resolve().parent
HASIL = FOLDER / "hasil"
JUMLAH_KUNCI = 20_000
ULANGAN = 7
SEED = 2026
UKURAN = [1, 10, 20, 50, 100, 500, 1_000, 5_000, 10_000,
          50_000, 100_000, 500_000, 1_000_000]
SKENARIO = {"1": ("rata-rata", "Rata-rata (kunci acak, ada)"),
            "2": ("terburuk", "Terburuk (kunci tidak ada)"),
            "3": ("terbaik", "Terbaik (kunci di tengah)")}
ALGO = {"1": ["iteratif"], "2": ["rekursif"], "3": ["iteratif", "rekursif"]}


# ---------------------------------------------------------------- algoritma
def bs_rec(a, key, lo, hi):
    if lo > hi:
        return -1
    mid = (lo + hi) // 2
    if a[mid] == key:
        return mid
    if a[mid] < key:
        return bs_rec(a, key, mid + 1, hi)
    return bs_rec(a, key, lo, mid - 1)


def bs_iter(a, key, lo, hi):
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == key:
            return mid
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


FUNGSI = {"iteratif": bs_iter, "rekursif": bs_rec}


def hitung_langkah(a, key, n):
    """Jumlah elemen tengah yang diperiksa (dihitung terpisah dari timer)."""
    lo, hi, langkah = 0, n - 1, 0
    while lo <= hi:
        mid = (lo + hi) // 2
        langkah += 1
        if a[mid] == key:
            break
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return langkah


# ---------------------------------------------------------------- data
def muat_data():
    for nama in ("roadNet-CA.txt", "roadNet-CA.txt.gz"):
        berkas = FOLDER / nama
        if berkas.exists():
            break
    else:
        sys.exit(f"Dataset tidak ditemukan.\n"
                 f"Unduh https://snap.stanford.edu/data/roadNet-CA.html\n"
                 f"lalu taruh roadNet-CA.txt (atau .txt.gz) di folder: {FOLDER}")

    print(f"Memuat {berkas.name} (bisa sampai beberapa puluh detik)...")
    buka = gzip.open if berkas.suffix == ".gz" else open
    gc.disable()
    kode = []
    with buka(berkas, "rt") as f:
        for baris in f:
            if baris.startswith("#") or not baris.strip():
                continue
            asal, tujuan = baris.split()
            kode.append((int(asal) << 32) | int(tujuan))
    kode.sort()  # urut menurut FromNodeId, lalu ToNodeId
    asal = [k >> 32 for k in kode]
    tujuan = [k & 0xFFFFFFFF for k in kode]
    del kode
    titik = list(dict.fromkeys(asal))  # ID unik, tetap terurut
    gc.enable()
    print(f"Selesai: {len(titik):,} titik lokasi, {len(asal):,} ruas berarah.")
    return titik, asal, tujuan


# ---------------------------------------------------------------- pengukuran
def buat_kunci(a, n, skenario):
    acak = random.Random(SEED)
    if skenario == "terbaik":
        return [a[(n - 1) // 2]] * JUMLAH_KUNCI
    if skenario == "terburuk":
        # nilai x - 0.5 pasti tidak ada karena semua ID bilangan bulat
        return [a[acak.randrange(n)] - 0.5 for _ in range(JUMLAH_KUNCI)]
    return [a[acak.randrange(n)] for _ in range(JUMLAH_KUNCI)]


def waktu_per_cari(fungsi, a, kunci, n):
    """Median dari ULANGAN percobaan, dalam mikrodetik per pencarian."""
    hi = n - 1
    hasil = []
    gc.disable()
    for _ in range(ULANGAN):
        mulai = time.perf_counter_ns()
        for k in kunci:
            fungsi(a, k, 0, hi)
        hasil.append((time.perf_counter_ns() - mulai) / len(kunci) / 1000)
    gc.enable()
    return statistics.median(hasil)


def uji(a, daftar_n, skenario, algoritma):
    judul = f"{'n':>11} {'Langkah':>8}"
    judul += "".join(f" {x.title() + ' (us)':>14}" for x in algoritma)
    if len(algoritma) == 2:
        judul += f" {'Rek/Iter':>9}"
    print("\n" + judul + "\n" + "-" * len(judul))

    baris_hasil = []
    for n in daftar_n:
        kunci = buat_kunci(a, n, skenario)
        r = {"n": n,
             "langkah": sum(hitung_langkah(a, k, n) for k in kunci) / len(kunci)}
        for x in algoritma:
            r[x] = waktu_per_cari(FUNGSI[x], a, kunci, n)
        teks = f"{n:>11,} {r['langkah']:>8.1f}"
        teks += "".join(f" {r[x]:>14.3f}" for x in algoritma)
        if len(algoritma) == 2:
            r["rasio"] = r["rekursif"] / r["iteratif"]
            teks += f" {r['rasio']:>8.2f}x"
        print(teks, flush=True)
        baris_hasil.append(r)
    return baris_hasil


def simpan_dan_grafik(hasil, algoritma, nama, label, tampil):
    HASIL.mkdir(exist_ok=True)
    with open(HASIL / f"{nama}.csv", "w", newline="") as f:
        tulis = csv.DictWriter(f, fieldnames=list(hasil[0]))
        tulis.writeheader()
        tulis.writerows(hasil)

    n = [r["n"] for r in hasil]
    fig, (kiri, kanan) = plt.subplots(1, 2, figsize=(12, 4.4))
    for x in algoritma:
        gaya = "o-" if x == "iteratif" else "s--"
        warna = "tab:blue" if x == "iteratif" else "tab:orange"
        kiri.plot(n, [r[x] for r in hasil], gaya, color=warna, label=x.title())
    kiri.set(title=f"Running time - {label}", ylabel="us per pencarian")
    kanan.plot(n, [r["langkah"] for r in hasil], "o-", label="Rata-rata langkah")
    kanan.plot(n, [math.log2(v) + 1 for v in n], ":", label="log2 n + 1")
    kanan.set(title="Jumlah langkah vs n", ylabel="langkah")
    for sumbu in (kiri, kanan):
        sumbu.set_xscale("log")
        sumbu.set_xlabel("input size n (skala log)")
        sumbu.grid(alpha=0.3)
        sumbu.legend()
    fig.tight_layout()
    fig.savefig(HASIL / f"{nama}.png", dpi=150)
    print(f"Tersimpan: hasil/{nama}.png dan hasil/{nama}.csv")
    if tampil:
        print("Tutup jendela grafik untuk kembali ke menu.")
        plt.show()
    plt.close(fig)


# ---------------------------------------------------------------- antarmuka
def pilih(judul, opsi):
    print(f"\n{judul}")
    for k, v in opsi.items():
        print(f"  {k}. {v}")
    while True:
        jawab = input("Pilih: ").strip()
        if jawab in opsi:
            return jawab
        print("Pilihan tidak ada.")


def angka(teks, minimal, maksimal, bawaan=None):
    while True:
        jawab = input(teks).strip().replace(".", "").replace(",", "")
        if not jawab and bawaan is not None:
            return bawaan
        if jawab.isdigit() and minimal <= int(jawab) <= maksimal:
            return int(jawab)
        print(f"Masukkan angka {minimal:,} sampai {maksimal:,}.")


def pilih_algoritma():
    return ALGO[pilih("Algoritma:", {"1": "Iteratif", "2": "Rekursif",
                                     "3": "Bandingkan keduanya"})]


def cari(a, tujuan=None):
    algoritma = pilih_algoritma()
    n = angka(f"Input size n (1 - {len(a):,}, Enter = semua): ",
              1, len(a), len(a))
    print(f"ID pada rentang ini: {a[0]} sampai {a[n - 1]}")
    key = angka("ID yang dicari: ", 0, 2**32)
    for x in algoritma:
        fungsi = FUNGSI[x]
        indeks = fungsi(a, key, 0, n - 1)
        waktu = waktu_per_cari(fungsi, a, [key] * JUMLAH_KUNCI, n)
        status = f"ditemukan di indeks {indeks:,}" if indeks >= 0 else "tidak ditemukan"
        print(f"  {x.title():<9}: {status} | {hitung_langkah(a, key, n)} langkah"
              f" | {waktu:.3f} us")
    if tujuan is not None and indeks >= 0:
        kiri, kanan = indeks, indeks
        while kiri > 0 and a[kiri - 1] == key:
            kiri -= 1
        while kanan < n - 1 and a[kanan + 1] == key:
            kanan += 1
        print(f"Ruas jalan keluar dari titik {key}:")
        for i in range(kiri, kanan + 1):
            print(f"  {key} -> {tujuan[i]}")


def pilih_dataset(titik, asal):
    d = pilih("Data:", {"1": f"Titik lokasi ({len(titik):,})",
                        "2": f"Ruas jalan ({len(asal):,})"})
    return (titik, "titik", "Titik lokasi") if d == "1" else (asal, "ruas", "Ruas jalan")


def ukuran_bawaan(titik, a):
    return sorted({n for n in UKURAN + [len(titik), len(a)] if n <= len(a)})


def uji_manual(titik, asal):
    a, kode, nama_data = pilih_dataset(titik, asal)
    algoritma = pilih_algoritma()
    s, label = SKENARIO[pilih("Skenario:", {k: v[1] for k, v in SKENARIO.items()})]
    print("\nIsi input size dipisah spasi (contoh: 1 10 100 1000),")
    teks = input("atau tekan Enter untuk memakai daftar di laporan: ").split()
    if teks:
        daftar = sorted({int(t) for t in teks if t.isdigit() and 1 <= int(t) <= len(a)})
        if not daftar:
            print("Tidak ada ukuran yang valid.")
            return
    else:
        daftar = ukuran_bawaan(titik, a)
    hasil = uji(a, daftar, s, algoritma)
    nama = f"{kode}_{s}_{'_'.join(algoritma)}"
    simpan_dan_grafik(hasil, algoritma, nama, f"{nama_data}, {label}", tampil=True)


def uji_laporan(titik, asal):
    """Menjalankan keempat percobaan yang ada di laporan."""
    percobaan = [(titik, "titik", "Titik lokasi", "1"),
                 (titik, "titik", "Titik lokasi", "2"),
                 (titik, "titik", "Titik lokasi", "3"),
                 (asal, "ruas", "Ruas jalan", "1")]
    algoritma = ALGO["3"]
    for a, kode, nama_data, nomor in percobaan:
        s, label = SKENARIO[nomor]
        print(f"\n=== {nama_data} - {label} ===")
        hasil = uji(a, ukuran_bawaan(titik, a), s, algoritma)
        simpan_dan_grafik(hasil, algoritma, f"{kode}_{s}",
                          f"{nama_data}, {label}", tampil=False)
        rasio = [r["rasio"] for r in hasil if r["n"] >= 100]
        if rasio:
            print(f"Rata-rata rasio Rek/Iter (n >= 100): {statistics.mean(rasio):.2f}x")


def main():
    titik, asal, tujuan = muat_data()
    menu = {"1": "Cari titik lokasi",
            "2": "Cari ruas jalan",
            "3": "Uji running time (tabel + grafik)",
            "4": "Jalankan semua percobaan laporan",
            "0": "Keluar"}
    while True:
        p = pilih("===== BINARY SEARCH roadNet-CA =====", menu)
        if p == "1":
            cari(titik)
        elif p == "2":
            cari(asal, tujuan)
        elif p == "3":
            uji_manual(titik, asal)
        elif p == "4":
            uji_laporan(titik, asal)
        else:
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nKeluar.")
