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

If you want a minimal install for the desktop app only, these are the core packages:

```bash
pip install PySide6 APScheduler
```

## Run
From the project folder:
```bash
python desktop_app.py
```

## How It Works
The GUI is built with PySide6 and uses a `QThread` worker to run compression without blocking the UI. Each selected path is passed to `compress_core.create_zip_outputs(...)`, which builds tasks for `_ALL.zip` and optional `_DICOM.zip`, then uses `zipfile` (with optional DEFLATE compression) and a small thread pool to create ZIPs in parallel. Scheduled runs are handled by APScheduler’s `BackgroundScheduler`, and the UI updates job state and logs as tasks progress.
