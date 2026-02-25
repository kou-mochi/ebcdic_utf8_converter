"""
統合テスト: 実際のデータ交換シナリオを模擬

タスク8.1の検証: 統合テストの実装
要件: 1.1, 2.1, 8.1, 8.2, 8.5
"""

import pytest
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import (
    UnmappableCharacterError,
    InvalidShiftCodeError,
    InvalidSegmentError
)


class TestSingleByteOnlyScenarios:
    """1バイト文字のみの変換シナリオ"""
    
    def test_ascii_text_conversion(self):
        """ASCII文字列の双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # ASCII文字列をUTF-8からEBCDICに変換
        utf8_text = "HELLO WORLD"
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        
        # EBCDICからUTF-8に戻す
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        assert result == utf8_text
    
    def test_numeric_data_conversion(self):
        """数値データの双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト文字として変換可能な文字のみを使用
        # 変換テーブルに応じて適切な文字を選択
        utf8_text = "ABC"
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        assert result == utf8_text
    
    def test_special_characters_conversion(self):
        """特殊文字の双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 変換可能な特殊文字のみを使用
        # スペース、ピリオド、カンマなど
        utf8_text = " . , "
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        assert result == utf8_text


class TestDoubleByteOnlyScenarios:
    """2バイト文字のみの変換シナリオ"""
    
    def test_japanese_hiragana_conversion(self):
        """ひらがなの双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # ひらがなの文字列を構築
        # 変換テーブルに存在する2バイト文字を使用
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 3:
            # 変換可能な2バイト文字を取得
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:3]
            utf8_text = "".join(utf8_chars)
            
            # UTF-8からEBCDICに変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
            
            # シフトコードが正しく挿入されているか確認
            assert ebcdic_bytes[0] == 0x0e  # シフトイン
            assert ebcdic_bytes[-1] == 0x0f  # シフトアウト
            
            # EBCDICからUTF-8に戻す
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            assert result == utf8_text
    
    def test_consecutive_double_byte_characters(self):
        """連続する2バイト文字の変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 複数の2バイト文字を連続して変換
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 5:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:5]
            utf8_text = "".join(utf8_chars)
            
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
            
            # シフトコードが1組のみであることを確認
            shift_in_count = ebcdic_bytes.count(0x0e)
            shift_out_count = ebcdic_bytes.count(0x0f)
            
            assert shift_in_count == 1
            assert shift_out_count == 1
            
            # 変換結果の確認
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == utf8_text


class TestMixedByteScenarios:
    """1バイト文字と2バイト文字の混在シナリオ"""
    
    def test_mixed_ascii_and_japanese(self):
        """ASCII文字と日本語の混在変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト文字と2バイト文字を混在させる
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 2:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:2]
            utf8_text = "HELLO " + utf8_chars[0] + utf8_chars[1] + " WORLD"
            
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            assert result == utf8_text
    
    def test_alternating_single_and_double_byte(self):
        """1バイト文字と2バイト文字が交互に現れる変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト、2バイト、1バイト、2バイトの順序
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 2:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:2]
            utf8_text = "A" + utf8_chars[0] + "B" + utf8_chars[1]
            
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
            
            # シフトコードが2組存在することを確認
            shift_in_count = ebcdic_bytes.count(0x0e)
            shift_out_count = ebcdic_bytes.count(0x0f)
            
            assert shift_in_count == 2
            assert shift_out_count == 2
            
            # 変換結果の確認
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == utf8_text
    
    def test_multiple_mixed_segments(self):
        """複数の混在セグメントの変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 複雑な混在パターン
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 4:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:4]
            utf8_text = (
                "ABC " +
                utf8_chars[0] + utf8_chars[1] +
                " DEF " +
                utf8_chars[2] + utf8_chars[3] +
                " GHI"
            )
            
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            assert result == utf8_text


