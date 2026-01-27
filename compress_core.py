import logging
import os
from datetime import datetime
from typing import Optional, List, Tuple
import zipfile
from concurrent.futures import ThreadPoolExecutor

LOG = logging.getLogger(__name__)


def sanitize_path(p: str) -> str:
    """Normalize a user-supplied path: strip surrounding quotes, expand vars, and normalize."""
    if not p:
        return p
    p = p.strip()
    if (p.startswith('"') and p.endswith('"')) or (p.startswith("'") and p.endswith("'")):
        p = p[1:-1].strip()
    p = os.path.expanduser(os.path.expandvars(p))
    return os.path.normpath(p)


def find_first_dicom(root_folder: str) -> Optional[str]:
    for dirpath, dirnames, filenames in os.walk(root_folder):
        for d in dirnames:
            if "dicom" in d.lower():
                return os.path.join(dirpath, d)
    return None


def create_zip_fast(source_path: str, output_zip_path: str, compress: bool = True):
    """
    Fast zip creation using zipfile directly.
    If compress=False, uses ZIP_STORED (no compression) for maximum speed.
    If compress=True, uses ZIP_DEFLATED with compression level 1 (fastest compression).
    """
    compression = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED

    # compresslevel parameter available in Python 3.7+
    try:
        with zipfile.ZipFile(output_zip_path, 'w', compression, compresslevel=1 if compress else None) as zipf:
            _add_files_to_zip(zipf, source_path)
    except TypeError:
        # Fallback for older Python versions (no compresslevel parameter)
        with zipfile.ZipFile(output_zip_path, 'w', compression) as zipf:
            _add_files_to_zip(zipf, source_path)

    LOG.info("Created zip: %s (compression: %s)", output_zip_path, "enabled" if compress else "disabled")


def _add_files_to_zip(zipf: zipfile.ZipFile, source_path: str):
    if os.path.isfile(source_path):
        zipf.write(source_path, os.path.basename(source_path))
    else:
        # Walk directory and add files
        for root, dirs, files in os.walk(source_path):
            for file in files:
                file_path = os.path.join(root, file)
                # Calculate relative path for archive
                arcname = os.path.relpath(file_path, source_path)
                zipf.write(file_path, arcname)


def build_zip_tasks(root_folder: str, output_dir: str) -> Tuple[List[Tuple[str, str, str]], str]:
    dicom_path = find_first_dicom(root_folder)

    if dicom_path:
        LOG.info("Found DICOM folder at: %s", dicom_path)
    else:
        LOG.warning("No DICOM folder found under %s - searching recursively", root_folder)

    # Extract original folder name from root_folder path
    original_folder_name = os.path.basename(os.path.normpath(root_folder))
    if not original_folder_name:
        # If root_folder ends with a separator, get the parent folder name
        original_folder_name = os.path.basename(os.path.dirname(os.path.normpath(root_folder)))
    if not original_folder_name:
        original_folder_name = "archive"  # Fallback name

    # Create both zips in parallel for faster processing
    all_zip_name = f"{original_folder_name}_ALL.zip"
    all_zip_path = os.path.join(output_dir, all_zip_name)
    tasks = []

    # Task 1: Create ALL zip
    tasks.append(("ALL", root_folder, all_zip_path))

    # Task 2: Create DICOM zip if found
    if dicom_path:
        dicom_zip_name = f"{original_folder_name}_DICOM.zip"
        dicom_zip_path = os.path.join(output_dir, dicom_zip_name)
        tasks.append(("DICOM", dicom_path, dicom_zip_path))
    else:
        LOG.warning("No DICOM folder found under %s - DICOM.zip will not be created", root_folder)
        LOG.warning("Searched for folders containing 'dicom' (case-insensitive) in: %s", root_folder)

    return tasks, original_folder_name


def create_zip_outputs(root_folder: str, output_dir: str, use_compression: Optional[bool] = None) -> List[str]:
    # ensure output_dir exists
    os.makedirs(output_dir, exist_ok=True)

    # Use fast compression (no compression for speed - DICOM files are often already compressed)
    # Set to True if you want compression (slower but smaller files)
    if use_compression is None:
        use_compression = os.environ.get("USE_ZIP_COMPRESSION", "false").lower() in ("true", "1", "yes")

    tasks, _ = build_zip_tasks(root_folder, output_dir)

    # Execute compression tasks in parallel
    if len(tasks) > 1:
        # Use threading for parallel compression
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(create_zip_fast, source, zip_path, use_compression)
                      for name, source, zip_path in tasks]
            # Wait for all tasks to complete
            for future in futures:
                future.result()
    else:
        # Single task, no need for threading
        create_zip_fast(tasks[0][1], tasks[0][2], use_compression)

    LOG.info("All zip files created successfully")
    return [zip_path for _, _, zip_path in tasks]
