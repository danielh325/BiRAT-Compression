import logging
import os
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from ftplib import FTP, FTP_TLS, all_errors
from typing import Optional, List, Tuple, Iterable, Set, Dict, Any

LOG = logging.getLogger(__name__)

SKIP_FILE_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}
SKIP_DIR_NAMES = {"__MACOSX"}
ALREADY_COMPRESSED_EXTENSIONS = {
    ".7z", ".avi", ".bz2", ".dcm", ".flac", ".gif", ".gz", ".heic", ".jpeg", ".jpg",
    ".m4a", ".mkv", ".mov", ".mp3", ".mp4", ".mpeg", ".mpg", ".png", ".rar", ".tgz",
    ".tif", ".tiff", ".webm", ".webp", ".wmv", ".xz", ".zip", ".zst", ".pdf",
}
SMALL_FILE_STORE_THRESHOLD_BYTES = 4096


def _parse_extension_set(raw: str) -> Set[str]:
    items: Set[str] = set()
    for token in raw.split(","):
        token = token.strip().lower()
        if not token:
            continue
        if not token.startswith("."):
            token = f".{token}"
        items.add(token)
    return items


def _is_subpath(path: str, parent: str) -> bool:
    try:
        return os.path.commonpath([os.path.realpath(path), os.path.realpath(parent)]) == os.path.realpath(parent)
    except ValueError:
        return False


def _env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).lower() in ("true", "1", "yes", "on")


def _resolve_zip_compression(use_compression: bool, method_name: str) -> int:
    if not use_compression:
        return zipfile.ZIP_STORED
    method = method_name.strip().lower()
    if method == "lzma":
        return zipfile.ZIP_LZMA
    if method == "bzip2":
        return zipfile.ZIP_BZIP2
    return zipfile.ZIP_DEFLATED


def _find_7zip_binary() -> Optional[str]:
    preferred = os.environ.get("ZIP_7ZIP_BIN")
    candidates = [preferred] if preferred else []
    candidates.extend(["7zz", "7z", "7za"])
    for candidate in candidates:
        if not candidate:
            continue
        path = shutil.which(candidate)
        if path:
            return path
    return None


def _resolve_7zip_threads() -> int:
    try:
        configured = int(os.environ.get("ZIP_7ZIP_THREADS", str(os.cpu_count() or 4)))
    except ValueError:
        configured = os.cpu_count() or 4
    return max(1, configured)


def _should_use_7zip_backend(compress: bool, compression_method: str, compresslevel: int) -> bool:
    backend = os.environ.get("ZIP_BACKEND", "auto").strip().lower()
    if backend == "zipfile":
        return False
    if not compress:
        return False
    if compression_method.strip().lower() not in ("deflate", "", "zip_deflate"):
        return False
    if backend == "7zip":
        return True
    return compresslevel >= 9


def _resolve_speed_profile() -> Dict[str, Any]:
    def _int_env(name: str, default: int) -> int:
        try:
            return int(os.environ.get(name, str(default)))
        except ValueError:
            return default

    profile = os.environ.get("ZIP_SPEED_PROFILE", "balanced").strip().lower()
    if profile == "fast":
        return {
            "name": "fast",
            "method": os.environ.get("ZIP_COMPRESSION_METHOD", "deflate"),
            "level": _int_env("ZIP_COMPRESS_LEVEL", 1),
            "smart_store": _env_bool("ZIP_SMART_STORE", True),
        }
    if profile == "smallest":
        return {
            "name": "smallest",
            "method": os.environ.get("ZIP_COMPRESSION_METHOD", "lzma"),
            "level": _int_env("ZIP_COMPRESS_LEVEL", 9),
            "smart_store": _env_bool("ZIP_SMART_STORE", False),
        }
    return {
        "name": "balanced",
        "method": os.environ.get("ZIP_COMPRESSION_METHOD", "deflate"),
        "level": _int_env("ZIP_COMPRESS_LEVEL", 6),
        "smart_store": _env_bool("ZIP_SMART_STORE", True),
    }


def _choose_file_compression(
    file_path: str,
    default_compression: int,
    smart_store: bool,
    force_compress_extensions: Optional[Set[str]] = None,
) -> int:
    if not smart_store:
        return default_compression

    ext = os.path.splitext(file_path)[1].lower()
    if force_compress_extensions and ext in force_compress_extensions:
        return default_compression

    if ext in ALREADY_COMPRESSED_EXTENSIONS:
        return zipfile.ZIP_STORED

    try:
        if os.path.getsize(file_path) <= SMALL_FILE_STORE_THRESHOLD_BYTES:
            return zipfile.ZIP_STORED
    except OSError:
        pass

    return default_compression


