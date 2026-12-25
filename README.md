<div align="center">

# Stanford BiRAT Compression

**A desktop app that finds and zips DICOM studies**

<img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white">
<img alt="Qt" src="https://img.shields.io/badge/Qt-41CD52?style=flat-square&logo=qt&logoColor=white">

[MIT License](LICENSE) · [Portfolio](https://eunchan.dev)

<img src="top_logo.png" alt="BiRAT logo" width="140">

</div>

## Overview

A local desktop tool for archiving imaging studies. Choose one or more files or folders and an output directory, and it creates ZIP archives of the DICOM data.

## Highlights

- **Batch jobs:** queue several files or folders, then run them all or only the ones you select.
- **Run now or later:** jobs run in the background or on a schedule, with live status and logs.
- **Fast:** archives are built in parallel, with an optional multithreaded 7-Zip backend.
- **Optional FTP upload** with TLS and transfer compression.

## How it works

For each `root_folder`, the app:

1. Finds the first folder with `dicom` in its name, searching recursively. Capitals do not matter.
2. Creates `{folder name}_ALL.zip` with the entire `root_folder`.
3. Creates `{folder name}_DICOM.zip` with only the DICOM folder. If you selected the DICOM folder itself, you get only the first archive.

Your original files are never moved or changed.

The interface is built with PySide6, and a `QThread` worker keeps it responsive. Each path goes to `compress_core.create_zip_outputs(...)`, which builds the ZIPs with `zipfile` and a small thread pool. APScheduler's `BackgroundScheduler` handles scheduled runs.

## Tech stack

Python · PySide6 (Qt) · APScheduler · zipfile · 7-Zip (optional)

## Getting started

You need Python 3.9 or newer.

```bash
git clone https://github.com/danielh325/BiRAT-Compression.git
cd BiRAT-Compression
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python desktop_app.py
```

Use **Add file** or **Add Folder** to choose what to archive. **Add Path** is only for typing a path by hand. If you select items in the list, only those are processed. Otherwise, everything in the list is.

### Settings

Set these as environment variables. All are optional.

| ZIP setting | Values | Purpose |
|---|---|---|
| `ZIP_SPEED_PROFILE` | `fast`, `balanced`, `smallest` | Speed against size. Default `balanced` |
| `USE_ZIP_COMPRESSION` | `true`, `false` | Turn compression on or off |
| `ZIP_COMPRESSION_METHOD` | `lzma`, `deflate`, `bzip2` | Compression method |
| `ZIP_COMPRESS_LEVEL` | `9` | The app always uses level 9 |
| `ZIP_SMART_STORE` | `true`, `false` | Store already-compressed file types without recompressing |
| `ZIP_BACKEND` | `auto`, `zipfile`, `7zip` | `auto` uses 7-Zip for deflate level 9 when available |
| `ZIP_7ZIP_BIN` | path | Location of the 7-Zip binary |
| `ZIP_7ZIP_THREADS` | number | 7-Zip thread count |
| `ZIP_DICOM_COMPRESSION_METHOD` | `lzma`, `deflate`, `bzip2` | Method for DICOM ZIPs. Default `lzma` |
| `ZIP_DICOM_SMART_STORE` | `true`, `false` | Smart store for DICOM ZIPs. Default `false` |
| `ZIP_DICOM_FORCE_COMPRESS_EXTENSIONS` | `.dcm,.ima` | Always compress these, even with smart store on |

For the fastest level-9 compression, install 7-Zip (`7zz` or `7z`) and set `ZIP_BACKEND=7zip` and `ZIP_COMPRESSION_METHOD=deflate`.

| FTP setting | Values | Purpose |
|---|---|---|
| `FTP_UPLOAD_ENABLED` | `true`, `false` | Upload archives when done |
| `FTP_HOST`, `FTP_PORT` | host, `21` | Server |
| `FTP_USER`, `FTP_PASS` | text | Sign-in |
| `FTP_REMOTE_DIR` | path | Destination folder |
| `FTP_USE_TLS` | `true`, `false` | Encrypt the connection |
| `FTP_MODE_Z` | `true`, `false` | Try FTP transfer compression |
| `FTP_TIMEOUT` | `30` | Timeout in seconds |

## Project structure

```
desktop_app.py       the PySide6 interface and job scheduling
compress_core.py     finding, zipping and uploading
desktop_app.spec     PyInstaller build file
requirements.txt     dependencies
```

## Limitations

- Only the first DICOM folder in each path gets its own archive.
- The app does not de-identify data. Remove patient information before you share an archive, and turn on `FTP_USE_TLS` for uploads.

---

<div align="center">

**Eunchan (Daniel) Hwang** · BME + CS at Duke

[Portfolio](https://eunchan.dev) · [GitHub](https://github.com/danielh325) · [LinkedIn](https://www.linkedin.com/in/eunchan-hwang) · [Google Scholar](https://scholar.google.com/citations?user=YrZVmdQAAAAJ) · [Email](mailto:eunchan.hwang@duke.edu)

</div>