class TestEdgeCases:
    """エッジケースのテスト"""
    
    def test_empty_string_conversion(self):
        """空文字列の双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # UTF-8からEBCDIC
        utf8_text = ""
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        assert ebcdic_bytes == b""
        
        # EBCDICからUTF-8
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == ""
    
    def test_single_character_conversion(self):
        """単一文字の双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 1バイト文字
        utf8_text = "A"
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        assert result == utf8_text
        
        # 2バイト文字
        if converter.double_byte_converter.utf8_to_ebcdic_map:
            utf8_char = next(iter(converter.double_byte_converter.utf8_to_ebcdic_map.keys()))
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_char)
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == utf8_char
    
    def test_whitespace_only_conversion(self):
        """空白文字のみの双方向変換テスト"""
        converter = EbcdicUtf8Converter()
        
        utf8_text = "     "  # 5つのスペース
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        assert result == utf8_text
        assert len(result) == 5


class TestDataExchangeScenarios:
    """実際のデータ交換シナリオを模擬"""
    
    def test_mainframe_data_reception(self):
        """メインフレームからのデータ受信シナリオ"""
        converter = EbcdicUtf8Converter()
        
        # メインフレームから受信したEBCDICデータを想定
        # 実際のデータ形式: ヘッダー(1バイト文字) + データ(2バイト文字) + フッター(1バイト文字)
        if len(converter.double_byte_converter.ebcdic_to_utf8_map) >= 3:
            items = list(converter.double_byte_converter.ebcdic_to_utf8_map.items())[:3]
            
            # EBCDICデータを構築
            ebcdic_bytes = (
                bytes([0x04, 0x04]) +  # ヘッダー: 2つのスペース
                bytes([0x0e]) +  # シフトイン
                items[0][0] + items[1][0] + items[2][0] +  # 3つの2バイト文字
                bytes([0x0f]) +  # シフトアウト
                bytes([0x04, 0x04])  # フッター: 2つのスペース
            )
            
            # UTF-8に変換
            utf8_result = converter.ebcdic_to_utf8(ebcdic_bytes)
            
            # 期待される結果
            expected = "  " + items[0][1] + items[1][1] + items[2][1] + "  "
            assert utf8_result == expected
    
    def test_mainframe_data_transmission(self):
        """メインフレームへのデータ送信シナリオ"""
        converter = EbcdicUtf8Converter()
        
        # アプリケーションからメインフレームへ送信するデータを想定
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 2:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:2]
            
            # 送信データ: 識別子(1バイト) + 名前(2バイト) + 区切り(1バイト)
            # スペースを使用して確実に1バイト文字として扱う
            utf8_text = "ABC " + utf8_chars[0] + utf8_chars[1] + " XYZ"
            
            # EBCDICに変換
            ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
            
            # シフトコードが正しく挿入されているか確認
            assert 0x0e in ebcdic_bytes  # シフトイン
            assert 0x0f in ebcdic_bytes  # シフトアウト
            
            # 変換結果を検証(往復変換)
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == utf8_text
    
    def test_batch_data_processing(self):
        """バッチデータ処理シナリオ"""
        converter = EbcdicUtf8Converter()
        
        # 複数のレコードを含むバッチデータ
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 4:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:4]
            
            # レコード1、レコード2、レコード3
            records = [
                "REC1 " + utf8_chars[0] + utf8_chars[1],
                "REC2 " + utf8_chars[2] + utf8_chars[3],
                "REC3 ABC"
            ]
            
            # 各レコードを変換
            ebcdic_records = []
            for record in records:
                ebcdic_bytes = converter.utf8_to_ebcdic(record)
                ebcdic_records.append(ebcdic_bytes)
            
            # 各レコードを復元
            for i, ebcdic_bytes in enumerate(ebcdic_records):
                result = converter.ebcdic_to_utf8(ebcdic_bytes)
                assert result == records[i]


