"""
EbcdicUtf8Converterクラスのプロパティベーステスト

Hypothesisを使用して、EBCDIC-UTF8変換の正確性を検証します。
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import UnmappableCharacterError


# テスト用のEbcdicUtf8Converterインスタンスを作成
@pytest.fixture(scope="module")
def converter():
    """テスト用のEbcdicUtf8Converterインスタンス"""
    return EbcdicUtf8Converter()


def valid_utf8_chars(converter: EbcdicUtf8Converter):
    """
    変換可能なUTF-8文字のみを生成する戦略
    
    Args:
        converter: EbcdicUtf8Converterインスタンス
        
    Returns:
        有効なUTF-8文字を生成するHypothesis戦略
    """
    # 1バイト文字と2バイト文字の両方を含む
    single_byte_chars = list(converter.single_byte_converter.utf8_to_ebcdic_map.keys())
    double_byte_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())
    
    all_valid_chars = single_byte_chars + double_byte_chars
    
    if not all_valid_chars:
        return st.just(" ")
    
    return st.sampled_from(all_valid_chars)


def valid_ebcdic_bytes(converter: EbcdicUtf8Converter):
    """
    変換可能なEBCDICバイト列を生成する戦略
    
    Args:
        converter: EbcdicUtf8Converterインスタンス
        
    Returns:
        有効なEBCDICバイト列を生成するHypothesis戦略
    """
    # 1バイト文字のEBCDICバイト（シフトコードを除外）
    single_byte_values = [
        b for b in converter.single_byte_converter.ebcdic_to_utf8_map.keys()
        if b not in (0x0e, 0x0f)  # シフトコードを除外
    ]
    
    # 2バイト文字のEBCDICバイト列
    double_byte_values = list(converter.double_byte_converter.ebcdic_to_utf8_map.keys())
    
    if not single_byte_values:
        single_byte_values = [0x40]  # デフォルト値
    
    if not double_byte_values:
        double_byte_values = [b'\x64\x40']  # デフォルト値
    
    # 1バイト文字セグメント生成戦略
    single_byte_segment = st.lists(
        st.sampled_from(single_byte_values),
        min_size=1,
        max_size=10
    ).map(lambda lst: bytes(lst))
    
    # 2バイト文字セグメント生成戦略（シフトコード付き）
    double_byte_segment = st.lists(
        st.sampled_from(double_byte_values),
        min_size=1,
        max_size=5
    ).map(lambda lst: b'\x0e' + b''.join(lst) + b'\x0f')
    
    # 1バイト文字のみ、2バイト文字のみ、または混在
    return st.one_of(
        single_byte_segment,
        double_byte_segment,
        st.lists(
            st.one_of(single_byte_segment, double_byte_segment),
            min_size=1,
            max_size=5
        ).map(lambda lst: b''.join(lst))
    )


class TestEbcdicUtf8ConverterProperties:
    """EbcdicUtf8Converterのプロパティベーステストスイート"""
    
    def test_utf8_to_ebcdic_to_utf8_roundtrip(self, converter):
        """
        プロパティ2: UTF-8→EBCDIC→UTF-8ラウンドトリップ
        
        **Validates: Requirements 2.1, 1.1**
        
        すべての変換可能なUTF-8文字列に対して、UTF-8→EBCDIC→UTF-8の変換を行うと、
        元の文字列と完全に一致する。
        
        事前条件:
        - 入力文字列のすべての文字は変換テーブルに存在する
        
        事後条件:
        - ラウンドトリップ後の文字列は元の文字列と一致する
        """
        @given(st.data())
        @settings(max_examples=100)
        def run_test(data):
            # 変換可能な文字のリストを生成（1〜20文字）
            # シフトコードを除外した1バイト文字のリスト
            single_byte_chars = [
                char for char, ebcdic_byte in converter.single_byte_converter.utf8_to_ebcdic_map.items()
                if ebcdic_byte not in (0x0e, 0x0f)  # シフトコードを除外
            ]
            double_byte_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())
            all_valid_chars = single_byte_chars + double_byte_chars
            
            if not all_valid_chars:
                pytest.skip("変換テーブルが空です")
            
            # ランダムな文字列を生成
            utf8_string = data.draw(
                st.lists(
                    st.sampled_from(all_valid_chars),
                    min_size=1,
                    max_size=20
                ).map(lambda chars: "".join(chars))
            )
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_string)
            
            # EBCDIC→UTF-8変換
            result_string = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # ラウンドトリップの検証
            assert result_string == utf8_string, (
                f"UTF-8→EBCDIC→UTF-8ラウンドトリップ失敗:\n"
                f"元の文字列: '{utf8_string}'\n"
                f"EBCDICバイト列: {ebcdic_bytes.hex()}\n"
                f"結果の文字列: '{result_string}'"
            )
        
        run_test()
    
    def test_ebcdic_to_utf8_to_ebcdic_roundtrip(self, converter):
        """
        プロパティ1: EBCDIC→UTF-8→EBCDICラウンドトリップ
        
        **Validates: Requirements 1.1, 1.2, 2.1**
        
        すべての有効なEBCDICバイト列に対して、EBCDIC→UTF-8→EBCDICの変換を行うと、
        シフトコードの正規化を除いて元のバイト列と等価になる。
        
        注: シフトコードの正規化とは、連続する2バイト文字が1組のシフトコードで
        囲まれることを意味します。そのため、元のEBCDICバイト列と完全に一致しない
        場合がありますが、文字情報は保持されます。
        
        事前条件:
        - 入力はシフトコードを含む有効なEBCDICバイト列
        - すべてのバイトは変換テーブルに存在する
        
        事後条件:
        - ラウンドトリップ後のバイト列を再度UTF-8に変換すると、
          中間のUTF-8文字列と一致する
        """
        @given(st.data())
        @settings(max_examples=100)
        def run_test(data):
            # 変換可能なEBCDICバイト列を生成
            ebcdic_bytes = data.draw(valid_ebcdic_bytes(converter))
            
            # EBCDIC→UTF-8変換
            utf8_string = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # UTF-8→EBCDIC変換
            result_bytes = converter.utf8_to_ebcdic(utf8_string)
            
            # ラウンドトリップの検証
            # 元のEBCDICバイト列と結果が完全に一致しない場合があるため、
            # 再度UTF-8に変換して文字情報が保持されていることを確認
            result_utf8_string = converter.ebcdic_to_utf8(result_bytes)
            
            assert result_utf8_string == utf8_string, (
                f"EBCDIC→UTF-8→EBCDICラウンドトリップ失敗:\n"
                f"元のEBCDICバイト列: {ebcdic_bytes.hex()}\n"
                f"UTF-8文字列: '{utf8_string}'\n"
                f"結果のEBCDICバイト列: {result_bytes.hex()}\n"
                f"結果のUTF-8文字列: '{result_utf8_string}'"
            )
        
        run_test()
    
    def test_mixed_single_and_double_byte_roundtrip(self, converter):
        """
        プロパティ: 1バイト文字と2バイト文字の混在ラウンドトリップ
        
        **Validates: Requirements 1.1, 1.2, 2.1**
        
        1バイト文字と2バイト文字が混在するUTF-8文字列に対して、
        UTF-8→EBCDIC→UTF-8の変換を行うと、元の文字列と完全に一致する。
        
        事前条件:
        - 入力文字列は1バイト文字と2バイト文字の両方を含む
        
        事後条件:
        - ラウンドトリップ後の文字列は元の文字列と一致する
        - EBCDICバイト列には適切なシフトコードが挿入されている
        """
        @given(st.data())
        @settings(max_examples=50)
        def run_test(data):
            # シフトコードを除外した1バイト文字のリスト
            single_byte_chars = [
                char for char, ebcdic_byte in converter.single_byte_converter.utf8_to_ebcdic_map.items()
                if ebcdic_byte not in (0x0e, 0x0f)  # シフトコードを除外
            ]
            double_byte_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())
            
            if not single_byte_chars or not double_byte_chars:
                pytest.skip("1バイト文字または2バイト文字の変換テーブルが空です")
            
            # 1バイト文字と2バイト文字を交互に含む文字列を生成
            parts = []
            for _ in range(data.draw(st.integers(min_value=2, max_value=5))):
                # 1バイト文字セグメント
                parts.append(data.draw(st.sampled_from(single_byte_chars)))
                # 2バイト文字セグメント
                parts.append(data.draw(st.sampled_from(double_byte_chars)))
            
            utf8_string = "".join(parts)
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_string)
            
            # シフトコードが含まれていることを確認
            assert 0x0e in ebcdic_bytes, "シフトイン(0x0e)が含まれていません"
            assert 0x0f in ebcdic_bytes, "シフトアウト(0x0f)が含まれていません"
            
            # EBCDIC→UTF-8変換
            result_string = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # ラウンドトリップの検証
            assert result_string == utf8_string, (
                f"混在文字列のラウンドトリップ失敗:\n"
                f"元の文字列: '{utf8_string}'\n"
                f"EBCDICバイト列: {ebcdic_bytes.hex()}\n"
                f"結果の文字列: '{result_string}'"
            )
        
        run_test()
    
    def test_empty_string_roundtrip(self, converter):
        """
        エッジケース: 空文字列のラウンドトリップ
        
        **Validates: Requirements 2.1, 1.1**
        
        空文字列に対して、UTF-8→EBCDIC→UTF-8の変換を行うと、
        空文字列が返される。
        """
        utf8_string = ""
        
        # UTF-8→EBCDIC変換
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_string)
        
        # 空のバイト列が返されることを確認
        assert ebcdic_bytes == b"", f"空文字列の変換結果が空ではありません: {ebcdic_bytes.hex()}"
        
        # EBCDIC→UTF-8変換
        result_string = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        # 空文字列が返されることを確認
        assert result_string == "", f"空バイト列の変換結果が空ではありません: '{result_string}'"
    
    def test_single_byte_only_roundtrip(self, converter):
        """
        プロパティ: 1バイト文字のみのラウンドトリップ
        
        **Validates: Requirements 1.1, 2.1**
        
        1バイト文字のみのUTF-8文字列に対して、UTF-8→EBCDIC→UTF-8の変換を行うと、
        元の文字列と完全に一致する。
        
        事前条件:
        - 入力文字列は1バイト文字のみを含む
        
        事後条件:
        - ラウンドトリップ後の文字列は元の文字列と一致する
        - EBCDICバイト列にシフトコードが含まれない
        """
        @given(st.data())
        @settings(max_examples=50)
        def run_test(data):
            # シフトコードを除外した1バイト文字のリスト
            single_byte_chars = [
                char for char, ebcdic_byte in converter.single_byte_converter.utf8_to_ebcdic_map.items()
                if ebcdic_byte not in (0x0e, 0x0f)  # シフトコードを除外
            ]
            
            if not single_byte_chars:
                pytest.skip("1バイト文字の変換テーブルが空です")
            
            # 1バイト文字のみの文字列を生成
            utf8_string = data.draw(
                st.lists(
                    st.sampled_from(single_byte_chars),
                    min_size=1,
                    max_size=20
                ).map(lambda chars: "".join(chars))
            )
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_string)
            
            # シフトコードが含まれていないことを確認
            assert 0x0e not in ebcdic_bytes, "1バイト文字のみの文字列にシフトイン(0x0e)が含まれています"
            assert 0x0f not in ebcdic_bytes, "1バイト文字のみの文字列にシフトアウト(0x0f)が含まれています"
            
            # EBCDIC→UTF-8変換
            result_string = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # ラウンドトリップの検証
            assert result_string == utf8_string, (
                f"1バイト文字のみのラウンドトリップ失敗:\n"
                f"元の文字列: '{utf8_string}'\n"
                f"EBCDICバイト列: {ebcdic_bytes.hex()}\n"
                f"結果の文字列: '{result_string}'"
            )
        
        run_test()
    
    def test_double_byte_only_roundtrip(self, converter):
        """
        プロパティ: 2バイト文字のみのラウンドトリップ
        
        **Validates: Requirements 1.2, 2.1**
        
        2バイト文字のみのUTF-8文字列に対して、UTF-8→EBCDIC→UTF-8の変換を行うと、
        元の文字列と完全に一致する。
        
        事前条件:
        - 入力文字列は2バイト文字のみを含む
        
        事後条件:
        - ラウンドトリップ後の文字列は元の文字列と一致する
        - EBCDICバイト列にシフトコードが含まれる
        """
        @given(st.data())
        @settings(max_examples=50)
        def run_test(data):
            double_byte_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())
            
            if not double_byte_chars:
                pytest.skip("2バイト文字の変換テーブルが空です")
            
            # 2バイト文字のみの文字列を生成
            utf8_string = data.draw(
                st.lists(
                    st.sampled_from(double_byte_chars),
                    min_size=1,
                    max_size=10
                ).map(lambda chars: "".join(chars))
            )
            
            # UTF-8→EBCDIC変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_string)
            
            # シフトコードが含まれていることを確認
            assert 0x0e in ebcdic_bytes, "2バイト文字のみの文字列にシフトイン(0x0e)が含まれていません"
            assert 0x0f in ebcdic_bytes, "2バイト文字のみの文字列にシフトアウト(0x0f)が含まれていません"
            
            # EBCDIC→UTF-8変換
            result_string = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # ラウンドトリップの検証
            assert result_string == utf8_string, (
                f"2バイト文字のみのラウンドトリップ失敗:\n"
                f"元の文字列: '{utf8_string}'\n"
                f"EBCDICバイト列: {ebcdic_bytes.hex()}\n"
                f"結果の文字列: '{result_string}'"
            )
        
        run_test()
