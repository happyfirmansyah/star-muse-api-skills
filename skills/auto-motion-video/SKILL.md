---
name: auto-motion-video
description: Ubah video mentah jadi video vertikal 9:16 siap upload dengan motion kamera terjadwal (zoom/pan/shake/punch), subtitle karaoke/efek teks, sisipan B-roll, sound effect sintesis, dan ducking backsound — cukup pilih satu dari 10 preset style orisinal. Pakai saat Happy mengirim video mentah dan minta dibuatkan versi motion/bergerak ala tools auto-motion, atau minta subtitle karaoke + efek teks cepat tanpa edit manual.
---

# Auto Motion Video (orisinal, milik workspace ini)

Mekanisme: **video mentah masuk → pilih style → keluar video 1080×1920** dengan
motion, efek teks/subtitle karaoke, sisipan B-roll, sound effect, dan backsound
yang di-ducking. Semua preset, nama gaya, SFX, dan kode adalah buatan sendiri
(Python + ffmpeg lokal). Jangan menyalin aset, kode, atau nama style produk
pihak lain; yang ditiru hanya mekanismenya.

Mesin: `scripts/auto_motion.py` (satu file, tanpa dependensi selain ffmpeg
dengan libass + Python 3 standar).

## Cara Happy memakainya

Happy cukup kirim video mentah + sebut style (atau bilang "terserah, pilihkan").
Agent yang menjalankan pipeline; Happy tidak perlu menyentuh perintah apa pun.
Bila Happy tidak menyebut style, pilihkan dari tabel preset sesuai isi video,
lalu sebutkan pilihan itu saat menyerahkan hasil.

## Input yang diterima

| Input | Wajib? | Catatan |
|---|---|---|
| Video mentah | Ya | Format apa pun yang dibaca ffmpeg; vertikal/horizontal/persegi semua dinormalisasi crop-center ke 1080×1920 |
| Style | Tidak | Default `energi-kuning`; lihat tabel preset |
| Judul hook | Tidak | Teks besar di atas, muncul 0–2,8 detik dengan slide + fade |
| Caption | Tidak | File `.srt` (bertimestamp), file `.txt` satu baris per caption (dibagi rata), `.txt` format `awal-akhir \| teks`, atau `--caption-text "baris 1\|baris 2"` |
| Folder B-roll | Tidak | Klip di folder disisipkan full-screen geser-masuk mulai detik ke-4, tiap 7 detik, tampil 2 detik |
| Backsound | Tidak | File audio apa pun; otomatis di-ducking (sidechain) di bawah suara utama |
| Batas durasi | Tidak | `--max-duration` untuk memotong |

Caption dari ucapan: transkrip dibuat di luar script (tool transkripsi yang
tersedia di workspace) lalu disimpan sebagai `.srt`/`.txt`. Script sendiri
tidak melakukan speech-to-text. Bila tidak ada caption dan video berisi
ucapan penting, buat transkrip dulu; bila video tanpa ucapan, caption boleh
berupa teks hook per beat yang ditulis agent dari isi visual — jangan
mengarang ucapan yang tidak ada.

## Preset style (10 gaya orisinal)

| Style | Rasa visual | Motion | Cocok untuk |
|---|---|---|---|
| `energi-kuning` | Karaoke kuning besar, outline hitam tebal | Punch zoom + shake tiap 2 dtk | Hook viral, fakta, ranking |
| `sinema-gelap` | Serif putih, bar hitam atas-bawah, vignette | Zoom lambat 9 dtk, pan halus | Cerita, misteri, horor |
| `neon-malam` | Teks cyan-magenta menyala, bingkai neon | Zoom cepat + punch 1,5 dtk | Musik, gaming, suasana malam |
| `kertas-krem` | Bingkai kertas krem, serif cokelat | Pan lembut, tanpa shake | Edukasi, refleksi, Noesis |
| `berita-cepat` | Lower-third merah-putih | Punch ringan 2,5 dtk + thump | Fakta/info cepat, pengumuman |
| `pastel-lembut` | Pastel pink-biru, teks membulat | Zoom lembut, pop teks | Lifestyle, anak, heartwarming |
| `komik-pop` | Bingkai komik hitam-putih tebal | Punch besar + shake 1,8 dtk | Lucu, reaksi, Top 5 |
| `minimal-bersih` | Caption putih kecil, kotak transparan | Gerak sangat halus | Brand, profesional, produk |
| `retro-vhs` | Noise VHS, warna pudar, monospace | Shake kecil + chroma shift | Nostalgia, throwback |
| `emas-premium` | Emas di atas hitam, bingkai garis emas ganda | Zoom anggun 8 dtk | Produk premium, ucapan, aki/otomotif mewah |

Daftar + deskripsi juga bisa dilihat dengan `--list-styles`.

## Langkah menjalankan