def _write_file_to_zip(
    zipf: zipfile.ZipFile,
    file_path: str,
    arcname: str,
    default_compression: int,
    compresslevel: int,
    smart_store: bool,
    force_compress_extensions: Optional[Set[str]] = None,
):
    file_compression = _choose_file_compression(
        file_path,
        default_compression,
        smart_store,
        force_compress_extensions,
    )
    try:
        zipf.write(
            file_path,
            arcname,
            compress_type=file_compression,
            compresslevel=compresslevel if file_compression != zipfile.ZIP_STORED else None,
        )
    except TypeError:
        zipf.write(file_path, arcname, compress_type=file_compression)


def _collect_files_for_zip(
    source_path: str,
    excluded_paths: Optional[Set[str]] = None,
) -> List[Tuple[str, str]]:
    excluded_paths = excluded_paths or set()
    files_to_add: List[Tuple[str, str]] = []

    if os.path.isfile(source_path):
        source_real = os.path.realpath(source_path)
        if os.path.basename(source_path) in SKIP_FILE_NAMES or source_real in excluded_paths:
            return files_to_add
        files_to_add.append((source_path, os.path.basename(source_path)))
        return files_to_add

    excluded_dirs = [p for p in excluded_paths if os.path.isdir(p)]
    for root, dirs, files in os.walk(source_path):
        root_real = os.path.realpath(root)
        if any(_is_subpath(root_real, ex_dir) for ex_dir in excluded_dirs):
            continue

        filtered_dirs = []
        for d in dirs:
            if d in SKIP_DIR_NAMES:
                continue
            dir_real = os.path.realpath(os.path.join(root, d))
            if any(_is_subpath(dir_real, ex_dir) for ex_dir in excluded_dirs):
                continue
            filtered_dirs.append(d)
        dirs[:] = filtered_dirs
        dirs.sort()
        files.sort()

        for file in files:
            if file in SKIP_FILE_NAMES:
                continue
            file_path = os.path.join(root, file)
            file_real = os.path.realpath(file_path)
            if file_real in excluded_paths:
                continue
            if any(_is_subpath(file_real, ex_dir) for ex_dir in excluded_dirs):
                continue
            arcname = os.path.relpath(file_path, source_path)
            files_to_add.append((file_path, arcname))

    return files_to_add


def _add_files_to_zip(
    zipf: zipfile.ZipFile,
    file_records: List[Tuple[str, str]],
    default_compression: int,
    compresslevel: int,
    smart_store: bool,
    force_compress_extensions: Optional[Set[str]] = None,
):
    for file_path, arcname in file_records:
        _write_file_to_zip(
            zipf,
            file_path,
            arcname,
            default_compression,
            compresslevel,
            smart_store,
            force_compress_extensions,
        )


def _create_zip_with_7zip(
    sevenzip_bin: str,
    source_path: str,
    output_zip_path: str,
    file_records: List[Tuple[str, str]],
    compresslevel: int,
) -> bool:
    if not file_records:
        with zipfile.ZipFile(output_zip_path, "w", zipfile.ZIP_STORED):
            return True

    if os.path.isfile(source_path):
        cwd = os.path.dirname(os.path.realpath(source_path)) or "."
        archive_list_entries = [os.path.basename(source_path)]
    else:
        cwd = os.path.realpath(source_path)
        archive_list_entries = [arcname for _, arcname in file_records]

    threads = _resolve_7zip_threads()
    output_abs = os.path.abspath(output_zip_path)
    if os.path.exists(output_abs):
        os.remove(output_abs)

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as list_file:
        for entry in archive_list_entries:
            list_file.write(entry)
            list_file.write("\n")
        list_path = list_file.name

    try:
        cmd = [
            sevenzip_bin,
            "a",
            "-tzip",
            "-mm=Deflate",
            f"-mx={max(0, min(9, compresslevel))}",
            f"-mmt={threads}",
            "-bd",
            "-y",
            output_abs,
            f"@{list_path}",
        ]
        result = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            LOG.warning("7-Zip failed (%s). Falling back to zipfile.", result.stdout.strip()[:800])
            return False
        return True
    finally:
        try:
            os.remove(list_path)
        except OSError:
            pass


