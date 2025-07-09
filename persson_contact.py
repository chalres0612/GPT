#!/usr/bin/env python3
import math
import csv
import argparse


def read_psd(fileobj):
    q = []
    psd = []
    for row in csv.reader(fileobj):
        if not row or row[0].startswith('#'):
            continue
        try:
            q_val = float(row[0])
            c_val = float(row[1])
        except (IndexError, ValueError):
            continue
        q.append(q_val)
        psd.append(c_val)
    return q, psd


def trapz(x, y):
    total = 0.0
    for i in range(1, len(x)):
        total += 0.5 * (x[i] - x[i - 1]) * (y[i] + y[i - 1])
    return total


def rms_slope(q, psd):
    integrand = []
    for qi, ci in zip(q, psd):
        integrand.append(qi ** 3 * ci * 2 * math.pi)
    integral = trapz(q, integrand)
    return math.sqrt(integral)


def relative_contact_area(pressure, E_star, slope):
    if slope == 0 or E_star == 0:
        return 0.0
    sigma = E_star * slope / math.sqrt(2.0)
    z = pressure / (math.sqrt(2.0) * sigma)
    return math.erf(z)


def main():
    parser = argparse.ArgumentParser(description="Simulate contact mechanics using Persson's theory")
    parser.add_argument('psd', help='Path to PSD CSV file (columns: wavenumber, PSD)')
    parser.add_argument('--pressure', type=float, default=1.0, help='Nominal pressure')
    parser.add_argument('--Estar', type=float, default=1.0e9, help='Composite modulus E*')
    args = parser.parse_args()

    with open(args.psd) as f:
        q, Cq = read_psd(f)

    slope = rms_slope(q, Cq)
    area_ratio = relative_contact_area(args.pressure, args.Estar, slope)

    print(f"RMS slope: {slope:.6e}")
    print(f"Relative contact area A/A0: {area_ratio:.6f}")


if __name__ == '__main__':
    main()
