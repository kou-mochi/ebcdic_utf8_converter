"""
エラーハンドリングのプロパティベーステスト

タスク8.2の検証: strictモード、ignoreモード、replaceモードでのエラーハンドリング動作
要件: 1.6, 1.7, 1.8, 2.7, 2.8, 2.9, 5.2, 5.3, 5.4, 5.6
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import (
    UnmappableCharacterError,
    InvalidShiftCodeError,
    InvalidSegmentError,
    TableLoadError
)


# テスト用のEbcdicUtf8Converterインスタンスを作成
@pytest.fixture(scope="module")
def converter_strict():
    """strictモードのEbcdicUtf8Converterインスタンス"""
    return EbcdicUtf8Converter(error_handler="strict")


@pytest.fixture(scope="module")
def converter_ignore():
    """ignoreモードのEbcdicUtf8Converterインスタンス"""
    return EbcdicUtf8Converter(error_handler="ignore")


@pytest.fixture(scope="module")
def converter_replace():
    """replaceモードのEbcdicUtf8Converterインスタンス"""
    return EbcdicUtf8Converter(error_handler="replace")


def unmappable_utf8_chars():
    """
    変換不可能なUTF-8文字を生成する戦略
    
    Returns:
        変換不可能なUTF-8文字を生成するHypothesis戦略
    """
    # 絵文字や特殊文字など、EBCDICに変換できない文字
    # 注: 変換テーブルに存在しない文字のみを使用
    unmappable_chars = [
        "😀", "😁", "😂", "🎉", "🎊", "🎈",  # 絵文字
        "£", "¥", "©", "®", "™",  # 特殊記号（€は変換可能なので除外）
        "①", "②", "③", "④", "⑤",  # 丸数字
        "㈲", "㈹", "㊤", "㊥",  # 囲み文字
        "♠", "♣", "♥", "♦",  # トランプ記号
        "☀", "☁", "☂", "☃",  # その他記号
    ]
    return st.sampled_from(unmappable_chars)


def valid_utf8_chars(converter: EbcdicUtf8Converter):
    """
    変換可能なUTF-8文字を生成する戦略
    
    Args:
        converter: EbcdicUtf8Converterインスタンス
        
    Returns:
        変換可能なUTF-8文字を生成するHypothesis戦略
    """
    # シフトコードを除外した1バイト文字
    single_byte_chars = [
        char for char, ebcdic_byte in converter.single_byte_converter.utf8_to_ebcdic_map.items()
        if ebcdic_byte not in (0x0e, 0x0f)
    ]
    double_byte_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())
    
    all_valid_chars = single_byte_chars + double_byte_chars
    
    if not all_valid_chars:
        return st.just(" ")
    
    return st.sampled_from(all_valid_chars)


def unmappable_ebcdic_bytes(converter: EbcdicUtf8Converter):
    """
    変換不可能なEBCDICバイトを生成する戦略
    
    Args:
        converter: EbcdicUtf8Converterインスタンス
        
    Returns:
        変換不可能なEBCDICバイトを生成するHypothesis戦略
    """
    # 変換テーブルに存在しないバイト値を探す
    unmappable_bytes = [
        byte_val for byte_val in range(256)
        if byte_val not in converter.single_byte_converter.ebcdic_to_utf8_map
    ]
    
    if not unmappable_bytes:
        # すべてのバイトがマッピングされている場合、テストをスキップ
        return st.just(None)
    
    return st.sampled_from(unmappable_bytes)


class TestStrictModeProperties:
    """strictモードのプロパティベーステスト"""
    
    def test_property_7_strict_mode_raises_exception_for_unmappable_utf8(self, converter_strict):
        """
        プロパティ7: strictモードでの例外発生（UTF-8→EBCDIC）
        
        **Validates: Requirements 2.7, 5.2**
        
        すべての変換不可能なUTF-8文字に対して、strictモードのConverterは
        必ずUnmappableCharacterError例外を発生させる。
        
        事前条件:
        - 入力文字列に変換不可能な文字が含まれる
        - エラーハンドラーがstrictモードである
        
        事後条件:
        - UnmappableCharacterError例外が発生する
        - 例外には変換不可能な文字の情報が含まれる
        """
        @given(
            valid_prefix=st.lists(valid_utf8_chars(converter_strict), min_size=0, max_size=5).map("".join),
            unmappable_char=unmappable_utf8_chars(),
            valid_suffix=st.lists(valid_utf8_chars(converter_strict), min_size=0, max_size=5).map("".join)
        )
        @settings(max_examples=50)
        def run_test(valid_prefix, unmappable_char, valid_suffix):
            # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
            utf8_string = valid_prefix + unmappable_char + valid_suffix
            
            # strictモードでは必ず例外が発生する
            with pytest.raises(UnmappableCharacterError) as exc_info:
                converter_strict.utf8_to_ebcdic(utf8_string)
            
            # 例外の詳細を検証
            assert exc_info.value.char == unmappable_char, (
                f"例外に含まれる文字が正しくありません: "
                f"期待={unmappable_char}, 実際={exc_info.value.char}"
            )
            assert exc_info.value.direction == "utf8_to_ebcdic"
            assert exc_info.value.position == len(valid_prefix)
        
        run_test()
    
    def test_property_7_strict_mode_raises_exception_for_unmappable_ebcdic(self, converter_strict):
        """
        プロパティ7: strictモードでの例外発生（EBCDIC→UTF-8）
        
        **Validates: Requirements 1.6, 5.2**
        
        すべての変換不可能なEBCDICバイトに対して、strictモードのConverterは
        必ずUnmappableCharacterError例外を発生させる。
        
        事前条件:
        - 入力バイト列に変換不可能なバイトが含まれる
        - エラーハンドラーがstrictモードである
        
        事後条件:
        - UnmappableCharacterError例外が発生する
        - 例外には変換不可能なバイトの情報が含まれる
        """
        @given(st.data())
        @settings(max_examples=50)
        def run_test(data):
            unmappable_byte = data.draw(unmappable_ebcdic_bytes(converter_strict))
            
            # 変換不可能なバイトが存在しない場合はスキップ
            if unmappable_byte is None:
                pytest.skip("すべてのバイトがマッピングされています")
            
            # 変換可能なバイト + 変換不可能なバイト + 変換可能なバイト
            valid_bytes = [0x04]  # スペース
            ebcdic_bytes = bytes(valid_bytes + [unmappable_byte] + valid_bytes)
            
            # strictモードでは必ず例外が発生する
            with pytest.raises(UnmappableCharacterError) as exc_info:
                converter_strict.ebcdic_to_utf8(ebcdic_bytes)
            
            # 例外の詳細を検証
            assert exc_info.value.direction == "ebcdic_to_utf8"
            assert exc_info.value.position == len(valid_bytes)
        
        run_test()


class TestIgnoreModeProperties:
    """ignoreモードのプロパティベーステスト"""
    
    def test_property_8_ignore_mode_skips_unmappable_utf8(self, converter_ignore):
        """
        プロパティ8: ignoreモードでのスキップ（UTF-8→EBCDIC）
        
        **Validates: Requirements 2.8, 5.3**
        
        すべての変換不可能な文字を含むUTF-8文字列に対して、ignoreモードのConverterは
        該当文字をスキップし、変換可能な文字のみを変換する。
        
        事前条件:
        - 入力文字列に変換不可能な文字が含まれる
        - エラーハンドラーがignoreモードである
        
        事後条件:
        - 例外が発生しない
        - 変換不可能な文字がスキップされる
        - 変換可能な文字のみが変換される
        """
        @given(
            valid_prefix=st.lists(valid_utf8_chars(converter_ignore), min_size=1, max_size=5).map("".join),
            unmappable_chars=st.lists(unmappable_utf8_chars(), min_size=1, max_size=3).map("".join),
            valid_suffix=st.lists(valid_utf8_chars(converter_ignore), min_size=1, max_size=5).map("".join)
        )
        @settings(max_examples=50)
        def run_test(valid_prefix, unmappable_chars, valid_suffix):
            # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
            utf8_string = valid_prefix + unmappable_chars + valid_suffix
            
            # ignoreモードでは例外が発生しない
            result = converter_ignore.utf8_to_ebcdic(utf8_string)
            
            # 変換不可能な文字がスキップされ、変換可能な文字のみが変換される
            expected = converter_ignore.utf8_to_ebcdic(valid_prefix + valid_suffix)
            
            assert result == expected, (
                f"ignoreモードでのスキップが正しく動作していません:\n"
                f"入力: '{utf8_string}'\n"
                f"期待: {expected.hex()}\n"
                f"実際: {result.hex()}"
            )
        
        run_test()
    
    def test_property_8_ignore_mode_skips_unmappable_ebcdic(self, converter_ignore):
        """
        プロパティ8: ignoreモードでのスキップ（EBCDIC→UTF-8）
        
        **Validates: Requirements 1.7, 5.3**
        
        すべての変換不可能なバイトを含むEBCDICバイト列に対して、ignoreモードのConverterは
        該当バイトをスキップし、変換可能なバイトのみを変換する。
        
        事前条件:
        - 入力バイト列に変換不可能なバイトが含まれる
        - エラーハンドラーがignoreモードである
        
        事後条件:
        - 例外が発生しない
        - 変換不可能なバイトがスキップされる
        - 変換可能なバイトのみが変換される
        """
        @given(st.data())
        @settings(max_examples=50)
        def run_test(data):
            unmappable_byte = data.draw(unmappable_ebcdic_bytes(converter_ignore))
            
            # 変換不可能なバイトが存在しない場合はスキップ
            if unmappable_byte is None:
                pytest.skip("すべてのバイトがマッピングされています")
            
            # 変換可能なバイト + 変換不可能なバイト + 変換可能なバイト
            valid_bytes = [0x04, 0x04]  # スペース2つ
            ebcdic_bytes = bytes([valid_bytes[0], unmappable_byte, valid_bytes[1]])
            
            # ignoreモードでは例外が発生しない
            result = converter_ignore.ebcdic_to_utf8(ebcdic_bytes)
            
            # 変換不可能なバイトがスキップされ、変換可能なバイトのみが変換される
            expected = converter_ignore.ebcdic_to_utf8(bytes(valid_bytes))
            
            assert result == expected, (
                f"ignoreモードでのスキップが正しく動作していません:\n"
                f"入力: {ebcdic_bytes.hex()}\n"
                f"期待: '{expected}'\n"
                f"実際: '{result}'"
            )
        
        run_test()
    
    def test_property_8_ignore_mode_all_unmappable_returns_empty(self, converter_ignore):
        """
        プロパティ8: ignoreモードですべて変換不可能な場合は空を返す
        
        **Validates: Requirements 2.8, 5.3**
        
        すべての文字が変換不可能な場合、ignoreモードのConverterは
        空の結果を返す。
        
        事前条件:
        - 入力文字列のすべての文字が変換不可能である
        - エラーハンドラーがignoreモードである
        
        事後条件:
        - 例外が発生しない
        - 空の結果が返される
        """
        @given(unmappable_chars=st.lists(unmappable_utf8_chars(), min_size=1, max_size=5).map("".join))
        @settings(max_examples=30)
        def run_test(unmappable_chars):
            # すべて変換不可能な文字
            result = converter_ignore.utf8_to_ebcdic(unmappable_chars)
            
            # 空のバイト列が返される
            assert result == b"", (
                f"すべて変換不可能な文字列で空のバイト列が返されませんでした:\n"
                f"入力: '{unmappable_chars}'\n"
                f"結果: {result.hex()}"
            )
        
        run_test()


class TestReplaceModeProperties:
    """replaceモードのプロパティベーステスト"""
    
    def test_property_9_replace_mode_replaces_unmappable_utf8(self, converter_replace):
        """
        プロパティ9: replaceモードでの置換（UTF-8→EBCDIC）
        
        **Validates: Requirements 2.9, 5.4**
        
        すべての変換不可能な文字を含むUTF-8文字列に対して、replaceモードのConverterは
        該当文字を置換文字に置き換えて変換を継続する。
        
        事前条件:
        - 入力文字列に変換不可能な文字が含まれる
        - エラーハンドラーがreplaceモードである
        
        事後条件:
        - 例外が発生しない
        - 変換不可能な文字が置換文字("?")に置き換えられる
        - 変換可能な文字は正しく変換される
        """
        @given(
            valid_prefix=st.lists(valid_utf8_chars(converter_replace), min_size=1, max_size=5).map("".join),
            unmappable_chars=st.lists(unmappable_utf8_chars(), min_size=1, max_size=3),
            valid_suffix=st.lists(valid_utf8_chars(converter_replace), min_size=1, max_size=5).map("".join)
        )
        @settings(max_examples=50)
        def run_test(valid_prefix, unmappable_chars, valid_suffix):
            # 変換可能な文字 + 変換不可能な文字 + 変換可能な文字
            utf8_string = valid_prefix + "".join(unmappable_chars) + valid_suffix
            
            # replaceモードでは例外が発生しない
            result = converter_replace.utf8_to_ebcdic(utf8_string)
            
            # 変換不可能な文字が"?"に置き換えられる
            replacement_chars = "?" * len(unmappable_chars)
            expected = converter_replace.utf8_to_ebcdic(valid_prefix + replacement_chars + valid_suffix)
            
            assert result == expected, (
                f"replaceモードでの置換が正しく動作していません:\n"
                f"入力: '{utf8_string}'\n"
                f"期待: {expected.hex()}\n"
                f"実際: {result.hex()}"
            )
        
        run_test()
    
    def test_property_9_replace_mode_replaces_unmappable_ebcdic(self, converter_replace):
        """
        プロパティ9: replaceモードでの置換（EBCDIC→UTF-8）
        
        **Validates: Requirements 1.8, 5.4**
        
        すべての変換不可能なバイトを含むEBCDICバイト列に対して、replaceモードのConverterは
        該当バイトを置換文字に置き換えて変換を継続する。
        
        事前条件:
        - 入力バイト列に変換不可能なバイトが含まれる
        - エラーハンドラーがreplaceモードである
        
        事後条件:
        - 例外が発生しない
        - 変換不可能なバイトが置換文字("?")に置き換えられる
        - 変換可能なバイトは正しく変換される
        """
        @given(st.data())
        @settings(max_examples=50)
        def run_test(data):
            unmappable_byte = data.draw(unmappable_ebcdic_bytes(converter_replace))
            
            # 変換不可能なバイトが存在しない場合はスキップ
            if unmappable_byte is None:
                pytest.skip("すべてのバイトがマッピングされています")
            
            # 変換可能なバイト + 変換不可能なバイト + 変換可能なバイト
            valid_bytes = [0x04, 0x04]  # スペース2つ
            ebcdic_bytes = bytes([valid_bytes[0], unmappable_byte, valid_bytes[1]])
            
            # replaceモードでは例外が発生しない
            result = converter_replace.ebcdic_to_utf8(ebcdic_bytes)
            
            # 変換不可能なバイトが"?"に置き換えられる
            expected_space = converter_replace.ebcdic_to_utf8(bytes([0x04]))
            expected = expected_space + "?" + expected_space
            
            assert result == expected, (
                f"replaceモードでの置換が正しく動作していません:\n"
                f"入力: {ebcdic_bytes.hex()}\n"
                f"期待: '{expected}'\n"
                f"実際: '{result}'"
            )
        
        run_test()
    
    def test_property_9_replace_mode_multiple_unmappable(self, converter_replace):
        """
        プロパティ9: replaceモードで複数の変換不可能な文字を置換
        
        **Validates: Requirements 2.9, 5.4**
        
        複数の変換不可能な文字を含む場合、replaceモードのConverterは
        すべての変換不可能な文字を置換文字に置き換える。
        
        事前条件:
        - 入力文字列に複数の変換不可能な文字が含まれる
        - エラーハンドラーがreplaceモードである
        
        事後条件:
        - 例外が発生しない
        - すべての変換不可能な文字が置換文字("?")に置き換えられる
        """
        @given(unmappable_chars=st.lists(unmappable_utf8_chars(), min_size=2, max_size=5))
        @settings(max_examples=30)
        def run_test(unmappable_chars):
            # すべて変換不可能な文字
            utf8_string = "".join(unmappable_chars)
            result = converter_replace.utf8_to_ebcdic(utf8_string)
            
            # すべて"?"に置き換えられる
            replacement_chars = "?" * len(unmappable_chars)
            expected = converter_replace.utf8_to_ebcdic(replacement_chars)
            
            assert result == expected, (
                f"複数の変換不可能な文字の置換が正しく動作していません:\n"
                f"入力: '{utf8_string}'\n"
                f"期待: {expected.hex()}\n"
                f"実際: {result.hex()}"
            )
        
        run_test()


class TestExceptionTypeProperties:
    """例外型の正確性のプロパティベーステスト"""
    
    def test_property_10_unmappable_character_error_type(self, converter_strict):
        """
        プロパティ10: 例外型の正確性（UnmappableCharacterError）
        
        **Validates: Requirements 5.6**
        
        変換不可能な文字が検出された場合、適切な例外型（UnmappableCharacterError）が
        発生する。
        
        事前条件:
        - 入力に変換不可能な文字が含まれる
        - エラーハンドラーがstrictモードである
        
        事後条件:
        - UnmappableCharacterError例外が発生する
        - 例外には適切な情報が含まれる
        """
        @given(unmappable_char=unmappable_utf8_chars())
        @settings(max_examples=30)
        def run_test(unmappable_char):
            # 変換不可能な文字
            utf8_string = unmappable_char
            
            # UnmappableCharacterError例外が発生する
            with pytest.raises(UnmappableCharacterError) as exc_info:
                converter_strict.utf8_to_ebcdic(utf8_string)
            
            # 例外の型を検証
            assert isinstance(exc_info.value, UnmappableCharacterError)
            assert exc_info.value.char == unmappable_char
            assert exc_info.value.direction == "utf8_to_ebcdic"
            assert exc_info.value.position == 0
        
        run_test()
    
    def test_property_10_invalid_shift_code_error_type(self):
        """
        プロパティ10: 例外型の正確性（InvalidShiftCodeError）
        
        **Validates: Requirements 5.6**
        
        シフトコードが不正な場合、適切な例外型（InvalidShiftCodeError）が
        発生する。
        
        事前条件:
        - 入力にシフトコードの不整合が含まれる
        
        事後条件:
        - InvalidShiftCodeError例外が発生する
        """
        converter = EbcdicUtf8Converter()
        
        # シフトインのみでシフトアウトがない
        ebcdic_bytes = bytes([0x0e, 0x64, 0x40])
        
        with pytest.raises(InvalidShiftCodeError):
            converter.ebcdic_to_utf8(ebcdic_bytes)
    
    def test_property_10_invalid_segment_error_type(self):
        """
        プロパティ10: 例外型の正確性（InvalidSegmentError）
        
        **Validates: Requirements 5.6**
        
        2バイト文字セグメントのバイト数が奇数の場合、適切な例外型（InvalidSegmentError）が
        発生する。
        
        事前条件:
        - 2バイト文字セグメントのバイト数が奇数である
        
        事後条件:
        - InvalidSegmentError例外が発生する
        """
        converter = EbcdicUtf8Converter()
        
        # シフトイン + 奇数バイト + シフトアウト
        ebcdic_bytes = bytes([0x0e, 0x64, 0x0f])
        
        with pytest.raises(InvalidSegmentError):
            converter.ebcdic_to_utf8(ebcdic_bytes)
    
    def test_property_10_table_load_error_type(self):
        """
        プロパティ10: 例外型の正確性（TableLoadError）
        
        **Validates: Requirements 5.6**
        
        変換テーブルファイルが存在しない場合、適切な例外型（TableLoadError）が
        発生する。
        
        事前条件:
        - 変換テーブルファイルが存在しない
        
        事後条件:
        - TableLoadError例外が発生する
        """
        with pytest.raises(TableLoadError):
            EbcdicUtf8Converter(
                single_byte_table_path="nonexistent_file.txt",
                double_byte_table_path="Cp930-UTF8.csv"
            )
