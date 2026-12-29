<div align="center">

# Stanford BiRAT Compression

**A Mac and Windows app that makes preclinical PET/CT studies much smaller and gives every file back exactly**

[Eunchan Hwang](https://eunchan.dev)

<a href="https://github.com/danielh325/BiRAT-Compression/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/danielh325/BiRAT-Compression?style=flat-square&color=8c1515"></a>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/preview-dark.png">
  <img src="docs/preview.png" alt="The BiRAT Compress window with five example studies: two finished and checked, one compressing, one waiting and one ready" width="85%">
</picture>

<sub>The app with example studies. The two finished rows show sizes measured on a real study.</sub>

### Download

**[Windows](https://github.com/danielh325/BiRAT-Compression/releases/latest/download/BiRAT-Compress-Windows.zip)** · **[Mac, Apple silicon](https://github.com/danielh325/BiRAT-Compression/releases/latest/download/BiRAT-Compress-Mac-Apple-Silicon.zip)** · **[Mac, Intel](https://github.com/danielh325/BiRAT-Compression/releases/latest/download/BiRAT-Compress-Mac-Intel.zip)**

<sub>Free. Needs macOS 15 or newer, or 64-bit Windows.</sub>

</div>

**In short:** drop a study folder on the window and press **Compress**. You get one small `.birat` file. The app then rebuilds every file from it and compares each one with the original. Your original files are never changed.

**Built with** Python · PySide6 (Qt) · NumPy · SciPy · imagecodecs · pydicom

## Highlights

- **Smaller:** one whole 12.64 GB study became 4.64 GB.
- **Exact:** a study is marked "Checked" only after every file was rebuilt and matched the original.
- **Safe:** nothing is overwritten or deleted, and a stopped job leaves nothing behind.
- **Now or later:** queue several studies and set a start time.
- **Ordinary ZIP too,** for when the other person does not have the app.

## Results

| What was compressed | Files | Before | After | |
|---|---:|---:|---:|---:|
| A whole study, with the raw scanner data | 1,084 | 12.64 GB | 4.64 GB | **2.7× smaller** |
| The same study without one raw data file and two images | 1,081 | 8.54 GB | 1.51 GB | **5.7× smaller** |

Every file came back identical in both. Both rows are one study from one scanner, a Sofie GNEXT, so expect other studies to differ.

## How it works

A scanner saves the same scan many times: in other units, cut into smaller pieces, or turned to another angle. An ordinary ZIP stores every copy. BiRAT Compress looks for files that were made from each other and stores the rule instead.

```mermaid
flowchart LR
    A[Study folder] --> B{Made from<br>another file?}
    B -- yes --> C[Store the rule<br>and any differences]
    B -- no --> D[Pack the data<br>for its file type]
    C --> E[(One .birat file)]
    D --> E
    E --> F[Rebuild<br>every file]
    F --> G{Same as the<br>original?}
    G -- yes --> H[Checked]
    G -- no --> I[Job fails,<br>no archive kept]
```

## Getting started

1. Download the app for your computer above and unzip all of it.
2. Open **BiRAT Compress**. The first start needs one extra step, because the app is not signed with a paid certificate:
   - **Windows:** press **More info**, then **Run anyway**.
   - **Mac:** open System Settings, then Privacy & Security, and press **Open Anyway**.
3. Drop study folders on the window, or press **Add study**.
4. Choose where to save, then press **Compress**. **Later…** sets a start time; the app has to stay open until then.
5. To get a study back, press **Restore** and choose its `.birat` file.

| Choice | What you get |
|---|---|
| **Smallest size (.birat)** | One file that only this app can open. |
| **Ordinary ZIP** | Opens anywhere. DICOM images are shrunk without changing a pixel, unless you choose otherwise in **Options**. |

## Limitations

- The best results need a Sofie GNEXT study. Other data still comes back exactly, but may shrink less.
- A smaller scan cut out of a larger one is only recognized when both are in the folder you add.
- The app does not de-identify data. Remove patient information before you share an archive.
- The Windows app has only been tested on a small study so far. Keep your originals until you have restored an archive on your own computer.

## License

The version 2 apps are free to download and use. Their source code is not public.

The [first version](https://github.com/danielh325/BiRAT-Compression/tree/f7e74955da648eac0facc9e95fa58d262844bf3e), a simpler app that finds DICOM studies and zips them, is open source under the [MIT License](LICENSE).

The apps include [Qt for Python](https://doc.qt.io/qtforpython-6/) under the LGPLv3, and NumPy, SciPy, imagecodecs and pydicom under their own open-source licenses.

---

<div align="center">

Questions or bugs? [Open an issue](https://github.com/danielh325/BiRAT-Compression/issues). If this helped you, a star helps others find it.

**[Eunchan Hwang](https://eunchan.dev)** · BME + CS at Duke<br>
[GitHub](https://github.com/danielh325) · [LinkedIn](https://www.linkedin.com/in/eunchan-hwang) · [Google Scholar](https://scholar.google.com/citations?user=YrZVmdQAAAAJ) · [Email](mailto:eunchan.hwang@duke.edu)

</div>