def _upload_file_via_ftp(file_path: str):
    host = os.environ.get("FTP_HOST", "").strip()
    if not host:
        raise ValueError("FTP_UPLOAD_ENABLED=true requires FTP_HOST")

    port = int(os.environ.get("FTP_PORT", "21"))
    username = os.environ.get("FTP_USER", "anonymous")
    password = os.environ.get("FTP_PASS", "")
    remote_dir = os.environ.get("FTP_REMOTE_DIR", "").strip()
    use_tls = _env_bool("FTP_USE_TLS", False)
    try_mode_z = _env_bool("FTP_MODE_Z", True)
    timeout = int(os.environ.get("FTP_TIMEOUT", "30"))

    ftp_cls = FTP_TLS if use_tls else FTP
    ftp = ftp_cls()
    try:
        ftp.connect(host=host, port=port, timeout=timeout)
        ftp.login(user=username, passwd=password)

        if use_tls and isinstance(ftp, FTP_TLS):
            ftp.prot_p()

        if remote_dir:
            parts = [p for p in remote_dir.split("/") if p]
            for part in parts:
                try:
                    ftp.mkd(part)
                except all_errors:
                    pass
                ftp.cwd(part)

        if try_mode_z:
            try:
                ftp.sendcmd("MODE Z")
                LOG.info("FTP MODE Z enabled for transfer compression.")
            except all_errors as exc:
                LOG.warning("FTP server does not support MODE Z (%s). Uploading without transfer compression.", exc)

        with open(file_path, "rb") as fp:
            ftp.storbinary(f"STOR {os.path.basename(file_path)}", fp)
        LOG.info("Uploaded via FTP: %s", file_path)
    finally:
        try:
            ftp.quit()
        except Exception:
            try:
                ftp.close()
            except Exception:
                pass


def sanitize_path(p: str) -> str:
    """Normalize a user-supplied path: strip surrounding quotes, expand vars, and normalize."""
    if not p:
        return p
    p = p.strip()
    if (p.startswith('"') and p.endswith('"')) or (p.startswith("'") and p.endswith("'")):
        p = p[1:-1].strip()
    p = os.path.expanduser(os.path.expandvars(p))
    return os.path.normpath(p)


def _path_looks_like_dicom_folder(path: str) -> bool:
    return "dicom" in os.path.basename(os.path.normpath(path)).lower()


def find_first_dicom(root_folder: str) -> Optional[str]:
    if _path_looks_like_dicom_folder(root_folder):
        return root_folder
    for dirpath, dirnames, _ in os.walk(root_folder):
        for d in dirnames:
            if "dicom" in d.lower():
                return os.path.join(dirpath, d)
    return None


def create_zip_fast(
    source_path: str,
    output_zip_path: str,
    compress: bool = True,
    compresslevel: int = 9,
    compression_method: str = "lzma",
    exclude_paths: Optional[Iterable[str]] = None,
    smart_store: bool = True,
    force_compress_extensions: Optional[Set[str]] = None,
):
    compression = _resolve_zip_compression(compress, compression_method)
    level = max(0, min(9, compresslevel))
    excluded: Set[str] = {os.path.realpath(output_zip_path)}
    if exclude_paths:
        excluded.update(os.path.realpath(p) for p in exclude_paths)

    file_records = _collect_files_for_zip(source_path, excluded)

    if _should_use_7zip_backend(compress, compression_method, level):
        sevenzip_bin = _find_7zip_binary()
        if sevenzip_bin and _create_zip_with_7zip(sevenzip_bin, source_path, output_zip_path, file_records, level):
            LOG.info(
                "Created zip: %s (backend: 7zip, compression: %s, method: deflate, level: %s, threads: %s)",
                output_zip_path,
                "enabled" if compress else "disabled",
                level if compress else "n/a",
                _resolve_7zip_threads(),
            )
            return
        if not sevenzip_bin:
            LOG.info("7-Zip backend requested/auto-selected but no 7-Zip binary found; using zipfile backend.")

    try:
        with zipfile.ZipFile(
            output_zip_path,
            "w",
            compression,
            compresslevel=level if compress else None,
        ) as zipf:
            _add_files_to_zip(
                zipf,
                file_records,
                compression,
                level,
                smart_store,
                force_compress_extensions,
            )
    except TypeError:
        with zipfile.ZipFile(output_zip_path, "w", compression) as zipf:
            _add_files_to_zip(
                zipf,
                file_records,
                compression,
                level,
                smart_store,
                force_compress_extensions,
            )
    except (RuntimeError, NotImplementedError) as exc:
        LOG.warning("Compression method %s unavailable (%s). Falling back to DEFLATE.", compression_method, exc)
        with zipfile.ZipFile(output_zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=level if compress else None) as zipf:
            _add_files_to_zip(
                zipf,
                file_records,
                zipfile.ZIP_DEFLATED,
                level,
                smart_store,
                force_compress_extensions,
            )

    LOG.info(
        "Created zip: %s (backend: zipfile, compression: %s, method: %s, level: %s, smart_store: %s)",
        output_zip_path,
        "enabled" if compress else "disabled",
        compression_method if compress else "stored",
        level if compress else "n/a",
        smart_store,
    )


