"""
DoubleByteConverterクラスのプロパティベーステスト

Hypothesisを使用して、2バイト文字変換の正確性を検証します。
"""

import pytest
from hypothesis import given, strategies as st
from ebcdic_utf8_converter.double_byte_converter import DoubleByteConverter
from ebcdic_utf8_converter.exceptions import UnmappableCharacterError


# テスト用のDoubleByteConverterインスタンスを作成
@pytest.fixture(scope="module")
def converter():
    """テスト用のDoubleByteConverterインスタンス"""
    return DoubleByteConverter("Cp930-UTF8.csv")


# Cp930変換テーブルに存在する文字のみを生成するカスタム戦略
def valid_double_byte_chars(converter: DoubleByteConverter):
    """
    Cp930変換テーブルに存在する2バイト文字のみを生成する戦略
    
    Args:
        converter: DoubleByteConverterインスタンス
        
    Returns:
        有効な2バイト文字を生成するHypothesis戦略
    """
    # UTF-8→EBCDICマッピングに存在する文字のリストを取得
    valid_chars = list(converter.utf8_to_ebcdic_map.keys())
    
    if not valid_chars:
        # マッピングが空の場合は、ダミー文字を返す
        return st.just("あ")
    
    return st.sampled_from(valid_chars)


class TestDoubleByteConverterProperties:
    """DoubleByteConverterのプロパティベーステストスイート"""
    
    def test_utf8_to_ebcdic_to_utf8_roundtrip(self, converter):
        """
        プロパティ2: UTF-8→EBCDIC→UTF-8ラウンドトリップ(2バイト文字)
        
        **Validates: Requirements 2.1, 1.1, 3.8**
        
        すべての変換可能なUTF-8文字に対して、UTF-8→EBCDIC→UTF-8の変換を行うと、
        元の文字と完全に一致する。
        
        事前条件:
        - 入力文字はCp930変換テーブルに存在する
        
        事後条件:
        - ラウンドトリップ後の文字は元の文字と一致する
        """
        @given(st.data())
        def run_test(data):
            # Cp930変換テーブルに存在する文字を生成
            utf8_char = data.draw(valid_double_byte_chars(converter))
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_char)
            
            # EBCDIC→UTF-8変換
            result_char = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # ラウンドトリップの検証
            assert result_char == utf8_char, (
                f"ラウンドトリップ失敗: '{utf8_char}' → 0x{ebcdic_bytes.hex()} → '{result_char}'"
            )
        
        run_test()
    
    def test_utf8_to_ebcdic_to_utf8_roundtrip_string(self, converter):
        """
        プロパティ2(拡張): UTF-8文字列のラウンドトリップ
        
        **Validates: Requirements 2.1, 1.1, 3.8**
        
        すべての変換可能なUTF-8文字列に対して、各文字のUTF-8→EBCDIC→UTF-8変換を
        行うと、元の文字列と完全に一致する。
        
        事前条件:
        - 入力文字列のすべての文字はCp930変換テーブルに存在する
        
        事後条件:
        - ラウンドトリップ後の文字列は元の文字列と一致する
        """
        @given(st.data())
        def run_test(data):
            # Cp930変換テーブルに存在する文字のリストを生成(1〜20文字)
            valid_chars = list(converter.utf8_to_ebcdic_map.keys())
            
            if not valid_chars:
                pytest.skip("変換テーブルが空です")
            
            # 1〜20文字のランダムな文字列を生成
            utf8_string = data.draw(
                st.lists(
                    st.sampled_from(valid_chars),
                    min_size=1,
                    max_size=20
                ).map(lambda chars: "".join(chars))
            )
            
            # 各文字をUTF-8→EBCDIC→UTF-8変換
            result_chars = []
            for char in utf8_string:
                ebcdic_bytes = converter.utf8_to_ebcdic(char)
                result_char = converter.ebcdic_to_utf8(ebcdic_bytes)
                result_chars.append(result_char)
            
            result_string = "".join(result_chars)
            
            # ラウンドトリップの検証
            assert result_string == utf8_string, (
                f"文字列ラウンドトリップ失敗: '{utf8_string}' → '{result_string}'"
            )
        
        run_test()
    
    def test_ebcdic_to_utf8_mapping_consistency(self, converter):
        """
        プロパティ: EBCDIC→UTF-8マッピングの一貫性
        
        **Validates: Requirements 3.8**
        
        すべてのEBCDIC 2バイト列に対して、マッピングが存在する場合は
        一貫した変換結果を返す。
        
        事前条件:
        - 入力はCp930変換テーブルに存在する2バイト列
        
        事後条件:
        - マッピングが存在する場合、常に同じUTF-8文字を返す
        """
        @given(st.data())
        def run_test(data):
            # Cp930変換テーブルに存在する2バイト列を生成
            valid_ebcdic_bytes = list(converter.ebcdic_to_utf8_map.keys())
            
            if not valid_ebcdic_bytes:
                pytest.skip("変換テーブルが空です")
            
            ebcdic_bytes = data.draw(st.sampled_from(valid_ebcdic_bytes))
            
            # EBCDIC→UTF-8変換
            utf8_char = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # 同じバイト列を再度変換しても同じ結果になることを確認
            utf8_char_again = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert utf8_char == utf8_char_again, (
                f"マッピングの一貫性が失われています: 0x{ebcdic_bytes.hex()}"
            )
        
        run_test()
    
    def test_utf8_to_ebcdic_mapping_consistency(self, converter):
        """
        プロパティ: UTF-8→EBCDICマッピングの一貫性
        
        **Validates: Requirements 3.8**
        
        すべてのUTF-8文字に対して、マッピングが存在する場合は
        一貫した変換結果を返す。
        
        事前条件:
        - 入力はCp930変換テーブルに存在する文字
        
        事後条件:
        - マッピングが存在する場合、常に同じEBCDIC 2バイト列を返す
        """
        @given(st.data())
        def run_test(data):
            # Cp930変換テーブルに存在する文字を生成
            utf8_char = data.draw(valid_double_byte_chars(converter))
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_char)
            
            # 同じ文字を再度変換しても同じ結果になることを確認
            ebcdic_bytes_again = converter.utf8_to_ebcdic(utf8_char)
            assert ebcdic_bytes == ebcdic_bytes_again, (
                f"マッピングの一貫性が失われています: '{utf8_char}'"
            )
        
        run_test()
    
    def test_bidirectional_mapping_consistency(self, converter):
        """
        プロパティ: 双方向マッピングの整合性
        
        **Validates: Requirements 3.8**
        
        すべての変換可能な文字に対して、EBCDIC→UTF-8マッピングと
        UTF-8→EBCDICマッピングが相互に逆マッピングである。
        
        事前条件:
        - 入力はCp930変換テーブルに存在する文字
        
        事後条件:
        - UTF-8→EBCDICで得られたバイト列をEBCDIC→UTF-8で変換すると元の文字に戻る
        - EBCDIC→UTF-8で得られた文字をUTF-8→EBCDICで変換すると元のバイト列に戻る
        """
        @given(st.data())
        def run_test(data):
            # Cp930変換テーブルに存在する文字を生成
            utf8_char = data.draw(valid_double_byte_chars(converter))
            
            # UTF-8→EBCDIC→UTF-8
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_char)
            result_char = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result_char == utf8_char, (
                f"双方向マッピングの整合性が失われています: '{utf8_char}' → 0x{ebcdic_bytes.hex()} → '{result_char}'"
            )
            
            # EBCDIC→UTF-8→EBCDIC
            result_bytes = converter.utf8_to_ebcdic(result_char)
            assert result_bytes == ebcdic_bytes, (
                f"双方向マッピングの整合性が失われています: 0x{ebcdic_bytes.hex()} → '{result_char}' → 0x{result_bytes.hex()}"
            )
        
        run_test()
    
    def test_ebcdic_bytes_length_is_two(self, converter):
        """
        プロパティ: EBCDIC 2バイト列の長さ
        
        **Validates: Requirements 2.6**
        
        すべてのUTF-8文字に対して、UTF-8→EBCDIC変換で得られるバイト列の長さは
        常に2バイトである。
        
        事前条件:
        - 入力はCp930変換テーブルに存在する文字
        
        事後条件:
        - 変換結果のバイト列の長さは2である
        """
        @given(st.data())
        def run_test(data):
            # Cp930変換テーブルに存在する文字を生成
            utf8_char = data.draw(valid_double_byte_chars(converter))
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_char)
            
            # バイト列の長さが2であることを確認
            assert len(ebcdic_bytes) == 2, (
                f"2バイト文字の長さが不正です: '{utf8_char}' → 0x{ebcdic_bytes.hex()} (長さ: {len(ebcdic_bytes)})"
            )
        
        run_test()
