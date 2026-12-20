#!/usr/bin/env python3
"""Cek kesehatan 8 situs Bang Best (GitHub Pages).

Jalan di GitHub Actions repo SIAP-ADMIN/SIAP-HAN tiap jam, tanpa secret,
tanpa commit. Gagal (exit 1) bila ada situs yang tidak HTTP 200 atau
penanda teksnya tidak ditemukan, agar terlihat merah di tab Actions.

Pakai:
  python3 tools/cek-situs.py            # cek sungguhan
  python3 tools/cek-situs.py --daftar   # tampilkan daftar saja, tanpa jaringan
  python3 tools/cek-situs.py --uji      # uji logika penanda, tanpa jaringan
"""
import sys
import urllib.error
import urllib.request

# (nama, url, penanda teks yang wajib ada di HTML)
SITUS = [
    ("Bank-Dbest", "https://bank-best.github.io/BANK-D-BEST/",
     ["D-BEST"]),
    ("Jaket-Berita", "https://jaket-berita.github.io/JAKET-BERITA/",
     ["Jaket-Berita"]),
    ("Best Invitation", "https://best-invitation.github.io/Best-Invite/",
     ["Best-Invitation", "Best Invitation"]),
    ("Portal SIAP-HAN", "https://siap-admin.github.io/SIAP-HAN/",
     ["Portal SIAP-HAN"]),
    ("SIP-HAN", "https://sip-han.github.io/SIP-HAN/",
     ["SIP-HAN"]),
    ("SI-JAK-HAN", "https://pk-infohan.github.io/SI-JAK-HAN/",
     ["SI JAK HAN", "SI-JAK-HAN"]),
    ("SIAP-GAS-HAN", "https://roinfohan2027.github.io/siapgashan/",
     ["SIAP GAS HAN", "SIAP-GAS-HAN"]),
    ("Cerita Bang Best", "https://bank-best-stories.github.io/BestStories/",
     ["Cerita Bang Best"]),
]

TIMEOUT_DETIK = 20
BATAS_BACA = 512 * 1024  # penanda ada di awal halaman; jangan unduh semua


def penanda_cocok(html, penanda):
    """True bila salah satu penanda ditemukan (tidak peka huruf besar/kecil)."""
    teks = html.lower()
    return any(p.lower() in teks for p in penanda)


def cek_satu(nama, url, penanda, pembuka=None):
    """Kembalikan (ok, pesan). pembuka bisa diganti saat pengujian."""
    permintaan = urllib.request.Request(
        url, headers={"User-Agent": "cek-situs-siap-han/1.0"})
    buka = pembuka or urllib.request.urlopen
    try:
        with buka(permintaan, timeout=TIMEOUT_DETIK) as resp:
            status = resp.status
            html = resp.read(BATAS_BACA).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return False, f"{nama}: HTTP {e.code} {url}"
    except Exception as e:  # DNS, timeout, TLS, dll.
        return False, f"{nama}: gagal dibuka ({type(e).__name__}: {e}) {url}"
    if status != 200:
        return False, f"{nama}: HTTP {status} {url}"
    if not penanda_cocok(html, penanda):
        return False, f"{nama}: HTTP 200 tapi penanda {penanda} tidak ada {url}"
    return True, f"{nama}: OK (HTTP 200, penanda ada)"


def uji():
    """Uji logika tanpa jaringan; exit 1 bila ada yang meleset."""
    kasus = [
        (penanda_cocok("<title>Portal SIAP-HAN</title>", ["Portal SIAP-HAN"]), True),
        (penanda_cocok("<title>portal siap-han</title>", ["Portal SIAP-HAN"]), True),
        (penanda_cocok("<title>404</title>", ["Portal SIAP-HAN"]), False),
        (penanda_cocok("Best Invitation", ["Best-Invitation", "Best Invitation"]), True),
        (len(SITUS), 8),
        (len({u for _, u, _ in SITUS}), 8),  # tidak ada URL dobel
        (all(u.startswith("https://") for _, u, _ in SITUS), True),
        (all(p for _, _, p in SITUS), True),
    ]

    class RespPalsu:
        def __init__(self, status, isi):
            self.status = status
            self._isi = isi.encode()

        def read(self, n=-1):
            return self._isi[:n]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    ok, _ = cek_satu("Uji", "https://contoh.invalid/", ["Halo"],
                     pembuka=lambda req, timeout: RespPalsu(200, "Halo dunia"))
    kasus.append((ok, True))
    ok, _ = cek_satu("Uji", "https://contoh.invalid/", ["Halo"],
                     pembuka=lambda req, timeout: RespPalsu(200, "isi lain"))
    kasus.append((ok, False))
    ok, _ = cek_satu("Uji", "https://contoh.invalid/", ["Halo"],
                     pembuka=lambda req, timeout: RespPalsu(503, "Halo"))
    kasus.append((ok, False))

    def gagal(req, timeout):
        raise urllib.error.URLError("tidak ada jaringan")

    ok, _ = cek_satu("Uji", "https://contoh.invalid/", ["Halo"], pembuka=gagal)
    kasus.append((ok, False))

    lolos = all(hasil == harap for hasil, harap in kasus)
    print(f"uji logika: {sum(1 for h, e in kasus if h == e)}/{len(kasus)} lolos")
    return 0 if lolos else 1


def main(argv):
    if "--daftar" in argv:
        for nama, url, penanda in SITUS:
            print(f"{nama}\t{url}\tpenanda: {' / '.join(penanda)}")
        return 0
    if "--uji" in argv:
        return uji()
    gagal = 0
    for nama, url, penanda in SITUS:
        ok, pesan = cek_satu(nama, url, penanda)
        print(("OK   " if ok else "GAGAL") + " " + pesan)
        gagal += 0 if ok else 1
    if gagal:
        print(f"\n{gagal} dari {len(SITUS)} situs bermasalah.")
        return 1
    print(f"\nSemua {len(SITUS)} situs sehat.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
