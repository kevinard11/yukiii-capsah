# Capsah

Game kartu KevInside dengan Vue 3, Pinia, TypeScript, FastAPI dan PostgreSQL 18.
Baca [aturan dan keputusan awal](GAME_RULES.md) sebelum mengubah engine.

## Menjalankan di laptop

Gunakan Docker Compose v2 dan Make. Jalankan satu mode pada satu waktu
karena keduanya memakai port API 8011. Perintah start menunggu healthcheck,
lalu mengembalikan terminal. Pengunduhan awal memerlukan internet.

| Kebutuhan | Perintah |
| --- | --- |
| DEV dengan Vite dan reload Python | `make dev` lalu buka http://localhost:5186 |
| Ikuti log atau hentikan DEV | `make dev-logs` atau `make dev-stop` |
| Docker dengan aset hasil build | `make up` lalu buka http://localhost:8011 |
| Ikuti log atau hentikan Docker | `make logs` atau `make down` |
| Tes Python dan PostgreSQL sementara, lalu Vitest | `make test` |
| ESLint dan build frontend sesudah instalasi npm | `npm --prefix frontend run lint && make build` |

DEV memakai volume database sendiri. Perintah stop mempertahankan data.
PostgreSQL tidak membuka port ke host. Kredensial bawaan hanya untuk lokal.
Gunakan CAPSAH_DB_PASSWORD yang unik dan aman untuk URL sebelum menyiapkan volume baru.
Untuk melihat perubahan frontend DEV langsung gunakan port 5186.
Iframe KevInside membaca frontend/dist, jalankan make build setelah mengubah UI.
Setelah menambahkan revisi Alembic, jalankan ulang make dev.

## Integrasi KevInside

Gunakan branch enjoy-capsah di KevInside bersama branch capsah-game di sini.
Jalankan make dev di kedua repo untuk mode pengembangan atau make up di keduanya
untuk Docker. KevInside memerlukan dependensi lab seperti biasa. Jalankan migrasi
052 di database KevInside lewat prosedur startup normal agar admin dan user
mendapat izin capsah/read. Di DEV, Capsah meminta sesi ke host.docker.internal
pada port 8080. Docker memakai alias kevinside-capsah-auth di jaringan yukiii-edge.
SESSION_URL dapat diatur ke URL internal /session milik backend Go tepercaya.

Masuk ke Playground → Capsah untuk bermain sebagai tamu. Setelah login,
pilih Capsah di dashboard. Gunakan Main dengan bot untuk menyimpan
pertandingan atau Buat ruang untuk bermain bersama. Di Grup saya, anggota
dapat membuat ruang dan langsung memilih Gabung pada ruang yang belum penuh.
Untuk meja di luar grup, bagikan kode ruang agar pemain lain bisa bergabung.
Saat semua kursi terisi, permainan dimulai. Buka Permainan terakhir untuk
melanjutkan atau melihat hasil dan replay. Lobi menampilkan 30 permainan terakhir.
Cookie tamu berakhir saat sesi browser berakhir. Data tamu tanpa aktivitas
24 jam dibersihkan saat permainan tamu baru dibuat.

## Bermain bergantian dan mengatur kartu

Pilih Main bergantian dan isi nama unik untuk setiap kursi. Serahkan perangkat
kepada pemain yang namanya muncul. Tekan Buka untuk melihat kartu sendiri.
Semua kursi berbagi satu sesi, sehingga pemain tetap perlu saling percaya.
Untuk sesi terpisah, gunakan ruang setelah login. Pemilik dapat menekan Stop
dan mengonfirmasi untuk mengakhiri permainan tanpa memasukkannya ke klasemen.

