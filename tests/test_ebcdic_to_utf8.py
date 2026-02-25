"""
EbcdicUtf8Converterクラスのebcdic_to_utf8()メソッドのテスト

タスク6.2の検証: EBCDIC→UTF-8変換メソッドの実装
"""

import pytest
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import (
    UnmappableCharacterError,
    InvalidShiftCodeError,
    InvalidSegmentError
)


class TestEbcdicToUtf8Basic:
    """基本的なEBCDIC→UTF-8変換テスト"""
    
    def test_single_byte_only_conversion(self):
        """1バイト文字のみの変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # スペース(0x04)の変換
        ebcdic_bytes = bytes([0x04])
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == " "
    
    def test_double_byte_only_conversion(self):
        """2バイト文字のみの変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # シフトイン + 2バイト文字 + シフトアウト
        # 例: 0x0e 0x42 0x41 0x0f (「あ」など、実際のマッピングに依存)
        # まず、実際にマッピングされている2バイト文字を取得
        if converter.double_byte_converter.ebcdic_to_utf8_map:
            # 最初のマッピングを使用
            ebcdic_2byte, utf8_char = next(iter(converter.double_byte_converter.ebcdic_to_utf8_map.items()))
            
            # シフトコード付きのEBCDICバイト列を構築
            ebcdic_bytes = bytes([0x0e]) + ebcdic_2byte + bytes([0x0f])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == utf8_char
    
    def test_mixed_single_and_double_byte_conversion(self):
        """1バイト文字と2バイト文字の混在変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト文字 + 2バイト文字 + 1バイト文字
        # スペース + シフトイン + 2バイト文字 + シフトアウト + スペース
        if converter.double_byte_converter.ebcdic_to_utf8_map:
            ebcdic_2byte, utf8_char = next(iter(converter.double_byte_converter.ebcdic_to_utf8_map.items()))
            
            ebcdic_bytes = bytes([0x04, 0x0e]) + ebcdic_2byte + bytes([0x0f, 0x04])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == " " + utf8_char + " "
    
    def test_empty_input(self):
        """空のバイト列の変換テスト"""
        converter = EbcdicUtf8Converter()
        
        ebcdic_bytes = b""
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == ""


class TestEbcdicToUtf8ErrorHandling:
    """エラーハンドリングのテスト"""
    
    def test_strict_mode_with_unmappable_character(self):
        """strictモードで変換不可能な文字を含む場合のテスト"""
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 変換テーブルに存在しないバイト値を使用
        # 0xFFは通常マッピングされていない可能性が高い
        ebcdic_bytes = bytes([0xFF])
        
        # マッピングが存在しない場合のみテスト
        if 0xFF not in converter.single_byte_converter.ebcdic_to_utf8_map:
            with pytest.raises(UnmappableCharacterError) as exc_info:
                converter.ebcdic_to_utf8(ebcdic_bytes)
            
            assert exc_info.value.direction == "ebcdic_to_utf8"
    
    def test_ignore_mode_with_unmappable_character(self):
        """ignoreモードで変換不可能な文字を含む場合のテスト"""
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
        # スペース(0x04) + 0xFF + スペース(0x04)
        ebcdic_bytes = bytes([0x04, 0xFF, 0x04])
        
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        # 0xFFがマッピングされていない場合、スキップされる
        if 0xFF not in converter.single_byte_converter.ebcdic_to_utf8_map:
            assert result == "  "  # 2つのスペース
        else:
            # マッピングされている場合は3文字
            assert len(result) == 3
    
    def test_replace_mode_with_unmappable_character(self):
        """replaceモードで変換不可能な文字を含む場合のテスト"""
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
        ebcdic_bytes = bytes([0x04, 0xFF, 0x04])
        
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        # 0xFFがマッピングされていない場合、"?"に置換される
        if 0xFF not in converter.single_byte_converter.ebcdic_to_utf8_map:
            assert result == " ? "
        else:
            # マッピングされている場合は通常の変換
            assert len(result) == 3


class TestEbcdicToUtf8ShiftCodeHandling:
    """シフトコード処理のテスト"""
    
    def test_invalid_shift_code_pairing(self):
        """シフトコードが対応していない場合のテスト"""
        converter = EbcdicUtf8Converter()
        
        # シフトインのみ(シフトアウトなし)
        ebcdic_bytes = bytes([0x0e, 0x42, 0x41])
        
        with pytest.raises(InvalidShiftCodeError):
            converter.ebcdic_to_utf8(ebcdic_bytes)
    
    def test_odd_byte_count_in_double_byte_segment(self):
        """2バイト文字セグメントのバイト数が奇数の場合のテスト"""
        converter = EbcdicUtf8Converter()
        
        # シフトイン + 奇数バイト + シフトアウト
        ebcdic_bytes = bytes([0x0e, 0x42, 0x0f])
        
        with pytest.raises(InvalidSegmentError):
            converter.ebcdic_to_utf8(ebcdic_bytes)
    
    def test_consecutive_double_byte_characters(self):
        """連続する2バイト文字の変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 2つの2バイト文字を取得
        if len(converter.double_byte_converter.ebcdic_to_utf8_map) >= 2:
            items = list(converter.double_byte_converter.ebcdic_to_utf8_map.items())[:2]
            ebcdic_2byte_1, utf8_char_1 = items[0]
            ebcdic_2byte_2, utf8_char_2 = items[1]
            
            # シフトイン + 2バイト文字1 + 2バイト文字2 + シフトアウト
            ebcdic_bytes = bytes([0x0e]) + ebcdic_2byte_1 + ebcdic_2byte_2 + bytes([0x0f])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == utf8_char_1 + utf8_char_2


class TestEbcdicToUtf8Integration:
    """統合テスト"""
    
    def test_complex_mixed_content(self):
        """複雑な混在コンテンツの変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 複数のセグメントを含む複雑なデータ
        # 1バイト + 2バイト + 1バイト + 2バイト
        if len(converter.double_byte_converter.ebcdic_to_utf8_map) >= 2:
            items = list(converter.double_byte_converter.ebcdic_to_utf8_map.items())[:2]
            ebcdic_2byte_1, utf8_char_1 = items[0]
            ebcdic_2byte_2, utf8_char_2 = items[1]
            
            ebcdic_bytes = (
                bytes([0x04]) +  # スペース
                bytes([0x0e]) + ebcdic_2byte_1 + bytes([0x0f]) +  # 2バイト文字1
                bytes([0x04]) +  # スペース
                bytes([0x0e]) + ebcdic_2byte_2 + bytes([0x0f])   # 2バイト文字2
            )
            
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            expected = " " + utf8_char_1 + " " + utf8_char_2
            assert result == expected
