"""
EbcdicUtf8Converterクラスの初期化テスト

タスク6.1の検証: __init__()メソッドの実装とサブコンポーネントの統合
"""

import pytest
from ebcdic_utf8_converter import EbcdicUtf8Converter
from ebcdic_utf8_converter.exceptions import TableLoadError


class TestEbcdicUtf8ConverterInit:
    """EbcdicUtf8Converterの初期化テスト"""
    
    def test_init_with_default_parameters(self):
        """デフォルトパラメータでの初期化テスト"""
        converter = EbcdicUtf8Converter()
        
        # サブコンポーネントが正しく初期化されていることを確認
        assert converter.single_byte_converter is not None
        assert converter.double_byte_converter is not None
        assert converter.shift_code_handler is not None
        assert converter.character_detector is not None
        
        # エラーハンドラーが正しく設定されていることを確認
        assert converter.error_handler == "strict"
    
    def test_init_with_custom_error_handler(self):
        """カスタムエラーハンドラーでの初期化テスト"""
        # strictモード
        converter_strict = EbcdicUtf8Converter(error_handler="strict")
        assert converter_strict.error_handler == "strict"
        
        # ignoreモード
        converter_ignore = EbcdicUtf8Converter(error_handler="ignore")
        assert converter_ignore.error_handler == "ignore"
        
        # replaceモード
        converter_replace = EbcdicUtf8Converter(error_handler="replace")
        assert converter_replace.error_handler == "replace"
    
    def test_init_with_invalid_error_handler(self):
        """不正なエラーハンドラーでの初期化テスト"""
        with pytest.raises(ValueError) as exc_info:
            EbcdicUtf8Converter(error_handler="invalid")
        
        assert "error_handlerは" in str(exc_info.value)
        assert "invalid" in str(exc_info.value)
    
    def test_init_with_custom_table_paths(self):
        """カスタムテーブルパスでの初期化テスト"""
        converter = EbcdicUtf8Converter(
            single_byte_table_path="Cp290-utf8.txt",
            double_byte_table_path="Cp930-UTF8.csv"
        )
        
        assert converter.single_byte_converter is not None
        assert converter.double_byte_converter is not None
    
    def test_init_with_nonexistent_single_byte_table(self):
        """存在しない1バイト文字テーブルでの初期化テスト"""
        with pytest.raises(TableLoadError) as exc_info:
            EbcdicUtf8Converter(
                single_byte_table_path="nonexistent.txt",
                double_byte_table_path="Cp930-UTF8.csv"
            )
        
        assert "変換テーブルファイルが見つかりません" in str(exc_info.value)
    
    def test_init_with_nonexistent_double_byte_table(self):
        """存在しない2バイト文字テーブルでの初期化テスト"""
        with pytest.raises(TableLoadError) as exc_info:
            EbcdicUtf8Converter(
                single_byte_table_path="Cp290-utf8.txt",
                double_byte_table_path="nonexistent.csv"
            )
        
        assert "変換テーブルファイルが見つかりません" in str(exc_info.value)
    
    def test_single_byte_converter_integration(self):
        """SingleByteConverterの統合テスト"""
        converter = EbcdicUtf8Converter()
        
        # SingleByteConverterが正しく初期化され、マッピングが読み込まれていることを確認
        assert len(converter.single_byte_converter.ebcdic_to_utf8_map) > 0
        assert len(converter.single_byte_converter.utf8_to_ebcdic_map) > 0
    
    def test_double_byte_converter_integration(self):
        """DoubleByteConverterの統合テスト"""
        converter = EbcdicUtf8Converter()
        
        # DoubleByteConverterが正しく初期化され、マッピングが読み込まれていることを確認
        assert len(converter.double_byte_converter.ebcdic_to_utf8_map) > 0
        assert len(converter.double_byte_converter.utf8_to_ebcdic_map) > 0