Seret kartu ke garis penanda di sela dua kartu. Di mode Susun, ketuk satu
atau beberapa kartu, lalu seret salah satunya untuk memindahkan kelompok.
Di ponsel, tekan Pindahkan lalu ketuk kartu yang akan berada sesudah kelompok,
atau pilih Ke awal atau Ke akhir. Kedua tepi kosong di sisi tangan juga
menerima kartu yang diseret langsung. Urutan kelompok mengikuti posisi awal di tangan.
Dek pribadi hanya mengatur letak. Pilih kombinasi dari beberapa dek sekaligus.
Tekan Selesai untuk memakai 1–5 kartu yang masih ditandai saat menyusun.
Tentukan wajah tiap Joker sebelum bermain. Angka dan Simbol mengurutkan
tampilan sementara. Tekan Kembali untuk memulihkan susunan pribadi. Petunjuk
lain mengganti saran dan Matikan petunjuk mengembalikan pilihan sebelumnya.
Buka Riwayat untuk melihat ringkasan kartu keluar dan pilih putaran untuk
memeriksa langkah setiap pemain.

Untuk menawarkan kartu, pilih **Main & tawarkan** lalu pilih satu kartu
dan tekan **Kirim tawaran**. Jika semua lawan yang masih memegang
kartu dan belum lewat setuju,
penawar menang putaran. Pilih **Buka otomatis** atau **Tunjukkan saja**
saat menyiapkan meja.

Aktifkan WARIS saat mengatur meja agar pemain yang kehabisan kartu dan
memenangkan putaran bisa menunjuk pembuka berikutnya. Lihat [aturan meja](GAME_RULES.md).

## Pengacakan di server

Setiap kartu fisik mempunyai ID unik. Server mengeluarkan kartu pilihan
pemain sebelum mengacak sisanya dengan random.SystemRandom().shuffle dari
Python yang menggunakan sumber acak sistem operasi. Pengaturan kursi acak
hanya mengubah urutan giliran. Dek selalu diacak.

Server menyisihkan kartu tertinggi sebanyak sisa pembagian, mulai dari Joker
lalu 2♠, 2♥, 2♣, 2♦ dan seterusnya. Urutan acak menentukan pilihan saat
nilainya sama. Kartu dibagikan bergiliran dan diurutkan per tangan setelah dibagi.
Server memvalidasi giliran dan kepemilikan kartu. Pemain belum bisa memverifikasi
pengacakan server secara independen.

## Membaca kode dari satu langkah

1. [cards.py](backend/app/engine/cards.py) mengodekan kartu sebagai 54 × indeks dek
   ditambah indeks wajah. Misalnya kartu 0 dan 54 sama-sama 3♦ tetapi berbeda fisik.
   classify mengembalikan daftar nilai yang dapat dibandingkan berurutan oleh Python.
2. [game.py](backend/app/engine/game.py) mengurus pembagian, play, advance dan reset.
   hint hanya melihat kartu sendiri, meja dan aturan. Kandidat disusun per angka
   dan simbol. Saat menjawab, mesin hanya membuat ukuran kombinasi yang
   sesuai dengan meja, termasuk kemungkinan BOM. Bot Expert menghitung daftar
   kartu yang belum terlihat sekali per permintaan dan mengambil sampel baru
   untuk setiap single. Saran bersifat heuristik dan tidak mencakup semua kemungkinan.
3. [rooms.py](backend/app/rooms.py) menghubungkan [RoomService](backend/app/room_service.py)
   dengan [repository PostgreSQL](backend/app/room_repository.py). Untuk meja yang sudah
   ada, aksi yang dapat mengubah permainan mengunci baris dengan `FOR UPDATE`.
   Perubahan skor grup dan
   penyimpanan meja dalam JSONB memakai transaksi yang sama. [game_actions.py](backend/app/game_actions.py)
   memeriksa giliran dan versi langkah, lalu memanggil aturan permainan atau
   [chat](backend/app/chat.py). Fungsi `view` menyaring kartu dan pilihan suit.
