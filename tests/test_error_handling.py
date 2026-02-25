"""
エラーハンドリングのユニットテスト

タスク6.5の検証: strictモード、ignoreモード、replaceモードでのエラーハンドリング動作
要件: 1.6, 1.7, 1.8, 2.7, 2.8, 2.9, 5.2, 5.3, 5.4
"""

import pytest
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import UnmappableCharacterError


class TestStrictModeEbcdicToUtf8:
    """strictモードでのEBCDIC→UTF-8変換のエラーハンドリングテスト"""
    
    def test_unmappable_single_byte_raises_exception(self):
        """
        変換不可能な1バイト文字でUnmappableCharacterError例外が発生することを確認
        
        要件1.6, 5.2: strictモードで変換不可能なEBCDICバイトが含まれる場合、
        UnmappableCharacterError例外を発生させる
        """
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 変換テーブルに存在しないバイト値を探す
        unmappable_byte = None
        for byte_val in range(256):
            if byte_val not in converter.single_byte_converter.ebcdic_to_utf8_map:
                unmappable_byte = byte_val
                break
        
        # 変換不可能なバイトが見つかった場合のみテスト
        if unmappable_byte is not None:
            ebcdic_bytes = bytes([unmappable_byte])
            
            with pytest.raises(UnmappableCharacterError) as exc_info:
                converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # 例外の詳細を確認
            assert exc_info.value.direction == "ebcdic_to_utf8"
            assert exc_info.value.position == 0
    
    def test_unmappable_double_byte_raises_exception(self):
        """
        変換不可能な2バイト文字でUnmappableCharacterError例外が発生することを確認
        
        要件1.6, 5.2: strictモードで変換不可能なEBCDICバイトが含まれる場合、
        UnmappableCharacterError例外を発生させる
        """
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 変換テーブルに存在しない2バイト値を使用
        # 0xFFFF は通常マッピングされていない
        unmappable_2byte = bytes([0xFF, 0xFF])
        
        if unmappable_2byte not in converter.double_byte_converter.ebcdic_to_utf8_map:
            # シフトイン + 変換不可能な2バイト + シフトアウト
            ebcdic_bytes = bytes([0x0e]) + unmappable_2byte + bytes([0x0f])
            
            with pytest.raises(UnmappableCharacterError) as exc_info:
                converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # 例外の詳細を確認
            assert exc_info.value.direction == "ebcdic_to_utf8"


