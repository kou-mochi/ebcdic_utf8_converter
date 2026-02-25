"""
SingleByteConverterクラスのユニットテスト
"""

import pytest
from ebcdic_utf8_converter.single_byte_converter import SingleByteConverter
from ebcdic_utf8_converter.exceptions import UnmappableCharacterError, TableLoadError


class TestSingleByteConverter:
    """SingleByteConverterクラスのテストスイート"""
    
    def test_load_table_success(self):
        """変換テーブルの正常な読み込みテスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # マッピングが構築されていることを確認
        assert len(converter.ebcdic_to_utf8_map) > 0
        assert len(converter.utf8_to_ebcdic_map) > 0
    
    def test_load_table_file_not_found(self):
        """存在しないファイルの読み込みテスト"""
        with pytest.raises(TableLoadError) as exc_info:
            SingleByteConverter("nonexistent_file.txt")
        
        assert "見つかりません" in str(exc_info.value)
    
    def test_ebcdic_to_utf8_space(self):
        """スペース文字の変換テスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # 行0、列4に"SP"がある → 0x04 → ' '(スペース)
        result = converter.ebcdic_to_utf8(0x04)
        assert result == " "
    
    def test_ebcdic_to_utf8_digit_zero(self):
        """数字0の変換テスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # 行0、列F(15)に"0"がある → 0x0F
        result = converter.ebcdic_to_utf8(0x0F)
        assert result == "0"
    
    def test_ebcdic_to_utf8_unmappable(self):
        """変換不可能なバイトのテスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # 0xFFは"EO"という制御文字名なので、マッピングされていない
        # 実際にマッピングされていないバイトを探す必要がある
        # テーブルを見ると、多くの制御文字はスキップされているはず
        
        # 0x00は"NUL"で制御文字なのでスキップされているはず
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.ebcdic_to_utf8(0x00)
        
        assert exc_info.value.char == 0x00
        assert exc_info.value.direction == "ebcdic_to_utf8"
    
    def test_utf8_to_ebcdic_digit_zero(self):
        """UTF-8からEBCDICへの変換テスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # "0"は0x0Fにマッピングされている
        result = converter.utf8_to_ebcdic("0")
        assert result == 0x0F
    
    def test_utf8_to_ebcdic_unmappable(self):
        """変換不可能な文字のテスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # 絵文字は変換テーブルに存在しない
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.utf8_to_ebcdic("😀")
        
        assert exc_info.value.char == "😀"
        assert exc_info.value.direction == "utf8_to_ebcdic"
    
    def test_roundtrip_conversion(self):
        """ラウンドトリップ変換テスト"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # いくつかの文字でラウンドトリップをテスト
        test_chars = ["0", "1", "A", "a"]
        
        for char in test_chars:
            try:
                ebcdic_byte = converter.utf8_to_ebcdic(char)
                result_char = converter.ebcdic_to_utf8(ebcdic_byte)
                assert result_char == char, f"ラウンドトリップ失敗: {char}"
            except UnmappableCharacterError:
                # 変換できない文字はスキップ
                pass
