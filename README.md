# Stanford BiRAT Compression (Desktop)

## What It Does
This is a local desktop tool that lets you select one or more source files/folders, pick an output directory, and generate ZIP archives of DICOM data. 

## Task
- Finds the first folder named `DICOM` under a given `root_folder` (recursive)
- Copies that `DICOM` folder to `output_dir/{folder name}__DICOM_COPY/`
- Creates `{Folder name}__ALL.zip` containing the entire `root_folder`
- Creates `{Folder name}__DICOM.zip` containing only the found `DICOM` folder
- Jobs can run immediately in a background thread or be scheduled for later using APScheduler, with status updates shown.

**User can upload multiple files into the program. If the user chooses a file or folder, the program will decompress that file only. If no selection was made, the program will decompress all uploaded files. The button "Add Path" is only used for manual uploading. Please use "Add file" or "Add Folder" button for uploading files/folders.


## Install
1. Ensure Python 3.9+ is installed.
2. Create and activate a virtual environment (recommended for mac).
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run
From the project folder:
```bash
python desktop_app.py
```

## How It Works
The GUI is built with PySide6 and uses a `QThread` worker to run compression without blocking the UI. Each selected path is passed to `compress_core.create_zip_outputs(...)`, which builds tasks for `_ALL.zip` and optional `_DICOM.zip`, then uses `zipfile` (with optional DEFLATE compression) and a small thread pool to create ZIPs in parallel. Scheduled runs are handled by APScheduler’s `BackgroundScheduler`, and the UI updates job state and logs as tasks progress.

By default, ZIP compression uses a `balanced` speed profile (good size with faster runtime). You can override with:
- `ZIP_SPEED_PROFILE=fast|balanced|smallest`
- `USE_ZIP_COMPRESSION=true|false`
- Compression level is forced to `9` in app workflow.
- `ZIP_COMPRESSION_METHOD=lzma|deflate|bzip2`
- `ZIP_SMART_STORE=true|false` (when true, already-compressed file types are stored without recompression for speed)
- `ZIP_BACKEND=auto|zipfile|7zip` (`auto` uses 7-Zip for deflate level 9 when available)
- `ZIP_7ZIP_BIN=/path/to/7zz` (optional override to 7-Zip binary)
- `ZIP_7ZIP_THREADS=N` (controls 7-Zip multithread count)

For fastest level-9 ZIP compression, install 7-Zip (`7zz`/`7z`) and use:
- `ZIP_BACKEND=7zip`
- `ZIP_COMPRESSION_METHOD=deflate`
- `ZIP_COMPRESS_LEVEL=9`

Optional FTP upload with FTP transfer compression (MODE Z):
- `FTP_UPLOAD_ENABLED=true`
- `FTP_HOST=...`
- `FTP_PORT=21`
- `FTP_USER=...`
- `FTP_PASS=...`
- `FTP_REMOTE_DIR=/optional/path`
- `FTP_USE_TLS=true|false`
- `FTP_MODE_Z=true|false` (attempt FTP transfer compression)
- `FTP_TIMEOUT=30`

For smaller DICOM ZIPs specifically:
- `ZIP_DICOM_COMPRESSION_METHOD=lzma|deflate|bzip2` (default: `lzma`)
- `ZIP_DICOM_SMART_STORE=true|false` (default: `false`)
- `ZIP_DICOM_FORCE_COMPRESS_EXTENSIONS=.dcm,.ima` (default compresses these even when smart-store is on)
