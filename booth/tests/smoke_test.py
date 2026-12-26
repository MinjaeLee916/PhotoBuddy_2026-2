"""Compatibility entry point; runs real HTTP contract suite in explicit mock mode."""
import unittest
from test_api import ApiTests
__all__ = ["ApiTests"]  # collected by unittest.main below
if __name__=='__main__':unittest.main()
