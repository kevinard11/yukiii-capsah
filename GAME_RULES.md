# Capsah

## Membuat meja

Pilih 2–10 pemain dan 1–3 dek. Tiap dek berisi 52 kartu dan dua joker.
Editor menonaktifkan kartu fisik per dek. Pada mode otomatis, server mengacak
dan membuang kartu tertinggi sebanyak sisa pembagian setelah pilihan manual.
Kedua Joker setara dan dibuang lebih dulu, disusul 2♠, 2♥, 2♣, 2♦,
A♠ dan seterusnya. Jika nilainya sama, server memilih secara acak. Contoh 162 kartu untuk 5 pemain menghasilkan
32 kartu per orang dan 2 kartu disisihkan. Pilih **Edit dek → Buang sisa otomatis
→ Buang kartu acak** untuk mengambil sisa dari hasil acakan tanpa mengutamakan
nilai kartu. Kartu yang dikeluarkan manual tetap tidak ikut diacak.
Pada mode manual, jumlah kartu
harus habis dibagi. Posisi mengikuti urutan kursi pilihan atau acakan server.

Di ruang grup, pilih 3 tertinggi atau nama anggota yang akan bermain pertama. Jika anggota pilihan belum masuk, kursi terakhir dicadangkan untuknya. Pengacakan kursi tidak mengubah pilihan ini.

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
| Full house | Angka triple, angka pair, lalu simbol tertinggi triple dan pair |
| Straight flush | Simbol lalu angka terakhir |
| Four of a kind | Lima kartu dengan minimal empat seangka. Simbol boleh berulang, misalnya 2♥ 2♥ 2♦ 2♣ dengan 3♥ atau 2♣. Bandingkan angka kelompok lalu simbol tertingginya |

Urutan lima kartu di tabel dari lemah ke kuat. Straight memperlakukan 2
sebagai nilai terendah. 2–3–4–5–6 dan 10–J–Q–K–A sah. J–Q–K–A–2 tidak sah
sebagai straight. Balasan biasa memerlukan jumlah kartu yang sama.

## Penawaran

Di lobi, tentukan apa yang terjadi jika semua pemain setuju.

- **Buka otomatis** (bawaan). Kartu tawaran langsung dimainkan sebagai single
  pembuka putaran berikutnya. Pilih nilai Joker sebelum mengirim. Larangan
  menutup dengan single 2 tetap berlaku jika aktif.
- **Tunjukkan saja**. Kartu tawaran tetap di tangan. Penawar bebas memainkan
  kartu atau kombinasi pembuka yang sah.

Pilih kartu utama lalu tekan **Main & tawarkan**. Langkah utama langsung
berlaku. Pilih satu kartu tersisa dan tekan **Kirim tawaran**, atau pilih
**Tanpa tawaran** untuk melanjutkan giliran biasa. Gunakan **Mainkan**
untuk bermain langsung tanpa menawarkan kartu.

Hanya lawan yang masih memegang kartu dan belum lewat pada putaran ini
yang memberikan suara. Di ruang daring, semua pemilih dapat langsung memilih
Setuju atau Tolak dalam batas waktu yang sama. Pada satu perangkat, pilih nama
pemilih sebelum membuka kartu. Semua pemilih harus setuju agar penawar menang
putaran. Satu penolakan membatalkan seluruh suara dan mengembalikan giliran
ke pemain yang semestinya membalas. Kartu tawaran tetap di tangan.
Riwayat mencatat suara dan kartu tawaran. Hanya kartu yang benar-benar
dimainkan yang masuk ringkasan kartu keluar.

Pemain yang kehabisan waktu saat menawar membatalkan tawaran. Saat memilih
suara, kehabisan waktu berarti menolak. Bot menyetujui tawaran bernilai
3 sampai 7 jika memiliki kartu yang setara atau lebih tinggi, termasuk Joker.
Penawaran tidak tersedia untuk kartu terakhir, seri, atau BOM. Reaksi BOM
pemain yang sudah lewat mendapat prioritas atas penawaran.

## WARIS

WARIS dapat diaktifkan sebelum bermain. Secara bawaan opsi ini mati.
Jika kartu terakhir seorang pemain tidak terkalahkan setelah semua respons
dan suit selesai, ia menunjuk pembuka putaran berikutnya. Pilihan mencakup
semua pemain yang masih memiliki kartu, termasuk pemain yang sempat lewat.
Dalam mode satu perangkat, serahkan perangkat kepada pemenang untuk memilih.
Penerima membuka kartunya sendiri setelah giliran berpindah.