def build_zip_tasks(root_folder: str, output_dir: str) -> Tuple[List[Tuple[str, str, str]], str]:
    dicom_path = find_first_dicom(root_folder)
    root_real = os.path.realpath(root_folder)
    dicom_is_root = bool(dicom_path) and os.path.realpath(dicom_path) == root_real

    if dicom_path:
        LOG.info("Found DICOM folder at: %s", dicom_path)
    else:
        LOG.warning("No DICOM folder found under %s - searching recursively", root_folder)

    original_folder_name = os.path.basename(os.path.normpath(root_folder))
    if not original_folder_name:
        original_folder_name = os.path.basename(os.path.dirname(os.path.normpath(root_folder)))
    if not original_folder_name:
        original_folder_name = "archive"

    all_zip_name = f"{original_folder_name}_ALL.zip"
    all_zip_path = os.path.join(output_dir, all_zip_name)
    tasks: List[Tuple[str, str, str]] = [("ALL", root_folder, all_zip_path)]

    if dicom_path and not dicom_is_root:
        dicom_zip_name = f"{original_folder_name}_DICOM.zip"
        dicom_zip_path = os.path.join(output_dir, dicom_zip_name)
        tasks.append(("DICOM", dicom_path, dicom_zip_path))
    elif dicom_is_root:
        LOG.info("Selected root is already a DICOM folder; creating only ALL.zip with DICOM compression settings.")
    else:
        LOG.warning("No DICOM folder found under %s - DICOM.zip will not be created", root_folder)
        LOG.warning("Searched for folders containing 'dicom' (case-insensitive) in: %s", root_folder)

    return tasks, original_folder_name


def create_zip_outputs(root_folder: str, output_dir: str, use_compression: Optional[bool] = None) -> List[str]:
    os.makedirs(output_dir, exist_ok=True)

    if use_compression is None:
        use_compression = _env_bool("USE_ZIP_COMPRESSION", True)

    profile = _resolve_speed_profile()
    compression_method = profile["method"]
    compress_level = 9
    smart_store = profile["smart_store"]

    dicom_method = os.environ.get("ZIP_DICOM_COMPRESSION_METHOD", "lzma").strip().lower()
    dicom_smart_store = _env_bool("ZIP_DICOM_SMART_STORE", False)
    dicom_force_exts = _parse_extension_set(
        os.environ.get("ZIP_DICOM_FORCE_COMPRESS_EXTENSIONS", ".dcm,.ima")
    )

    LOG.info(
        "ZIP profile=%s method=%s level=%s smart_store=%s compression=%s",
        profile["name"],
        compression_method,
        compress_level,
        smart_store,
        use_compression,
    )

    tasks, _ = build_zip_tasks(root_folder, output_dir)
    root_is_dicom = _path_looks_like_dicom_folder(root_folder)
    output_real = os.path.realpath(output_dir)
    output_in_source = _is_subpath(output_real, root_folder)
    task_zip_paths = {zip_path for _, _, zip_path in tasks}

    if len(tasks) > 1:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = []
            for task_name, source, zip_path in tasks:
                excludes = set(task_zip_paths)
                if output_in_source and _is_subpath(output_real, source):
                    excludes.add(output_real)

                use_dicom_profile = task_name == "DICOM" or (task_name == "ALL" and root_is_dicom)
                task_method = dicom_method if use_dicom_profile else compression_method
                task_smart_store = dicom_smart_store if use_dicom_profile else smart_store
                task_force_exts = dicom_force_exts if use_dicom_profile else None

                futures.append(
                    executor.submit(
                        create_zip_fast,
                        source,
                        zip_path,
                        use_compression,
                        compress_level,
                        task_method,
                        excludes,
                        task_smart_store,
                        task_force_exts,
                    )
                )
            for future in futures:
                future.result()
    else:
        task_name, source, zip_path = tasks[0]
        excludes = set(task_zip_paths)
        if output_in_source and _is_subpath(output_real, source):
            excludes.add(output_real)

        use_dicom_profile = task_name == "DICOM" or (task_name == "ALL" and root_is_dicom)
        task_method = dicom_method if use_dicom_profile else compression_method
        task_smart_store = dicom_smart_store if use_dicom_profile else smart_store
        task_force_exts = dicom_force_exts if use_dicom_profile else None

        create_zip_fast(
            source,
            zip_path,
            use_compression,
            compress_level,
            task_method,
            excludes,
            task_smart_store,
            task_force_exts,
        )

    created_paths = [zip_path for _, _, zip_path in tasks]

    if _env_bool("FTP_UPLOAD_ENABLED", False):
        for path in created_paths:
            _upload_file_via_ftp(path)

    LOG.info("All zip files created successfully")
    return created_paths
