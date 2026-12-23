// Setiap bagian dapat dicari tanpa bergantung pada tampilan atau urutan bab.
export type Chapter = {
  title: string;
  intro: string;
  topics: { title: string; text: string; cards?: string }[];
};

export const chapters: Chapter[] = [
  {
    title: "Cara bermain",
    intro:
      "Habiskan kartu di tangan untuk meraih peringkat teratas. Menang satu putaran memberimu hak membuka putaran berikutnya.",
    topics: [
      {
        title: "1. Buka putaran",
        text: "Pembuka bebas memainkan 1, 2, 3, atau 5 kartu yang membentuk kombinasi sah. Ketuk kartu untuk memilih, ketuk lagi untuk membatalkan, lalu tekan Mainkan.",
      },
      {
        title: "2. Balas atau lewat",
        cards: "7♦ 7♣ → 8♦ 8♥",
        text: "Ikuti arah meja. Balas dengan jumlah kartu yang sama dan nilai setara atau lebih tinggi. Contohnya, sepasang 8 mengalahkan sepasang 7. Jika tidak bisa atau ingin menyimpan kartu, pilih Lewat.",
      },
      {
        title: "3. Kuasai meja",
        text: "Setelah semua penantang lewat, pemilik kombinasi tertinggi menang putaran. Jika seri, pemimpin bergiliran menaikkan nilai atau lewat sebelum suit. Meja kemudian kosong dan pemenang boleh mengubah jumlah kartu yang dimainkan.",
      },
      {
        title: "4. Tentukan peringkat",
        text: "Pemain yang habis kartunya keluar dari permainan dan mendapat peringkat sesuai urutan selesai. Jika ia menang putaran, pemain aktif berikutnya membuka, kecuali WARIS aktif. Pertandingan berakhir saat tersisa paling banyak satu pemain aktif. Hasil ditampilkan dari #1 sampai terakhir.",
      },
      {
        title: "Waspadai kartu 2",
        text: "Jika BOM aktif, single 2 bisa dibalas dengan BOM meskipun itu kartu terakhir. Peringkat pemain yang menutup dengan 2 masih bisa berubah. Baca bab BOM & Charity sebelum mengambil risiko.",
      },
    ],
  },
  {
    title: "Menyiapkan meja",
    intro:
      "Pilih cara bermain, jumlah kartu, dan aturan tambahan sebelum membagikan kartu.",
    topics: [
      {
        title: "Bot, satu perangkat, atau daring",
        text: "Main dengan bot menyediakan level Mudah, Menengah, Sulit, dan Ahli. Main bergantian memakai satu perangkat dengan nama berbeda untuk setiap pemain. Setelah login, buat ruang umum dan bagikan kode ruang, atau buka Grup untuk bermain khusus anggota.",
      },
      {
        title: "Jumlah pemain dan dek",
        text: "Pilih 2–10 pemain dan 1–3 dek. Setiap dek berisi 52 kartu dan 2 Joker. Kartu dikocok di server dan dibagi rata. Contohnya, 3 dek untuk 5 pemain menghasilkan 32 kartu per pemain dengan 2 kartu sisa.",
      },
      {
        title: "Buang manual",
        text: "Di Edit dek, ketuk kartu yang ingin dikeluarkan dari setiap dek. Ketuk lagi untuk mengembalikannya. Jika Buang sisa otomatis dimatikan, jumlah kartu aktif harus habis dibagi dan setiap pemain mendapat minimal satu kartu.",
      },
      {
        title: "Buang tertinggi atau acak",
        text: "Setelah pilihan manual, mode tertinggi membuang sisa mulai dari Joker, lalu 2♠, 2♥, 2♣, 2♦, A♠, dan seterusnya. Kartu setara dipilih acak. Mode acak mengambil sisa dari hasil kocokan. Jika pembuka ditentukan oleh kartu 3, setidaknya satu 3 dipertahankan.",
      },
      {
        title: "Kursi dan pembuka",
        text: "Pilih arah kanan atau kiri. Atur urutan kursi sendiri atau aktifkan Kursi acak. Tentukan pembuka secara manual atau gunakan pemegang 3 tertinggi. Jika ada salinan identik, kursi pertama sesuai urutan main membuka. Jika semua 3 dibuang, pilih pembuka manual. Di ruang grup, pilih 3 tertinggi atau nama anggota yang akan bermain pertama. Jika anggota pilihan belum masuk, kursi terakhir dicadangkan untuknya. Pengacakan kursi tidak mengubah pilihan ini.",
      },
      {
        title: "Persiapan dan timer",
        text: "Ada 60 detik untuk menata kartu. Permainan mulai lebih cepat jika semua menekan Siap. Bot otomatis siap. Pada satu perangkat cukup sekali konfirmasi. Pilih timer giliran 15, 30, 60 detik, atau tanpa batas. Jika timer aktif, pilihan awal adalah Lewat. Saat meja kosong, hak membuka berpindah ke pemain berikutnya. Setelah ada kartu di meja, kamu lewat sampai putaran selesai. Pilih Mainkan kartu otomatis agar sistem memainkan langkah yang tersedia atau lewat jika tidak ada. Waktu dan aksi bot diperiksa saat meja terhubung atau dibuka kembali.",
      },
    ],
  },
  {
    title: "Nilai kartu & Joker",
    intro:
      "Bandingkan angka terlebih dahulu untuk single, pair, dan triple. Dek asal tidak menambah nilai kartu.",
    topics: [
      {
        title: "Angka dari rendah ke tinggi",
        cards: "3 4 5 6 7 8 9 10 J Q K A 2",
        text: "3 paling rendah dan 2 paling tinggi. Khusus urutan straight, 2 hanya boleh di awal.",
      },
      {
        title: "Simbol dari rendah ke tinggi",
        cards: "9♦ 9♣ 9♥ 9♠",
        text: "Wajik, keriting, hati, lalu sekop. Jika angkanya sama, 9♠ mengalahkan 9♥. Dua kartu dengan angka dan simbol identik bernilai seri.",
      },
      {
        title: "Joker merah dan hitam",
        cards: "7♣ ★ → 7♣ 7♠",
        text: "Kedua Joker setara. Ketuk Joker, tentukan angka dan simbol, lalu konfirmasi. Contohnya, pilih 7♠ untuk melengkapi pair. Ketuk lagi untuk membatalkan sebelum bermain. Setelah dimainkan, deklarasi terkunci dan tercatat di riwayat.",
      },
      {
        title: "Larang tutup single 2",
        text: "Jika opsi ini aktif, kamu tidak boleh menghabiskan tangan dengan satu 2, termasuk Joker yang menjadi 2. Pair atau triple 2 tetap boleh menutup. Jika harus membuka dan hanya tersisa satu 2, tekan Lewat. Hasilnya Gagal tutup dengan 2.",
      },
    ],
  },
  {
    title: "Kombinasi kartu",
    intro:
      "Untuk 5 kartu, urutannya dari paling lemah ke paling kuat adalah straight, flush, full house, straight flush, lalu four of a kind. Jenis yang lebih tinggi mengalahkan jenis di bawahnya.",
    topics: [
      {
        title: "Single · satu kartu",
        cards: "4♣ → 5♥",
        text: "Balas satu kartu dengan satu kartu. Angka lebih tinggi menang. Jika angkanya sama, bandingkan simbolnya.",
      },
      {
        title: "Pair · sepasang kartu",
        cards: "7♦ 7♥ → 7♣ 7♠",
        text: "Kedua kartu harus seangka. Bandingkan angka pasangan, lalu simbol tertinggi. Kedua pasangan ini bernilai 7, jadi pasangan yang memuat ♠ menang.",
      },
      {
        title: "Triple · tiga kartu seangka",
        cards: "J♦ J♣ J♥",
        text: "Balas dengan triple juga. Triple Q mengalahkan triple J. Jika angkanya sama, bandingkan simbol tertinggi.",
      },
      {
        title: "1 · Straight",
        cards: "2♦ 3♣ 4♠ 5♥ 6♦",
        text: "Lima angka berurutan. Bandingkan angka terakhir, lalu simbol dari ujung tertinggi ke terendah. 10–J–Q–K–A sah. J–Q–K–A–2 tidak sah sebagai straight.",
      },
      {
        title: "2 · Flush",
        cards: "3♥ 6♥ 8♥ J♥ A♥",
        text: "Lima kartu dengan simbol sama. Bandingkan simbol dahulu, lalu angka satu per satu dari terbesar ke terkecil.",
      },
      {
        title: "3 · Full house",
        cards: "8♦ 8♣ 8♥ K♣ K♠",
        text: "Satu triple dan satu pair. Bandingkan angka triple, lalu angka pair. Jika keduanya sama, bandingkan simbol tertinggi triple lalu pair. Triple 8 dengan pair K menang atas triple 7 dengan pair A.",
      },
      {
        title: "4 · Straight flush",
        cards: "6♣ 7♣ 8♣ 9♣ 10♣",
        text: "Lima angka berurutan dengan simbol sama. Bandingkan simbol terlebih dahulu, lalu angka terakhir. Aturan posisi 2 sama dengan straight.",
      },
      {
        title: "5 · Four of a kind",
        cards: "2♥ 2♥ 2♦ 2♣ 2♣",
        text: "Mainkan lima kartu dengan sedikitnya empat kartu seangka. Simbol boleh berulang dari dek berbeda. Pada contoh ini, 2♣ terakhir juga boleh diganti 3♥. Bandingkan angka kelompok lalu simbol tertingginya. Lima kartu ini bukan BOM.",
      },
    ],
  },
  {
    title: "Lewat & suit",
    intro:
      "Lewat (skip) mengakhiri kesempatan membalas biasa sampai putaran berganti. Jika BOM aktif, kesempatan BOM tetap berlaku.",
    topics: [
      {
        title: "Lewat sekarang atau lebih awal",
        text: "Setelah ada kartu di meja, kamu boleh lewat sebelum giliran jika masih berhak membalas. Di satu perangkat, tekan kursi pemain lalu Lewat lebih awal. Timer pemain aktif tidak berubah. Tunggu penawaran, WARIS, reaksi BOM atau suit selesai sebelum lewat lebih awal.",
      },
      {
        title: "Kapan otomatis lewat (auto skip)?",
        text: "Jika meja berisi pair dan kamu tinggal memegang satu kartu, kamu langsung dilewati. Hal yang sama berlaku untuk kurang dari 3 kartu saat triple dan kurang dari 5 saat kombinasi lima kartu. Jumlah yang pas tetap mendapat giliran. Pemain yang lewat tidak ikut voting penawaran.",
      },
      {
        title: "Nilai sama belum tentu suit",
        cards: "9♠ → 9♠ → 10♦",
        text: "Dua pemain memainkan 9♠ dari dek berbeda. Jika pemain berikutnya menaikkan ke 10♦, seri batal. Setelah lawan lain lewat, kedua pemilik 9♠ bergiliran menaikkan nilai atau lewat. Jika keduanya lewat, barulah mereka suit.",
      },
      {
        title: "Batu, gunting, kertas",
        text: "Batu mengalahkan gunting, gunting mengalahkan kertas, kertas mengalahkan batu. Pilihan pertama dirahasiakan sampai kedua pemain memilih. Jika seri, ulangi. Bila pesertanya lebih dari dua, pemenang menghadapi peserta berikutnya. Saat waktu habis, sistem memilih secara acak.",
      },
    ],
  },
  {
    title: "Penawaran",
    intro:
      "Tawarkan satu kartu agar lawan bersedia melewatkan sisa putaran. Semua pemilih yang berhak harus setuju.",
    topics: [
      {
        title: "Kirim tawaran",
        text: "Pilih kartu utama lalu tekan Main & tawarkan. Langkah utama langsung berlaku. Pilih satu kartu yang masih di tangan, lalu tekan Kirim tawaran. Kamu juga bisa memilih Tanpa tawaran. Tidak bisa menawar pada kartu terakhir, nilai seri, atau BOM. Reaksi BOM mendapat prioritas.",
      },
      {
        title: "Siapa yang memilih?",
        text: "Hanya lawan yang masih memegang kartu dan belum lewat. Pemain yang otomatis dilewati juga tidak ikut memilih. Dalam ruang daring, semua pemilih bisa langsung memilih Setuju atau Tolak dengan batas waktu yang sama. Di satu perangkat, pilih nama pemilih sebelum membuka kartu.",
      },
      {
        title: "Semua setuju",
        text: "Penawar menang putaran. Jika memilih Buka otomatis di pengaturan meja, kartu tawaran langsung menjadi single pembuka. Tentukan nilai Joker sebelum mengirim. Larangan menutup dengan single 2 tetap berlaku. Pada mode Tunjukkan saja, kartu tetap di tangan dan penawar bebas memilih pembuka yang sah.",
      },
      {
        title: "Satu menolak",
        text: "Tawaran batal, kartu tawaran tetap di tangan, dan giliran kembali ke penantang semestinya. Pemain yang sempat setuju tetap boleh membalas. Jika waktu penawar habis, tawaran batal. Jika waktu pemilih habis, suaranya dianggap menolak.",
      },
      {
        title: "Contoh strategi",
        text: "Kamu memainkan pair Q lalu menawarkan 3♦. Jika semua setuju dan mode Buka otomatis aktif, kamu membuka putaran baru dengan 3♦. Bot menyetujui nilai 3 sampai 7 jika punya kartu setara atau lebih tinggi, termasuk Joker.",
      },
    ],
  },
  {
    title: "BOM & Charity",
    intro:
      "Jika BOM dimatikan, kedua jenis BOM tidak berlaku. Jika diaktifkan, BOM empat simbol bisa membalas single 2. Centang juga BOM Royal Straight Flush untuk mengizinkan jenis kedua. BOM yang sudah dimainkan hanya bisa ditimpa BOM lebih kuat.",
    topics: [
      {
        title: "BOM empat simbol",
        cards: "2♠ → 7♦ 7♣ 7♥ 7♠",
        text: "Gunakan empat kartu seangka dengan keempat simbol berbeda, tanpa kartu tambahan. Joker boleh melengkapi kombinasi. Angka yang lebih tinggi mengalahkan BOM empat simbol sebelumnya.",
      },
      {
        title: "BOM royal flush",
        cards: "10♥ J♥ Q♥ K♥ A♥",
        text: "Jika opsi BOM Royal Straight Flush aktif, 10, J, Q, K, A dengan simbol sama mengalahkan single 2 dan semua BOM empat simbol. Jika opsi mati, kombinasi ini tetap sah sebagai straight flush biasa. Antar-royal flush, simbol lebih tinggi menang. BOM yang sama kuat atau lebih lemah tidak sah.",
      },
      {
        title: "Kesempatan privat",
        text: "Saat giliranmu, Pilih BOM membantu memilih kartu yang sesuai. Periksa pilihan lalu mainkan. Pemain yang sudah lewat tetap mendapat kesempatan khusus sesuai arah meja. Jika menolak, status lewat tetap berlaku. Pilihan ini bersifat pribadi dan penolakan tidak masuk riwayat publik. Di satu perangkat, buka tangan dahulu.",
      },
      {
        title: "Siapa yang menang?",
        text: "Tunggu semua kesempatan menimpa selesai. Pelaku BOM terakhir mendapat peringkat terbaik yang masih kosong. Pemenang sebelumnya tetap aman. Korban keluar, termasuk pemain yang baru saja menghabiskan kartu dengan 2. Korban terakhir menempati posisi terbawah.",
      },
      {
        title: "Contoh rantai enam pemain",
        text: "A memainkan 2. B mengebom A, C menimpa B, lalu D menimpa C. D meraih #1. C menjadi #6, B #5, dan A #4. E dan F melanjutkan Charity untuk memperebutkan #2 dan #3.",
      },
    ],
  },
  {
    title: "WARIS",
    intro:
      "WARIS memberi pemenang yang sudah kehabisan kartu kesempatan menunjuk pembuka berikutnya. Aktifkan sebelum bermain.",
    topics: [
      {
        title: "Syarat WARIS",
        text: "Kartu terakhir harus tetap menang setelah semua balasan dan suit selesai. Jika dikalahkan atau pertandingan sudah berakhir, WARIS tidak berlaku. Saat opsi ini mati, giliran mengikuti arah meja ke pemain aktif berikutnya.",
      },
      {
        title: "Pilih penerima",
        text: "Pilih siapa saja yang masih memiliki kartu, termasuk pemain yang lewat pada putaran tadi. Di satu perangkat, serahkan perangkat ke pemenang untuk membuka WARIS. Setelah dipilih, penerima membuka tangannya sendiri.",
      },
      {
        title: "Setelah BOM",
        text: "Pemenang BOM terakhir boleh menunjuk pembuka Charity jika WARIS aktif dan setidaknya dua pemain masih aktif. Bot atau pemain yang kehabisan waktu mengikuti urutan kursi aktif. Pilihan WARIS tercatat di putaran yang baru dimenangkan.",
      },
    ],
  },
  {
    title: "Tangan & meja",
    intro:
      "Atur kartu sesuai kebiasaanmu. Lawan hanya melihat jumlah kartu yang masih kamu pegang.",
    topics: [
      {
        title: "Susun dan pisahkan kartu",
        text: "Seret kartu ke sela atau ujung tangan untuk menyisipkannya. Untuk memindahkan beberapa sekaligus, tekan Susun, tandai kartu, lalu Pindahkan. Pilih + Dek baru untuk memisahkan kartu. Seret antardek atau gunakan Pindah ke agar kartu kembali ke Utama. Tekan Selesai. Kartu dari beberapa dek pribadi bisa dimainkan bersama.",
      },
      {
        title: "Urutkan dan pilih lebih awal",
        text: "Tekan Angka atau Simbol untuk mengurutkan sementara. Kembali memulihkan urutan manual. Kamu bisa memilih kartu sambil menunggu giliran. Pilihan yang masih ada tetap tersimpan ketika lawan bermain.",
      },
      {
        title: "Petunjuk",
        text: "Saat persiapan, tekan Petunjuk untuk menyorot kombinasi dari dek utama, meski kamu bukan pembuka. Tekan + Dek baru untuk memisahkannya atau Susun untuk mengatur posisi. Dek yang sudah dipisah tidak ikut disarankan lagi selama persiapan. Saat bermain, tekan Petunjuk untuk melihat langkah yang sah. Tekan Petunjuk lain untuk berganti kombinasi. Matikan petunjuk mengembalikan pilihan awal.",
      },
      {
        title: "Privasi dan peringatan",
        text: "Tangan sendiri terbuka kecuali saat bergantian di satu perangkat. Balik kartu menyembunyikannya. Buka kartu memulihkan pilihan. Ketuk kursi lawan untuk melihat deretan kartu tertutup, ketuk lagi untuk menutupnya. Tanda ⚠ muncul saat tersisa 1–6 kartu.",
      },
      {
        title: "Obrolan, stiker dan riwayat",
        text: "Meja menyimpan 40 pesan atau stiker terbaru. Pesan tampil sebentar di samping pengirim. Pada satu perangkat, nama pengirim mengikuti giliran. Buka Riwayat lalu pilih putaran untuk melihat langkah, kartu yang dibuang, suara penawaran, dan ringkasan kartu keluar. Kartu yang hanya ditawarkan tidak dihitung sebagai kartu keluar.",
      },
    ],
  },
  {
    title: "Grup & peringkat",
    intro:
      "Masuk lewat KevInside dan pilih Grup di lobi. Setiap grup memiliki ruang dan papan poin sendiri. Permainan grup terakhir ditampilkan terpisah dari permainan umum.",
    topics: [
      {
        title: "Buat atau ikuti grup",
        text: "Buka Buat grup atau minta masuk. Isi nama untuk membuat grup, atau gunakan kode grup dari pemilik dan pilih Minta masuk. Pemilik dapat menekan Perbarui daftar, lalu Terima atau Tolak. Anggota yang masuk di tengah kompetisi mulai dari 0 poin.",
      },
      {
        title: "Masuk ke meja",
        text: "Setiap anggota yang disetujui dapat memilih Buat ruang, mengatur meja, lalu menekan Buka ruang grup. Anggota lain memilih meja dari daftar dan mengetuk Gabung tanpa mengetik kode. Gunakan Kembali ke ruang jika sudah duduk. Daftar ruang diperbarui setiap 5 detik saat halaman grup terlihat.",
      },
      {
        title: "Poin per pertandingan",
        text: "Juara #1 mendapat +4, juara #2 mendapat +2, dan juara lainnya 0. Pecundang mendapat −1. Skor dihitung sekali saat pertandingan selesai. Pemain yang gagal menutup dengan 2 atau dikeluarkan mendapat −1.",
      },
      {
        title: "Skor saat BOM",
        text: "Di antara korban BOM, hanya korban terakhir mendapat −1. Korban sebelumnya mendapat 0. Pemain Charity yang masih memegang kartu di akhir tidak terkena pengurangan itu. Kemenangan multiplayer umum dihitung terpisah dari skor grup.",
      },
      {
        title: "Hapus grup",
        text: "Hanya pemilik yang bisa menghapus grup setelah semua ruang selesai atau dihentikan. Penghapusan menghilangkan keanggotaan dan seluruh poin grup secara permanen. Riwayat pertandingan tetap ada.",
      },
    ],
  },
  {
    title: "Kick & hentikan meja",
    intro:
      "Gunakan voting untuk mengeluarkan satu pemain. Pemilik ruang juga dapat menghentikan seluruh pertandingan.",
    topics: [
      {
        title: "Usulkan Kick",
        text: "Pilih Kick lalu nama lawan saat giliran biasa. Perlu sedikitnya 3 pemain aktif dengan akun terpisah. Tidak tersedia melawan bot atau pada satu perangkat. Kamu hanya boleh mengusulkan tiap lawan sekali per pertandingan, termasuk jika usulan ditolak.",
      },
      {
        title: "Voting rahasia",
        text: "Pengusul otomatis setuju. Target tidak memilih. Semua pemain aktif lainnya harus setuju dalam 45 detik. Satu penolakan atau waktu habis membatalkan usulan. Timer giliran dijeda selama voting. Riwayat hanya mencatat target dan hasil.",
      },
      {
        title: "Jika disetujui",
        text: "Target keluar dan dianggap kalah. Jika pemilik meja dikeluarkan, kontrol berpindah ke pemain aktif pertama menurut indeks kursi. Pemilik grup tetap sama.",
      },
      {
        title: "Stop atau kembali?",
        text: "Tombol kembali hanya membawamu keluar dari tampilan meja. Untuk menghentikan pertandingan bagi semua pemain, pemilik menekan Stop lalu Ya, hentikan. Pertandingan yang dihentikan tidak masuk klasemen dan tidak menambah poin grup.",
      },
    ],
  },
];
