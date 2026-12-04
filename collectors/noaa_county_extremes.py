"""Collect NOAA maximum and minimum temperature products independently of the mean file."""
import argparse

from noaa_county_climate import collect

PRODUCTS = ('tmaxcy', 'tmincy')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month, PRODUCTS)