class TestIgnoreModeEbcdicToUtf8:
    """ignoreモードでのEBCDIC→UTF-8変換のエラーハンドリングテスト"""
    
    def test_unmappable_single_byte_skipped(self):
        """
        変換不可能な1バイト文字がスキップされることを確認
        
        要件1.7, 5.3: ignoreモードで変換不可能なEBCDICバイトが含まれる場合、
        該当バイトをスキップして変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 変換可能な文字(スペース: 0x04) + 変換不可能な文字 + 変換可能な文字
        unmappable_byte = None
        for byte_val in range(256):
            if byte_val not in converter.single_byte_converter.ebcdic_to_utf8_map:
                unmappable_byte = byte_val
                break
        
        if unmappable_byte is not None:
            ebcdic_bytes = bytes([0x04, unmappable_byte, 0x04])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # 変換不可能な文字がスキップされ、2つのスペースのみが残る
            assert result == "  "
    
    def test_unmappable_double_byte_skipped(self):
        """
        変換不可能な2バイト文字がスキップされることを確認
        
        要件1.7, 5.3: ignoreモードで変換不可能なEBCDICバイトが含まれる場合、
        該当バイトをスキップして変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 変換可能な2バイト文字を取得
        if converter.double_byte_converter.ebcdic_to_utf8_map:
            valid_2byte, valid_char = next(iter(converter.double_byte_converter.ebcdic_to_utf8_map.items()))
            
            # 変換不可能な2バイト値
            unmappable_2byte = bytes([0xFF, 0xFF])
            
            if unmappable_2byte not in converter.double_byte_converter.ebcdic_to_utf8_map:
                # 変換可能 + 変換不可能 + 変換可能
                ebcdic_bytes = (
                    bytes([0x0e]) + valid_2byte + unmappable_2byte + valid_2byte + bytes([0x0f])
                )
                result = converter.ebcdic_to_utf8(ebcdic_bytes)
                
                # 変換不可能な文字がスキップされ、2つの有効な文字のみが残る
                assert result == valid_char + valid_char
    
    def test_all_unmappable_returns_empty_string(self):
        """
        すべての文字が変換不可能な場合、空文字列が返されることを確認
        
        要件1.7, 5.3: ignoreモードで変換不可能なEBCDICバイトが含まれる場合、
        該当バイトをスキップして変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 変換不可能なバイトのみ
        unmappable_byte = None
        for byte_val in range(256):
            if byte_val not in converter.single_byte_converter.ebcdic_to_utf8_map:
                unmappable_byte = byte_val
                break
        
        if unmappable_byte is not None:
            ebcdic_bytes = bytes([unmappable_byte, unmappable_byte, unmappable_byte])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # すべてスキップされ、空文字列が返される
            assert result == ""


class TestReplaceModeEbcdicToUtf8:
    """replaceモードでのEBCDIC→UTF-8変換のエラーハンドリングテスト"""
    
    def test_unmappable_single_byte_replaced(self):
        """
        変換不可能な1バイト文字が置換文字に置き換えられることを確認
        
        要件1.8, 5.4: replaceモードで変換不可能なEBCDICバイトが含まれる場合、
        該当バイトを置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
        unmappable_byte = None
        for byte_val in range(256):
            if byte_val not in converter.single_byte_converter.ebcdic_to_utf8_map:
                unmappable_byte = byte_val
                break
        
        if unmappable_byte is not None:
            ebcdic_bytes = bytes([0x04, unmappable_byte, 0x04])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # 変換不可能な文字が"?"に置換される
            assert result == " ? "
    
    def test_unmappable_double_byte_replaced(self):
        """
        変換不可能な2バイト文字が置換文字に置き換えられることを確認
        
        要件1.8, 5.4: replaceモードで変換不可能なEBCDICバイトが含まれる場合、
        該当バイトを置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換可能な2バイト文字を取得
        if converter.double_byte_converter.ebcdic_to_utf8_map:
            valid_2byte, valid_char = next(iter(converter.double_byte_converter.ebcdic_to_utf8_map.items()))
            
            # 変換不可能な2バイト値
            unmappable_2byte = bytes([0xFF, 0xFF])
            
            if unmappable_2byte not in converter.double_byte_converter.ebcdic_to_utf8_map:
                # 変換可能 + 変換不可能 + 変換可能
                ebcdic_bytes = (
                    bytes([0x0e]) + valid_2byte + unmappable_2byte + valid_2byte + bytes([0x0f])
                )
                result = converter.ebcdic_to_utf8(ebcdic_bytes)
                
                # 変換不可能な文字が"?"に置換される
                assert result == valid_char + "?" + valid_char
    
    def test_multiple_unmappable_all_replaced(self):
        """
        複数の変換不可能な文字がすべて置換文字に置き換えられることを確認
        
        要件1.8, 5.4: replaceモードで変換不可能なEBCDICバイトが含まれる場合、
        該当バイトを置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換不可能なバイトのみ
        unmappable_byte = None
        for byte_val in range(256):
            if byte_val not in converter.single_byte_converter.ebcdic_to_utf8_map:
                unmappable_byte = byte_val
                break
        
        if unmappable_byte is not None:
            ebcdic_bytes = bytes([unmappable_byte, unmappable_byte, unmappable_byte])
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # すべて"?"に置換される
            assert result == "???"