Keputusan dicatat di riwayat putaran yang baru dimenangkan. Bot dan pemain
yang kehabisan waktu mengikuti urutan kursi aktif. Jika kartu terakhir
dikalahkan atau pertandingan berakhir, WARIS tidak dijalankan untuk pemain itu.
Jika WARIS aktif, pemenang rangkaian BOM menunjuk pembuka Charity setelah
semua kesempatan menimpa BOM selesai dan minimal dua pemain masih aktif.

## Kasus khusus

- Saat pair, triple, atau kombinasi lima kartu dimainkan, lawan dengan kartu
  lebih sedikit otomatis lewat dan tidak ikut memilih penawaran. Jumlah kartu
  yang sama tetap mendapat giliran. Riwayat mencatat siapa yang otomatis lewat.
- Lewat berlaku sampai putaran berikutnya. Pemenang membuka kembali. Bila ia
  kehabisan kartu dan WARIS mati, kursi aktif berikutnya membuka sesuai arah permainan.
- Setelah penantang lain lewat, pemilik nilai tertinggi yang seri mendapat giliran untuk menaikkan nilai atau lewat sesuai arah meja. Kenaikan membatalkan seri. Suit hanya terjadi bila semua pemilik nilai seri yang masih punya kartu lewat.
  Hanya pemain yang sedang memilih melihat tombol suit.
  Batu mengalahkan gunting, gunting mengalahkan kertas, kertas mengalahkan batu.
  Pilihan pertama dirahasiakan sampai kedua pihak memilih. Seri diulang.
  Lebih dari dua peserta diselesaikan satu lawan satu secara berurutan.
- Larangan penutup hanya berlaku untuk single 2, termasuk joker sebagai 2.
  Pair dan triple 2 boleh menutup. Jika pembuka hanya memiliki satu 2 dan
  larangan aktif, tekan Lewat untuk keluar dengan hasil gagal tutup.
- Jika BOM dimatikan, kedua jenis BOM tidak berlaku. Jika aktif, single 2
  bisa dibalas dengan BOM empat simbol. Gunakan tepat empat kartu
  seangka dengan empat simbol berbeda. Joker boleh melengkapi kombinasi.
  Opsi tambahan BOM Royal Straight Flush (default nonaktif) mengizinkan
  10–J–Q–K–A satu simbol sebagai BOM. Jika dimatikan, kombinasi ini tetap
  dapat dimainkan sebagai straight flush biasa.
  Pemain yang sudah lewat dan memiliki BOM mendapat kesempatan khusus sesuai
  arah meja. Bila menolak, status lewat tetap berlaku. Pilihan BOM hanya terlihat
  saat giliran sendiri. Melewatkan kesempatan BOM tidak tampil di riwayat.
  Pada perangkat bersama, buka tangan terlebih dahulu untuk melihat pilihan.
- Pemain aktif yang punya BOM lebih kuat boleh menimpa sesuai arah main,
  termasuk setelah lewat. Empat simbol dibandingkan berdasarkan angka.
  Royal flush mengalahkan empat simbol dan dibandingkan berdasarkan simbol.
  BOM setara atau lebih rendah tidak sah.
- Pemenang BOM terakhir menerima peringkat berikutnya. Peringkat yang sudah
  sah tetap. Korban yang baru menghabiskan kartu dengan 2 kehilangan
  peringkat sementara. Setiap korban keluar dari permainan.
- Contoh enam pemain dengan A memainkan 2, lalu B, C dan D melakukan BOM
  berurutan. D mendapat #1, C #6, B #5 dan A #4. E dan F memperebutkan #2
  dan #3 melalui Charity.
- Di Atur meja, pilih Timer giliran lalu tentukan aksi saat waktu habis.
  Default Lewat memindahkan hak membuka ke pemain aktif berikutnya jika meja
  kosong. Setelah ada kartu, berlaku aturan lewat biasa. Opsi Mainkan kartu
  otomatis memilih langkah sah jika tersedia. Aturan khusus untuk penawaran,
  WARIS, suit dan gagal tutup dengan 2 tetap berlaku. Perkembangan bot dan
  timer diperiksa saat meja terhubung atau dibuka kembali.
- Klasemen mencatat kemenangan multiplayer berdasarkan peringkat #1. Ini statistik permainan bebas, tanpa rating.


