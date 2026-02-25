"""
EBCDIC-UTF8変換ライブラリ

このライブラリは、IBMメインフレームとのデータ交換を目的とした、
EBCDIC(CCSID 930)とUTF-8の相互変換機能を提供します。

基本的な使用例:
    >>> from ebcdic_utf8_converter import EbcdicUtf8Converter
    >>> converter = EbcdicUtf8Converter()
    >>> utf8_text = converter.ebcdic_to_utf8(ebcdic_bytes)
    >>> ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
"""

from ebcdic_utf8_converter.exceptions import (
    ConversionError,
    UnmappableCharacterError,
    InvalidShiftCodeError,
    InvalidSegmentError,
    TableLoadError,
)
from ebcdic_utf8_converter.single_byte_converter import SingleByteConverter
from ebcdic_utf8_converter.double_byte_converter import DoubleByteConverter
from ebcdic_utf8_converter.converter import EbcdicUtf8Converter

# パブリックAPIのエクスポート
__all__ = [
    "ConversionError",
    "UnmappableCharacterError",
    "InvalidShiftCodeError",
    "InvalidSegmentError",
    "TableLoadError",
    "SingleByteConverter",
    "DoubleByteConverter",
    "EbcdicUtf8Converter",
]

__version__ = "0.1.0"