class TestStrictModeUtf8ToEbcdic:
    """strictモードでのUTF-8→EBCDIC変換のエラーハンドリングテスト"""
    
    def test_unmappable_character_raises_exception(self):
        """
        変換不可能なUTF-8文字でUnmappableCharacterError例外が発生することを確認
        
        要件2.7, 5.2: strictモードで変換不可能なUTF-8文字が含まれる場合、
        UnmappableCharacterError例外を発生させる
        """
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 絵文字は変換不可能
        utf8_string = "😀"
        
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.utf8_to_ebcdic(utf8_string)
        
        # 例外の詳細を確認
        assert exc_info.value.char == "😀"
        assert exc_info.value.direction == "utf8_to_ebcdic"
        assert exc_info.value.position == 0
    
    def test_unmappable_in_middle_raises_exception(self):
        """
        文字列の途中に変換不可能な文字がある場合、例外が発生することを確認
        
        要件2.7, 5.2: strictモードで変換不可能なUTF-8文字が含まれる場合、
        UnmappableCharacterError例外を発生させる
        """
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
        utf8_string = "Hello😀World"
        
        with pytest.raises(UnmappableCharacterError) as exc_info:
            converter.utf8_to_ebcdic(utf8_string)
        
        # 例外の詳細を確認
        assert exc_info.value.char == "😀"
        assert exc_info.value.direction == "utf8_to_ebcdic"
        assert exc_info.value.position == 5  # "Hello"の後