```bash
python3 ~/workspace/custom-skills/auto-motion-video/scripts/auto_motion.py \
  --input mentah.mp4 \
  --style energi-kuning \
  --title "Judul hook di sini" \
  --captions caption.txt \
  --broll-dir folder-broll \
  --music backsound.mp3 \
  --output hasil-master.mp4 \
  --preview-out hasil-preview-wa.mp4
```

Yang dikerjakan pipeline otomatis:
1. Normalisasi 1080×1920 30 fps (scale + crop tengah, sumber diperbesar ke
   1440×2560 dulu agar zoom tetap tajam).
2. Motion kamera terjadwal sesuai preset: zoom bernapas (cosine), punch zoom
   meluruh di tiap beat, pan sinus, shake meluruh setelah beat.
3. Sisipan B-roll geser-masuk dari kanan bila folder disediakan.
4. Color grade + bingkai/overlay khas preset.
5. Subtitle karaoke ASS: kata terisi warna mengikuti waktu (proporsional
   panjang kata), teks pop membesar di awal baris untuk preset energik.
6. Judul hook slide + fade di 2,8 detik pertama.
7. Sound effect sintesis orisinal (pop/ding/thump/whoosh dibuat dari
   gelombang, bukan sampel pihak lain) di awal tiap caption/judul.
8. Backsound di-ducking sidechain di bawah suara utama; loudnorm -14 LUFS.
9. Output H.264 CRF 19 + AAC, faststart; preview opsional 540×960 kecil
   untuk WhatsApp.

## Aturan kualitas

- Preview kecil selalu dibuat dan dikirim lebih dulu untuk dinilai; master
  menyusul. Jangan upload/publikasikan apa pun tanpa perintah Happy.
- QC sebelum serah: ffprobe (1080×1920, durasi = sumber/potongan, ada audio),
  contact sheet 3–4 frame (judul terbaca, caption tidak terpotong, karaoke
  berjalan, B-roll masuk), cek volume tidak bisu/clipping.
- Caption maksimal ±7 kata per baris agar terbaca di HP; pecah baris panjang
  sebelum render. Ejaan Bahasa Indonesia dicek bersih.
- B-roll hanya dari klip berlisensi/milik sendiri; label ilustrasi bila bukan
  dokumentasi asli. Jangan sisipkan B-roll yang menyesatkan isi.
- Backsound hanya dari file yang haknya jelas (milik sendiri/lisensi);
  jangan mengambil musik berhak cipta dari platform lain.
- Crop tengah bisa memotong subjek di tepi video horizontal — bila subjek
  penting di pinggir, beri tahu Happy dan tawarkan crop bergeser manual;
  script belum punya deteksi wajah/subjek.
- Satu video satu style per render; bila Happy ragu, render 2 style untuk
  dibandingkan (durasi pendek dulu) daripada berdebat.

## Batas jujur dibanding produk auto-motion berbayar

- Tidak ada perpustakaan template/cloud: 10 preset di sini buatan sendiri,
  hasilnya mirip mekanismenya, bukan tampilan persis produk berbayar.
- Tidak ada pencarian stok B-roll otomatis di dalam script; agent menyiapkan
  folder B-roll dari klip berlisensi yang sudah ada/dicari terpisah.
- Tidak ada speech-to-text bawaan; transkrip dibuat tool lain lalu dimasukkan.
- Tidak ada deteksi wajah/auto-reframe mengikuti subjek; crop selalu tengah.
- Font terbatas pada yang terpasang di VM (DejaVu Sans/Serif/Mono).
- Render lokal: video 17 detik ≈ 1–2 menit di VM ini (zoompan berat);
  video 60 detik bisa 5–7 menit. Bukan render cloud hitungan detik.
- SFX hasil sintesis sederhana (pop/ding/thump/whoosh), bukan pustaka SFX
  profesional; cukup untuk aksen beat, bukan sound design film.
- Kelebihannya: gratis tanpa kuota/watermark, jalan offline di workspace,
  preset bisa ditambah/diubah kapan pun atas permintaan Happy.

## Bukti uji pertama (25 Des 2026)

Sampel klip lisensi Pexels anak anjing naik ayam jantan (1080×1920, 16,98 dtk)
di `~/workspace/proactivity/auto-motion-skill-2026-12-25/`:
- `demo-energi-kuning.mp4` — master 1080×1920 30 fps, 16,98 dtk, judul hook,
  4 caption karaoke, 2 sisipan B-roll, SFX pop; preview WA 540×960 1,5 MB.
- `demo-emas-premium-6dtk.mp4` — preset emas + caption SRT + backsound
  ducking, 6,00 dtk, audio terverifikasi (mean -21,7 dB, max -1,5 dB).
- Contact sheet + frame emas terverifikasi visual: teks terbaca, karaoke
  berjalan, bingkai rapi. Tidak ada yang diupload.
