"""
UTF-8→EBCDIC変換のテスト
"""

import pytest
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import UnmappableCharacterError


class TestUtf8ToEbcdic:
    """UTF-8→EBCDIC変換のテストクラス"""
    
    def test_single_byte_only(self):
        """1バイト文字のみの変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # ASCIIスペース(0x20)はEBCDICでは0x40
        utf8_string = " "
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 結果を確認
        assert isinstance(result, bytes)
        assert len(result) > 0
    
    def test_double_byte_only(self):
        """2バイト文字のみの変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 日本語文字を変換
        utf8_string = "あ"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 結果を確認(シフトイン + 2バイト + シフトアウト = 4バイト)
        assert isinstance(result, bytes)
        assert len(result) == 4
        assert result[0] == 0x0e  # シフトイン
        assert result[3] == 0x0f  # シフトアウト
    
    def test_mixed_single_and_double_byte(self):
        """1バイト文字と2バイト文字の混在テスト"""
        converter = EbcdicUtf8Converter()
        
        # 混在文字列を変換
        utf8_string = " あ "
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 結果を確認
        assert isinstance(result, bytes)
        assert len(result) > 0
        # シフトコードが含まれることを確認
        assert 0x0e in result  # シフトイン
        assert 0x0f in result  # シフトアウト
    
    def test_consecutive_double_byte(self):
        """連続する2バイト文字のテスト"""
        converter = EbcdicUtf8Converter()
        
        # 連続する2バイト文字を変換
        utf8_string = "あい"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 結果を確認(シフトイン + 4バイト + シフトアウト = 6バイト)
        assert isinstance(result, bytes)
        assert len(result) == 6
        assert result[0] == 0x0e  # シフトイン
        assert result[5] == 0x0f  # シフトアウト
        # シフトコードは1組のみ(冗長なペアがない)
        assert result.count(0x0e) == 1
        assert result.count(0x0f) == 1
    
    def test_empty_string(self):
        """空文字列のテスト"""
        converter = EbcdicUtf8Converter()
        
        utf8_string = ""
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 空のバイト列が返される
        assert result == b""
    
    def test_unmappable_char_strict_mode(self):
        """変換不可能文字のstrictモードテスト"""
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 絵文字は変換不可能
        utf8_string = "😀"
        
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.utf8_to_ebcdic(utf8_string)
        
        # エラー情報を確認
        assert exc_info.value.char == "😀"
        assert exc_info.value.direction == "utf8_to_ebcdic"
    
    def test_unmappable_char_ignore_mode(self):
        """変換不可能文字のignoreモードテスト"""
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 絵文字を含む文字列
        utf8_string = "Hello😀World"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 絵文字がスキップされて変換される
        assert isinstance(result, bytes)
        assert len(result) > 0
    
    def test_unmappable_char_replace_mode(self):
        """変換不可能文字のreplaceモードテスト"""
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 絵文字を含む文字列
        utf8_string = "Hello😀World"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 絵文字が置換文字に置き換えられて変換される
        assert isinstance(result, bytes)
        assert len(result) > 0
    
    def test_roundtrip_single_byte(self):
        """1バイト文字のラウンドトリップテスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト文字のみの文字列
        original = " ABC"
        ebcdic = converter.utf8_to_ebcdic(original)
        result = converter.ebcdic_to_utf8(ebcdic)
        
        # 元の文字列と一致することを確認
        assert result == original
    
    def test_roundtrip_double_byte(self):
        """2バイト文字のラウンドトリップテスト"""
        converter = EbcdicUtf8Converter()
        
        # 2バイト文字のみの文字列
        original = "あいう"
        ebcdic = converter.utf8_to_ebcdic(original)
        result = converter.ebcdic_to_utf8(ebcdic)
        
        # 元の文字列と一致することを確認
        assert result == original
    
    def test_roundtrip_mixed(self):
        """混在文字列のラウンドトリップテスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト文字と2バイト文字の混在
        original = "Hello あいう World"
        ebcdic = converter.utf8_to_ebcdic(original)
        result = converter.ebcdic_to_utf8(ebcdic)
        
        # 元の文字列と一致することを確認
        assert result == original
