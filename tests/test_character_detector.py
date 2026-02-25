"""
CharacterDetectorクラスのユニットテスト
"""

import pytest
from ebcdic_utf8_converter.character_detector import CharacterDetector
from ebcdic_utf8_converter.single_byte_converter import SingleByteConverter
from ebcdic_utf8_converter.double_byte_converter import DoubleByteConverter


class TestCharacterDetectorSingleByte:
    """1バイト文字判定のテスト"""
    
    @pytest.fixture
    def single_byte_table(self):
        """1バイト文字変換テーブルを取得"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        return converter.utf8_to_ebcdic_map
    
    def test_is_single_byte_char_digit(self, single_byte_table):
        """数字が1バイト文字として判定される"""
        assert CharacterDetector.is_single_byte_char("0", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char("5", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char("9", single_byte_table) is True
    
    def test_is_single_byte_char_alphabet(self, single_byte_table):
        """アルファベットが1バイト文字として判定される"""
        assert CharacterDetector.is_single_byte_char("A", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char("Z", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char("a", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char("z", single_byte_table) is True
    
    def test_is_single_byte_char_space(self, single_byte_table):
        """スペースが1バイト文字として判定される"""
        assert CharacterDetector.is_single_byte_char(" ", single_byte_table) is True
    
    def test_is_single_byte_char_special_chars(self, single_byte_table):
        """特殊文字が1バイト文字として判定される"""
        # Cp290テーブルに存在する特殊文字をテスト
        assert CharacterDetector.is_single_byte_char(".", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char(",", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char("(", single_byte_table) is True
        assert CharacterDetector.is_single_byte_char(")", single_byte_table) is True
    
    def test_is_single_byte_char_japanese_not_in_table(self, single_byte_table):
        """日本語文字が1バイト文字として判定されない"""
        assert CharacterDetector.is_single_byte_char("あ", single_byte_table) is False
        assert CharacterDetector.is_single_byte_char("漢", single_byte_table) is False
        assert CharacterDetector.is_single_byte_char("。", single_byte_table) is False


class TestCharacterDetectorDoubleByte:
    """2バイト文字判定のテスト"""
    
    @pytest.fixture
    def double_byte_table(self):
        """2バイト文字変換テーブルを取得"""
        converter = DoubleByteConverter("Cp930-UTF8.csv")
        return converter.utf8_to_ebcdic_map
    
    def test_is_double_byte_char_hiragana(self, double_byte_table):
        """ひらがなが2バイト文字として判定される"""
        assert CharacterDetector.is_double_byte_char("あ", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("い", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("ん", double_byte_table) is True
    
    def test_is_double_byte_char_katakana(self, double_byte_table):
        """カタカナが2バイト文字として判定される"""
        assert CharacterDetector.is_double_byte_char("ア", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("イ", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("ン", double_byte_table) is True
    
    def test_is_double_byte_char_kanji(self, double_byte_table):
        """漢字が2バイト文字として判定される"""
        assert CharacterDetector.is_double_byte_char("一", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("二", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("漢", double_byte_table) is True
    
    def test_is_double_byte_char_japanese_punctuation(self, double_byte_table):
        """日本語句読点が2バイト文字として判定される"""
        assert CharacterDetector.is_double_byte_char("。", double_byte_table) is True
        assert CharacterDetector.is_double_byte_char("、", double_byte_table) is True
    
    def test_is_double_byte_char_ascii_not_in_table(self, double_byte_table):
        """ASCII文字が2バイト文字として判定されない"""
        assert CharacterDetector.is_double_byte_char("A", double_byte_table) is False
        assert CharacterDetector.is_double_byte_char("0", double_byte_table) is False
        assert CharacterDetector.is_double_byte_char(" ", double_byte_table) is False


class TestCharacterDetectorUnmappable:
    """変換不可能文字の判定テスト"""
    
    @pytest.fixture
    def single_byte_table(self):
        """1バイト文字変換テーブルを取得"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        return converter.utf8_to_ebcdic_map
    
    @pytest.fixture
    def double_byte_table(self):
        """2バイト文字変換テーブルを取得"""
        converter = DoubleByteConverter("Cp930-UTF8.csv")
        return converter.utf8_to_ebcdic_map
    
    def test_unmappable_emoji(self, single_byte_table, double_byte_table):
        """絵文字が両方のテーブルで判定されない"""
        emoji = "😀"
        assert CharacterDetector.is_single_byte_char(emoji, single_byte_table) is False
        assert CharacterDetector.is_double_byte_char(emoji, double_byte_table) is False
    
    def test_unmappable_special_unicode(self, single_byte_table, double_byte_table):
        """特殊なUnicode文字が両方のテーブルで判定されない"""
        # アラビア文字(変換テーブルに存在しない文字)
        assert CharacterDetector.is_single_byte_char("ا", single_byte_table) is False
        assert CharacterDetector.is_double_byte_char("ا", double_byte_table) is False
        
        # タイ文字(変換テーブルに存在しない文字)
        assert CharacterDetector.is_single_byte_char("ก", single_byte_table) is False
        assert CharacterDetector.is_double_byte_char("ก", double_byte_table) is False
    
    def test_unmappable_combining_characters(self, single_byte_table, double_byte_table):
        """結合文字が両方のテーブルで判定されない"""
        # 結合文字(アクセント記号など)
        combining_char = "\u0301"  # 結合アキュートアクセント
        assert CharacterDetector.is_single_byte_char(combining_char, single_byte_table) is False
        assert CharacterDetector.is_double_byte_char(combining_char, double_byte_table) is False


class TestCharacterDetectorEdgeCases:
    """エッジケースのテスト"""
    
    @pytest.fixture
    def single_byte_table(self):
        """1バイト文字変換テーブルを取得"""
        converter = SingleByteConverter("Cp290-utf8.txt")
        return converter.utf8_to_ebcdic_map
    
    @pytest.fixture
    def double_byte_table(self):
        """2バイト文字変換テーブルを取得"""
        converter = DoubleByteConverter("Cp930-UTF8.csv")
        return converter.utf8_to_ebcdic_map
    
    def test_empty_string(self, single_byte_table, double_byte_table):
        """空文字列が両方のテーブルで判定されない"""
        assert CharacterDetector.is_single_byte_char("", single_byte_table) is False
        assert CharacterDetector.is_double_byte_char("", double_byte_table) is False
    
    def test_multi_character_string(self, single_byte_table, double_byte_table):
        """複数文字の文字列が両方のテーブルで判定されない"""
        # 複数文字の文字列は単一文字として扱われないため、Falseになる
        assert CharacterDetector.is_single_byte_char("AB", single_byte_table) is False
        assert CharacterDetector.is_double_byte_char("あい", double_byte_table) is False
