"""KRX ETF 기본정보 보기(12-08) - site_pages=krx-etf:395160,0182R0"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ondo.etf import krx


def main(codes):
    return krx.main(codes)