class TestIgnoreModeUtf8ToEbcdic:
    """ignoreモードでのUTF-8→EBCDIC変換のエラーハンドリングテスト"""
    
    def test_unmappable_character_skipped(self):
        """
        変換不可能なUTF-8文字がスキップされることを確認
        
        要件2.8, 5.3: ignoreモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字をスキップして変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
        utf8_string = "Hello😀World"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 変換不可能な文字がスキップされる
        expected = converter.utf8_to_ebcdic("HelloWorld")
        assert result == expected
    
    def test_multiple_unmappable_all_skipped(self):
        """
        複数の変換不可能な文字がすべてスキップされることを確認
        
        要件2.8, 5.3: ignoreモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字をスキップして変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 複数の変換不可能な文字
        utf8_string = "😀😁😂"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # すべてスキップされ、空のバイト列が返される
        assert result == b""
    
    def test_unmappable_between_double_byte_chars(self):
        """
        2バイト文字の間に変換不可能な文字がある場合、正しくスキップされることを確認
        
        要件2.8, 5.3: ignoreモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字をスキップして変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 2バイト文字 + 変換不可能な文字 + 2バイト文字
        utf8_string = "あ😀い"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 変換不可能な文字がスキップされる
        expected = converter.utf8_to_ebcdic("あい")
        assert result == expected


class TestReplaceModeUtf8ToEbcdic:
    """replaceモードでのUTF-8→EBCDIC変換のエラーハンドリングテスト"""
    
    def test_unmappable_character_replaced(self):
        """
        変換不可能なUTF-8文字が置換文字に置き換えられることを確認
        
        要件2.9, 5.4: replaceモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字を置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
        utf8_string = "Hello😀World"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 変換不可能な文字が置換文字に置き換えられる
        expected = converter.utf8_to_ebcdic("Hello?World")
        assert result == expected
    
    def test_multiple_unmappable_all_replaced(self):
        """
        複数の変換不可能な文字がすべて置換文字に置き換えられることを確認
        
        要件2.9, 5.4: replaceモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字を置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 複数の変換不可能な文字
        utf8_string = "😀😁😂"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # すべて置換文字に置き換えられる
        expected = converter.utf8_to_ebcdic("???")
        assert result == expected
    
    def test_unmappable_between_double_byte_chars(self):
        """
        2バイト文字の間に変換不可能な文字がある場合、正しく置換されることを確認
        
        要件2.9, 5.4: replaceモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字を置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 2バイト文字 + 変換不可能な文字 + 2バイト文字
        utf8_string = "あ😀い"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 変換不可能な文字が置換文字に置き換えられる
        expected = converter.utf8_to_ebcdic("あ?い")
        assert result == expected
    
    def test_unmappable_at_start(self):
        """
        文字列の先頭に変換不可能な文字がある場合、正しく置換されることを確認
        
        要件2.9, 5.4: replaceモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字を置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換不可能な文字 + 変換可能な文字
        utf8_string = "😀Hello"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 変換不可能な文字が置換文字に置き換えられる
        expected = converter.utf8_to_ebcdic("?Hello")
        assert result == expected
    
    def test_unmappable_at_end(self):
        """
        文字列の末尾に変換不可能な文字がある場合、正しく置換されることを確認
        
        要件2.9, 5.4: replaceモードで変換不可能なUTF-8文字が含まれる場合、
        該当文字を置換文字に置き換えて変換を継続する
        """
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換可能な文字 + 変換不可能な文字
        utf8_string = "Hello😀"
        result = converter.utf8_to_ebcdic(utf8_string)
        
        # 変換不可能な文字が置換文字に置き換えられる
        expected = converter.utf8_to_ebcdic("Hello?")
        assert result == expected


class TestErrorHandlerConsistency:
    """エラーハンドラーの一貫性テスト"""
    
    def test_error_handler_applied_consistently_ebcdic_to_utf8(self):
        """
        EBCDIC→UTF-8変換でエラーハンドラーが一貫して適用されることを確認
        
        要件5.2, 5.3, 5.4: エラーハンドラーモードに従って一貫した動作をする
        """
        # 変換不可能なバイトを探す
        converter_test = EbcdicUtf8Converter()
        unmappable_byte = None
        for byte_val in range(256):
            if byte_val not in converter_test.single_byte_converter.ebcdic_to_utf8_map:
                unmappable_byte = byte_val
                break
        
        if unmappable_byte is not None:
            ebcdic_bytes = bytes([0x04, unmappable_byte, 0x04])
            
            # strictモード: 例外が発生
            converter_strict = EbcdicUtf8Converter(error_handler="strict")
            with pytest.raises(UnmappableCharacterError):
                converter_strict.ebcdic_to_utf8(ebcdic_bytes)
            
            # ignoreモード: スキップ
            converter_ignore = EbcdicUtf8Converter(error_handler="ignore")
            result_ignore = converter_ignore.ebcdic_to_utf8(ebcdic_bytes)
            assert result_ignore == "  "
            
            # replaceモード: 置換
            converter_replace = EbcdicUtf8Converter(error_handler="replace")
            result_replace = converter_replace.ebcdic_to_utf8(ebcdic_bytes)
            assert result_replace == " ? "
    
    def test_error_handler_applied_consistently_utf8_to_ebcdic(self):
        """
        UTF-8→EBCDIC変換でエラーハンドラーが一貫して適用されることを確認
        
        要件5.2, 5.3, 5.4: エラーハンドラーモードに従って一貫した動作をする
        """
        utf8_string = "Hello😀World"
        
        # strictモード: 例外が発生
        converter_strict = EbcdicUtf8Converter(error_handler="strict")
        with pytest.raises(UnmappableCharacterError):
            converter_strict.utf8_to_ebcdic(utf8_string)
        
        # ignoreモード: スキップ
        converter_ignore = EbcdicUtf8Converter(error_handler="ignore")
        result_ignore = converter_ignore.utf8_to_ebcdic(utf8_string)
        expected_ignore = converter_ignore.utf8_to_ebcdic("HelloWorld")
        assert result_ignore == expected_ignore
        
        # replaceモード: 置換
        converter_replace = EbcdicUtf8Converter(error_handler="replace")
        result_replace = converter_replace.utf8_to_ebcdic(utf8_string)
        expected_replace = converter_replace.utf8_to_ebcdic("Hello?World")
        assert result_replace == expected_replace
