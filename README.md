# dangdut-render

Pipeline render video album dangdut nostalgia di GitHub Actions.
Repo ini public supaya runner standar gratis. Konten hasil render hanya
hidup sebagai artifact dengan retensi 1 hari, lalu terhapus otomatis.
Arsip permanen tetap di Google Drive, bukan di repo ini.

## Cara render

Jalankan workflow **Render Video Album** lewat workflow_dispatch dengan
input:

- `job_id`: nama job, misalnya `video-012-mix`
- `package_url`: URL zip paket job yang bisa diunduh runner

Struktur zip paket job:

```text
video/playlist.json
video/audio/01.mp3 ... NN.mp3
scenes/scene-01.webp ... scene-NN.webp
scenes/coords-01-04.json dan seterusnya
```

Workflow akan menyiapkan layer hujan dari footage Pexels di
`assets/rain-source/`, merender loop scene unik, membuat spektrum dan
running text, merakit video 1080p, lalu mengupload hasilnya sebagai
artifact `video-{job_id}` dengan `retention-days: 1`.

## Isi repo

- `scripts/` pipeline render yang sama dengan skill dangdut_album_video
- `assets/exteriors/` background luar jendela
- `assets/rain-source/` footage hujan asli Pexels 36344044 dan 15161525,
  lisensi bebas Pexels
- `.github/workflows/render.yml` workflow render utama
- `.github/workflows/cleanup.yml` pengingat retensi dan pembersih folder
  job lama bila ada file job yang sempat ter-commit

## Aturan konten

- Jangan commit arsip lagu atau video final ke repo ini.
- File job yang terpaksa ter-commit di bawah `jobs/` dihapus setelah
  24 jam. Penghapusan commit tidak menghapus riwayat git, jadi jalur
  utama tetap artifact berretensi 1 hari.
