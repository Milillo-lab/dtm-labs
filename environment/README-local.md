# Running the labs on your own computer

CIVE 5397/7397 Digital Terrain Modelling · Spring 2027

The labs run in Google Colab, in a web browser, with a free Google account. This guide is for working
without Colab: on your own laptop, with no Google account, or offline. It installs the same tools the
notebooks use, once, in about fifteen minutes. No programming experience is needed. Every command below
is typed exactly as shown and followed by the Return key (Enter on Windows).

Without a laptop, any computer with a web browser and a Google account runs the labs in Colab, including
a computer in a UH library or college lab. In class, you can work in pairs on one laptop. Ask the
instructor if you need help finding a computer.

## 1. Install Miniforge (once)

Miniforge installs Python and the conda package manager from the conda-forge community repository.

- Open https://conda-forge.org/download/ and download the installer for your system (Windows, macOS with
  Apple silicon, macOS with Intel, or Linux).
- Windows: run the downloaded `.exe` and accept the defaults. Then open **Miniforge Prompt** from the
  Start menu. Every command below is typed there.
- macOS and Linux: open Terminal and run the downloaded file, for example
  `bash ~/Downloads/Miniforge3-MacOSX-arm64.sh`. Answer `yes` to the licence and to the question about
  initializing conda, then close Terminal and open it again. Every command below is typed there.

## 2. Create the course environment (once)

Download `environment.yml` from the Lab 0 page on Canvas into your Downloads folder. Then type:

```
cd Downloads
conda env create -f environment.yml
```

The second command downloads the packages and takes about five minutes. It ends with a line that mentions
`conda activate cive5397`.

## 3. Open a lab (every time)

1. Download the lab's notebook (for example `lab0-environment-check.ipynb`) and its data file (for example
   `lab0-data.zip`) from Canvas into one folder, and unzip the data file there. The folder then holds the
   notebook, a file `dtmlab_utils.py` and a folder `data`.
2. Type, replacing the folder name with yours:

```
conda activate cive5397
cd Downloads/lab0
jupyter lab
```

3. A browser window opens. Double-click the notebook in the list on the left, and run the cells from the
   top, as in Colab. The first cell finds the data in the folder and needs no internet connection.
4. To hand in, choose File, then Download, and upload the `.ipynb` file to Canvas.

## When something goes wrong

- `conda: command not found` or `'conda' is not recognized`: on Windows, use Miniforge Prompt, not the
  ordinary command prompt; on macOS and Linux, close Terminal and open it again.
- `EnvironmentNameNotFound: cive5397`: step 2 did not finish. Run it again and read its last lines.
- `CHECK A: look again` about data files: the data zip was not unzipped next to the notebook, or a file
  is damaged. Unzip it again in the notebook's folder.
- Anything else: copy the last red line of the error into an email to the instructor, or bring it to
  office hours.
