# Capsah

## Membuat meja

Pilih 2–10 pemain dan 1–3 dek. Tiap dek berisi 52 kartu dan dua joker.
Editor menonaktifkan kartu fisik per dek. Pada mode otomatis, server mengacak
dan membuang kartu tertinggi sebanyak sisa pembagian setelah pilihan manual.
Kedua Joker setara dan dibuang lebih dulu, disusul 2♠, 2♥, 2♣, 2♦,
A♠ dan seterusnya. Jika nilainya sama, server memilih secara acak. Contoh 162 kartu untuk 5 pemain menghasilkan
32 kartu per orang dan 2 kartu disisihkan. Pada mode manual, jumlah kartu
harus habis dibagi. Posisi mengikuti urutan kursi pilihan atau acakan server.

Pilih pembuka manual atau pemegang 3 tertinggi. Jika ada beberapa 3 tertinggi
identik, kursi pertama dalam urutan bermain membuka. Mode otomatis menyisakan
setidaknya satu 3 saat membuang sisa. Bila semua 3 dinonaktifkan, pilih manual.

## Memainkan kartu

Urutan angka dari rendah ke tinggi adalah 3 sampai 10, J, Q, K, A, 2.
Simbol berurutan ♦ ♣ ♥ ♠. Dek asal tidak menaikkan nilai.
Joker merah dan hitam setara. Klik joker, pilih angka dan simbol lalu konfirmasi.
Klik lagi untuk membatalkan sebelum memainkan kartu. Riwayat menyimpan
identitas fisik dan deklarasi yang terkunci.

| Kombinasi | Perbandingan |
| --- | --- |
| Single, pair, triple | Angka sama dalam kelompok, lalu simbol tertinggi |
| Straight | Lima berurutan. Angka terakhir lalu simbol dari akhir ke awal |
| Flush | Simbol, lalu semua angka dari besar ke kecil |
| Full house | Angka triple lalu simbol tertinggi pada triple |
| Straight flush | Simbol lalu angka terakhir |
| Four of a kind | Empat sejenis dan satu kicker berbeda. Bandingkan empat kartu lewat angka lalu simbol tertinggi |

Urutan lima kartu di tabel dari lemah ke kuat. Straight memperlakukan 2
sebagai nilai terendah. 2–3–4–5–6 dan 10–J–Q–K–A sah. J–Q–K–A–2 tidak sah
sebagai straight. Balasan biasa memerlukan jumlah kartu yang sama.

## WARIS

WARIS dapat diaktifkan sebelum bermain. Secara bawaan opsi ini mati.
Jika kartu terakhir seorang pemain tidak terkalahkan setelah semua respons
dan suit selesai, ia menunjuk pembuka putaran berikutnya. Pilihan mencakup
semua pemain yang masih memiliki kartu, termasuk pemain yang sempat lewat.
Dalam mode satu perangkat, serahkan perangkat kepada pemenang untuk memilih.
Penerima membuka kartunya sendiri setelah giliran berpindah.

Keputusan dicatat di riwayat putaran yang baru dimenangkan. Bot dan pemain
yang kehabisan waktu mengikuti urutan kursi aktif. Jika kartu terakhir
dikalahkan, terjadi BOM atau pertandingan berakhir, WARIS tidak dijalankan.

## Kasus khusus

- Lewat berlaku sampai putaran berikutnya. Pemenang membuka kembali. Bila ia
  kehabisan kartu dan WARIS mati, kursi aktif berikutnya membuka sesuai arah permainan.
- Nilai identik tertinggi masuk suit setelah semua penantang selesai.
  Batu mengalahkan gunting, gunting mengalahkan kertas, kertas mengalahkan batu.
  Pilihan pertama dirahasiakan sampai kedua pihak memilih. Seri diulang.
  Lebih dari dua peserta diselesaikan satu lawan satu secara berurutan.
- Larangan penutup hanya berlaku untuk single 2, termasuk joker sebagai 2.
  Pair dan triple 2 boleh menutup. Jika pembuka hanya memiliki satu 2 dan
  larangan aktif, tekan Lewat untuk keluar dengan hasil gagal tutup.
- BOM membalas single 2 dengan empat simbol berbeda dari angka yang sama
  atau 10–J–Q–K–A satu simbol. Joker boleh melengkapi kombinasi.
  Pemain yang sudah lewat dan memiliki BOM mendapat kesempatan khusus sesuai
  arah meja. Bila menolak, status lewat tetap berlaku.
- Pelaku BOM langsung menjadi juara #1 dan keluar bersama korban BOM.
  Jika minimal dua pemain masih aktif, mereka melanjutkan charity match.
  Korban diberi tanda Pecundang · BOM dan pemain aktif terakhir Pecundang.
- Timer menjalankan aksi otomatis saat waktunya habis. Perkembangan bot dan
  timer diperiksa saat meja terhubung atau dibuka kembali.
- Klasemen mencatat kemenangan multiplayer berdasarkan pelaku BOM atau
  pemain pertama yang habis kartu. Ini statistik permainan bebas, tanpa rating.
