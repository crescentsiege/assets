"""Build a starter body through the established command-line entry point."""
import sys

from tailor import build


if __name__=="__main__":
    build(sys.argv[1])
