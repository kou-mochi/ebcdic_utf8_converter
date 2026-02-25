"""
DoubleByteConverterのユニットテスト
"""

import pytest
from ebcdic_utf8_converter.double_byte_converter import DoubleByteConverter
from ebcdic_utf8_converter.exceptions import UnmappableCharacterError, TableLoadError


class TestDoubleByteConverterInit:
    """DoubleByteConverterの初期化テスト"""
    
    def test_init_with_valid_table(self):
        """有効な変換テーブルで初期化できる"""
        converter = DoubleByteConverter("Cp930-UTF8.csv")
        
        # マッピングが構築されていることを確認
        assert len(converter.ebcdic_to_utf8_map) > 0
        assert len(converter.utf8_to_ebcdic_map) > 0
    
    def test_init_with_nonexistent_table(self):
        """存在しないテーブルファイルでTableLoadError例外が発生する"""
        with pytest.raises(TableLoadError) as exc_info:
            DoubleByteConverter("nonexistent.csv")
        
        assert "見つかりません" in str(exc_info.value)


class TestDoubleByteConverterEbcdicToUtf8:
    """EBCDIC→UTF-8変換のテスト"""
    
    @pytest.fixture
    def converter(self):
        """テスト用のConverterインスタンス"""
        return DoubleByteConverter("Cp930-UTF8.csv")
    
    def test_convert_valid_character(self, converter):
        """有効な2バイト文字を変換できる"""
        # CSVファイルから実際のマッピングを確認
        # 例: 行67(0x43), 列インデックス1(0x41) = '。'
        ebcdic_bytes = bytes([0x43, 0x41])
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == '。'
    
    def test_convert_hiragana(self, converter):
        """ひらがなを変換できる"""
        # 行68(0x44), 列インデックス65(0x81) = 'あ'
        ebcdic_bytes = bytes([0x44, 0x81])
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == 'あ'
    
    def test_convert_kanji(self, converter):
        """漢字を変換できる"""
        # 行69(0x45), 列インデックス1(0x41) = '一'
        ebcdic_bytes = bytes([0x45, 0x41])
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == '一'
    
    def test_convert_unmappable_character(self, converter):
        """変換不可能な文字でUnmappableCharacterError例外が発生する"""
        # 存在しないマッピング
        ebcdic_bytes = bytes([0xFF, 0xFF])
        
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.ebcdic_to_utf8(ebcdic_bytes)
        
        assert exc_info.value.direction == "ebcdic_to_utf8"


class TestDoubleByteConverterUtf8ToEbcdic:
    """UTF-8→EBCDIC変換のテスト"""
    
    @pytest.fixture
    def converter(self):
        """テスト用のConverterインスタンス"""
        return DoubleByteConverter("Cp930-UTF8.csv")
    
    def test_convert_valid_character(self, converter):
        """有効なUTF-8文字を変換できる"""
        result = converter.utf8_to_ebcdic('。')
        assert result == bytes([0x43, 0x41])
    
    def test_convert_hiragana(self, converter):
        """ひらがなを変換できる"""
        result = converter.utf8_to_ebcdic('あ')
        assert result == bytes([0x44, 0x81])
    
    def test_convert_kanji(self, converter):
        """漢字を変換できる"""
        result = converter.utf8_to_ebcdic('一')
        assert result == bytes([0x45, 0x41])
    
    def test_convert_unmappable_character(self, converter):
        """変換不可能な文字でUnmappableCharacterError例外が発生する"""
        # 絵文字は変換テーブルに存在しない
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.utf8_to_ebcdic('😀')
        
        assert exc_info.value.direction == "utf8_to_ebcdic"


class TestDoubleByteConverterRoundTrip:
    """ラウンドトリップ変換のテスト"""
    
    @pytest.fixture
    def converter(self):
        """テスト用のConverterインスタンス"""
        return DoubleByteConverter("Cp930-UTF8.csv")
    
    def test_ebcdic_to_utf8_to_ebcdic(self, converter):
        """EBCDIC→UTF-8→EBCDICのラウンドトリップ"""
        original_bytes = bytes([0x43, 0x41])  # '。'
        utf8_char = converter.ebcdic_to_utf8(original_bytes)
        result_bytes = converter.utf8_to_ebcdic(utf8_char)
        assert result_bytes == original_bytes
    
    def test_utf8_to_ebcdic_to_utf8(self, converter):
        """UTF-8→EBCDIC→UTF-8のラウンドトリップ"""
        original_char = 'あ'
        ebcdic_bytes = converter.utf8_to_ebcdic(original_char)
        result_char = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result_char == original_char
