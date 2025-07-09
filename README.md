# GPT

This repository demonstrates a simple implementation of Persson's contact mechanics theory.

## Usage

1. Prepare a PSD file with two columns: wavenumber and PSD. An example is provided in `sample_psd.csv`.
2. Run the simulation script:

```bash
python3 persson_contact.py sample_psd.csv --pressure 1e5 --Estar 2e11
```

The script outputs the RMS slope derived from the PSD and the relative contact area predicted by Persson theory.