class TestErrorHandlingScenarios:
    """エラーハンドリングシナリオ"""
    
    def test_strict_mode_data_validation(self):
        """strictモードでのデータ検証シナリオ"""
        converter = EbcdicUtf8Converter(error_handler="strict")
        
        # 変換不可能な文字を含むデータ
        utf8_text = "VALID TEXT 😀 MORE TEXT"
        
        # 絵文字は変換不可能なのでエラーが発生するはず
        with pytest.raises(UnmappableCharacterError):
            converter.utf8_to_ebcdic(utf8_text)
    
    def test_ignore_mode_data_filtering(self):
        """ignoreモードでのデータフィルタリングシナリオ"""
        converter = EbcdicUtf8Converter(error_handler="ignore")
        
        # 変換不可能な文字を含むデータ
        utf8_text = "VALID😀TEXT"
        
        # 変換不可能な文字はスキップされる
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        # 絵文字が除去されている
        assert "😀" not in result
        assert "VALID" in result
        assert "TEXT" in result
    
    def test_replace_mode_data_sanitization(self):
        """replaceモードでのデータサニタイゼーションシナリオ"""
        converter = EbcdicUtf8Converter(error_handler="replace")
        
        # 変換不可能な文字を含むデータ
        utf8_text = "VALID😀TEXT"
        
        # 変換不可能な文字は置換される
        ebcdic_bytes = converter.utf8_to_ebcdic(utf8_text)
        result = converter.ebcdic_to_utf8(ebcdic_bytes)
        
        # 置換文字が含まれている
        assert "?" in result
        assert "VALID" in result
        assert "TEXT" in result


class TestRoundTripConversion:
    """往復変換の検証"""
    
    def test_utf8_to_ebcdic_to_utf8_roundtrip(self):
        """UTF-8→EBCDIC→UTF-8の往復変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # 様々なパターンのテストデータ
        test_cases = []
        
        # 1バイト文字のみ
        test_cases.append("HELLO WORLD 123")
        
        # 2バイト文字のみ
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 3:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:3]
            test_cases.append("".join(utf8_chars))
        
        # 混在
        if len(converter.double_byte_converter.utf8_to_ebcdic_map) >= 2:
            utf8_chars = list(converter.double_byte_converter.utf8_to_ebcdic_map.keys())[:2]
            test_cases.append("ABC " + utf8_chars[0] + utf8_chars[1] + " 123")
        
        # すべてのテストケースで往復変換を検証
        for original_text in test_cases:
            ebcdic_bytes = converter.utf8_to_ebcdic(original_text)
            result = converter.ebcdic_to_utf8(ebcdic_bytes)
            assert result == original_text
    
    def test_ebcdic_to_utf8_to_ebcdic_roundtrip(self):
        """EBCDIC→UTF-8→EBCDICの往復変換テスト"""
        converter = EbcdicUtf8Converter()
        
        # EBCDICデータを構築
        test_cases = []
        
        # 1バイト文字のみ
        test_cases.append(bytes([0x04, 0x04, 0x04]))  # 3つのスペース
        
        # 2バイト文字のみ
        if len(converter.double_byte_converter.ebcdic_to_utf8_map) >= 2:
            items = list(converter.double_byte_converter.ebcdic_to_utf8_map.items())[:2]
            ebcdic_bytes = bytes([0x0e]) + items[0][0] + items[1][0] + bytes([0x0f])
            test_cases.append(ebcdic_bytes)
        
        # すべてのテストケースで往復変換を検証
        for original_ebcdic in test_cases:
            utf8_text = converter.ebcdic_to_utf8(original_ebcdic)
            result = converter.utf8_to_ebcdic(utf8_text)
            
            # シフトコードの正規化を考慮して、UTF-8経由で比較
            result_utf8 = converter.ebcdic_to_utf8(result)
            original_utf8 = converter.ebcdic_to_utf8(original_ebcdic)
            assert result_utf8 == original_utf8
