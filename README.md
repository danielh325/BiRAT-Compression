# DICOM Compression + Scheduling MVP

Minimal Flask app to schedule a one-off job that:

- Finds the first folder named `DICOM` under a given `root_folder` (recursive)
- Copies that `DICOM` folder to `output_dir/YYYYMMDD_HHMMSS__DICOM_COPY/`
- Creates `YYYYMMDD_HHMMSS__ALL.zip` containing the entire `root_folder`
- Creates `YYYYMMDD_HHMMSS__DICOM.zip` containing only the found `DICOM` folder

Scheduling uses Africa/Addis_Ababa timezone for both user input and job run times.

Files added:

- app.py
- templates/index.html
- requirements.txt
- README.md

Run locally

1. Create a venv and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\\Scripts\\activate on Windows
pip install -r requirements.txt
```

2. Start the server:

```bash
python app.py
```

3. Open http://localhost:5000 in your browser. Fill the form using `root_folder`, `output_dir`, and run time in `YYYY-MM-DD HH:MM` (Africa/Addis_Ababa).

Notes

- Jobs are stored in memory; restarting the server clears scheduled jobs.
- The MVP takes the first `DICOM` folder found and operates on it.
# Stanford BiRAT Compression (Desktop)

## What It Does
This is a local desktop tool that lets you select one or more source files/folders, pick an output directory, and generate ZIP archives of your data. For each selected source, it creates an `_ALL.zip` of the full contents and, if a DICOM-named subfolder is found, an additional `_DICOM.zip`. Jobs can run immediately in a background thread or be scheduled for later using APScheduler, with status updates shown in the UI.

## Install
1. Ensure Python 3.9+ is installed.
2. Create and activate a virtual environment (recommended).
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

## How It Works (Technical)
The GUI is built with PySide6 and uses a `QThread` worker to run compression without blocking the UI. Each selected path is passed to `compress_core.create_zip_outputs(...)`, which builds tasks for `_ALL.zip` and optional `_DICOM.zip`, then uses `zipfile` (with optional DEFLATE compression) and a small thread pool to create ZIPs in parallel. Scheduled runs are handled by APScheduler’s `BackgroundScheduler`, and the UI updates job state and logs as tasks progress.