4. [main.py](backend/app/main.py) memeriksa cookie melalui /session dan izin
   melalui /api/rbac/me. Aksi dikirim melalui POST /api/capsah-banting.
   WebSocket /ws/capsah-banting/{kode} mengirim perubahan tampilan per pemain.
   Koneksi memeriksa perubahan tiap 0,8 detik. Dalam satu proses, pemain di
   meja yang sama berbagi pembacaan PostgreSQL hingga 0,7 detik. Aksi meja
   meminta pembacaan baru. Saat meja menunggu manusia tanpa timer, server
   memeriksa keanggotaan dan versi baris PostgreSQL (`xmin`) sebelum membaca
   ulang JSONB. Perubahan chat dan susunan kartu juga mengubah versi baris.
   Persiapan, voting, giliran bot dan timer tetap diperiksa berkala.
   Server memeriksa keanggotaan dan menyusun tampilan
   per kursi, lalu melepas data bersama saat koneksi terakhir ditutup.
   Setiap proses menggunakan satu pool koneksi HTTP selama aplikasi hidup.
   Cookie berasal dari permintaan pemain. Pool tidak menyimpan cookie balasan.
   Pemeriksaan sesi dan izin tetap dilakukan pada setiap aksi pengguna yang
   masuk, saat membuka WebSocket, dan setiap 15 detik selama terhubung.
   Pemeriksaan sesi diulang sekali jika koneksi gagal atau layanan memberi 5xx.
   Penolakan izin tetap berlaku. Gunakan satu replika awal.
5. [store.ts](frontend/src/store.ts) menyimpan respons dan pilihan sementara.
   [App.vue](frontend/src/App.vue) menyusun tampilan. Untuk menelusuri pilihan
   kartu dan Joker, mulai dari [useCardSelection](frontend/src/useCardSelection.ts).
   Posisi kursi, animasi, dan peringkat ada di [useTableLayout](frontend/src/useTableLayout.ts).
   [useFullscreen](frontend/src/useFullscreen.ts) menangani layar penuh.

## Pengujian dan rilis

Gunakan Node 22+ untuk tes frontend lokal. Dengan DEV aktif, jalankan dari frontend:

```sh
npm ci --ignore-scripts
npx playwright install chromium
npx playwright test e2e/game.spec.ts
```

Untuk menguji iframe gunakan BASE=http://localhost:5199/playground/capsah.
Tes account.spec.ts memerlukan CAPSAH_TEST_AUTH=1, frontend KevInside
localhost:5199, origin tersebut diizinkan backend, dan database khusus pengujian
karena dua akun baru akan dibuat. Jangan gunakan database pengguna.

Workflow push.yml menguji kode dan membangun image AMD64 dan ARM64.
BuildKit menjalankan Node pada arsitektur runner untuk menghasilkan aset Vue
sekali saja. Cache GitHub Actions mempercepat build berikutnya. Tahap API
tetap memperbarui paket Alpine. Build image dibatasi 10 menit.
Trivy memeriksa kedua arsitektur dan memblokir temuan HIGH atau CRITICAL.
Job publish menyalin arsip OCI yang sudah diperiksa dan memverifikasi
kedua arsitektur pada manifest GHCR. Setelah semua job lulus pada push main,
satu image ghcr.io/kevinard11/yukiii-capsah/app bertag sha-<commit> berisi
FastAPI dan hasil build Vue. Database disiapkan melalui alembic upgrade head.

## Batas deployment

Untuk Cloudra, siapkan role dan database capsah terpisah pada PostgreSQL bersama.
Atur DATABASE_URL dengan driver postgresql+psycopg dan SESSION_URL ke backend
internal. Arahkan /apps/capsah-banting/, /api/capsah-banting dan
/ws/capsah-banting/ ke port 8000 Capsah sebelum aturan umum /api.
Teruskan Host, Origin, cookie dan upgrade WebSocket. Gunakan HTTPS.
Konfigurasi VPS, Codespaces, dan K3s belum diterapkan.