## Persiapan dan interaksi meja

- Setelah pembagian, semua pemain punya 60 detik untuk menata kartu. Timer
  giliran baru berjalan setelah waktu habis atau semua peserta menekan Siap.
  Selama persiapan, Petunjuk menyorot kartu dari dek utama sendiri tanpa
  mengubah giliran atau status Siap. Pilih Petunjuk lain untuk ganti kombinasi,
  + Dek baru untuk memisahkannya, atau Susun untuk mengatur posisi. Matikan
  petunjuk mengembalikan pilihan semula. Pada perangkat bersama buka kartu dulu.
  Bot otomatis siap. Pada satu perangkat, satu konfirmasi berlaku untuk meja.
- Pilih Susun, tandai kartu lalu pilih + Dek baru. Dek baru tampil di samping
  Utama. Seret kartu antardek atau pilih Pindah ke untuk mengembalikan kartu ke Utama. Selesai mengakhiri
  pengaturan. Pilihan bermain tetap aktif ketika berpindah dek. Kelompok
  disimpan per pemain dan tidak mengubah jumlah kartu maupun urutan manual.
- Tekan kursi lawan untuk menghitung kartu tertutup. Peringatan muncul saat
  tersisa satu sampai enam kartu. Chat menyimpan 40 pesan atau stiker terbaru
  per meja. Pesan dan stiker muncul sebentar di samping pengirim setelah panel ditutup. Dalam mode bergantian, pengirim adalah pemain yang memegang giliran.
- Setelah pembuka bermain, pemain yang masih boleh membalas dapat menekan
  Lewat sebelum gilirannya. Pada satu perangkat, tekan kursi pemain lalu Lewat
  lebih awal. Waktu pemain aktif tetap. Status lewat berakhir saat putaran baru.
  Reaksi BOM tetap diizinkan. Selesaikan penawaran, WARIS dan suit terlebih dulu.


## Privasi dan voting kick

Tangan terbuka saat masuk, kecuali pada pergantian pemain di satu perangkat.
Balik kartu menyembunyikan seluruh tangan. Buka kartu memulihkan pilihan
yang masih dimiliki, termasuk ketika lawan sudah selesai bermain.

Voting tersedia saat giliran biasa dengan minimal tiga akun aktif di satu meja.
Setiap pengusul mendapat satu kesempatan per lawan per pertandingan. Pengusul
otomatis setuju dan target tidak memberikan suara. Semua pemain aktif lainnya
harus setuju dalam 45 detik. Satu penolakan atau batas waktu membatalkan
voting. Timer giliran dijeda. Riwayat mencatat target dan hasil tanpa suara
atau nama pengusul. Jika pemilik meja keluar, kontrol meja berpindah ke akun
aktif berikutnya berdasarkan indeks kursi. Kepemilikan grup tetap.

## Grup privat dan poin

1. Masuk melalui KevInside. Tekan **Grup** di lobi Capsah, buka **Buat grup atau minta masuk**, isi nama dan pilih **Buat grup**.
2. Bagikan kode grup kepada calon anggota. Mereka memilih Minta masuk.
   Pemilik menekan Perbarui daftar lalu Terima atau Tolak. Anggota baru
   memperoleh 0 poin, termasuk saat pertandingan lain sedang berlangsung.
3. Setiap anggota dapat menekan Buat ruang di grupnya. Atur jumlah pemain dan aturan, lalu tekan **Buka ruang grup**. Anggota lain menekan **Grup** di lobi.
   Pilih meja di bawah kode grup berdasarkan pembuat, kode ruang dan kursi kosong.
   Tekan **Gabung** tanpa mengetik kode, atau **Kembali ke ruang** jika sudah duduk.
   Daftar diperbarui setiap lima detik saat lobi terlihat. Kode ruang tetap
   bisa digunakan dan tidak memberi akses kepada nonanggota.
4. Poin ditambahkan satu kali saat selesai. Juara pertama +4, kedua +2,
   juara lainnya 0, pecundang −1. Pada BOM, hanya korban terakhir mendapat
   −1 dan korban lainnya 0. Pemain yang dikeluarkan mendapat −1. Pertandingan
   yang dihentikan tidak dihitung. Skor grup terpisah dari klasemen umum.
5. Pemilik dapat menghapus grup setelah seluruh ruang selesai atau dihentikan.
   Penghapusan menghapus keanggotaan dan skor grup. Riwayat meja tetap ada.
