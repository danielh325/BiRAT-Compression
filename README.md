<div align="center">

# Stanford BiRAT Compression

**A desktop app that finds and zips DICOM imaging studies**

[Eunchan Hwang](https://eunchan.dev)

<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-6A1B9A?style=flat-square"></a>

<img src="docs/preview.png" alt="The BiRAT Compression window with three example folders ready to archive" width="85%">

<sub>The app with example folders</sub>

</div>

**In short:** choose files or folders and an output directory, and the app creates ZIP archives of the DICOM data, now or on a schedule. Your original files are never moved or changed.

**Built with** Python · PySide6 (Qt) · APScheduler · 7-Zip (optional)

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

A background worker does the zipping, so the window stays responsive.

## Getting started

You need Python 3.9 or newer.

```bash
git clone https://github.com/danielh325/BiRAT-Compression.git
cd BiRAT-Compression
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python desktop_app.py
```

Use **Add Files** or **Add Folder** to choose what to archive. **Add Path** is only for typing a path by hand. If you select items in the list, only those are processed. Otherwise, everything in the list is.

<details>
<summary><b>Settings</b></summary>

<br>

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

</details>

## Project structure

```
desktop_app.py       the interface and job scheduling
compress_core.py     finding, zipping and uploading
desktop_app.spec     PyInstaller build file
requirements.txt     dependencies
```

## Limitations

- Only the first DICOM folder in each path gets its own archive.
- The app does not de-identify data. Remove patient information before you share an archive, and turn on `FTP_USE_TLS` for uploads.

## License

[MIT](LICENSE).

---

<div align="center">

Questions or bugs? [Open an issue](https://github.com/danielh325/BiRAT-Compression/issues). If this helped you, a star helps others find it.

**[Eunchan Hwang](https://eunchan.dev)** · BME + CS at Duke<br>
[GitHub](https://github.com/danielh325) · [LinkedIn](https://www.linkedin.com/in/eunchan-hwang) · [Google Scholar](https://scholar.google.com/citations?user=YrZVmdQAAAAJ) · [Email](mailto:eunchan.hwang@duke.edu)

</div>
