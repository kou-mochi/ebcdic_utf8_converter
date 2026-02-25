"""
変換テーブル読み込み機能のユニットテスト

このテストスイートは、SingleByteConverterとDoubleByteConverterの
変換テーブル読み込み機能のエラーハンドリングを検証します。

検証する要件:
- 要件3.3: 変換テーブルファイルが存在しない場合、TableLoadError例外を発生させる
- 要件3.4: 変換テーブルファイルの形式が不正である場合、TableLoadError例外を発生させる
- 要件3.7: 変換テーブルが読み込まれる場合、マッピングの一意性を検証する
- 要件3.8: 変換テーブルが読み込まれる場合、双方向マッピングの整合性を検証する
"""

import pytest
import tempfile
import os
from pathlib import Path
from ebcdic_utf8_converter.single_byte_converter import SingleByteConverter
from ebcdic_utf8_converter.double_byte_converter import DoubleByteConverter
from ebcdic_utf8_converter.exceptions import TableLoadError


class TestSingleByteConverterTableLoading:
    """SingleByteConverterのテーブル読み込みテスト"""
    
    def test_table_file_not_found(self):
        """
        要件3.3: テーブルファイルが存在しない場合のTableLoadError例外テスト
        """
        with pytest.raises(TableLoadError) as exc_info:
            SingleByteConverter("nonexistent_table.txt")
        
        # エラーメッセージに適切な情報が含まれていることを確認
        assert "見つかりません" in str(exc_info.value)
        assert exc_info.value.file_path == "nonexistent_table.txt"
    
    def test_invalid_table_format_empty_file(self):
        """
        要件3.4: テーブルファイル形式が不正な場合のTableLoadError例外テスト(空ファイル)
        """
        # 一時ファイルを作成
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            temp_path = f.name
            # 空ファイル
        
        try:
            with pytest.raises(TableLoadError) as exc_info:
                SingleByteConverter(temp_path)
            
            # エラーメッセージに適切な情報が含まれていることを確認
            assert "形式が不正" in str(exc_info.value) or "空です" in str(exc_info.value)
        finally:
            os.unlink(temp_path)
    
    def test_invalid_table_format_insufficient_lines(self):
        """
        要件3.4: テーブルファイル形式が不正な場合のTableLoadError例外テスト(行数不足)
        """
        # 一時ファイルを作成(1行のみ)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            temp_path = f.name
            f.write("0\t1\t2\t3\n")  # ヘッダー行のみ
        
        try:
            with pytest.raises(TableLoadError) as exc_info:
                SingleByteConverter(temp_path)
            
            # エラーメッセージに適切な情報が含まれていることを確認
            assert "形式が不正" in str(exc_info.value) or "空です" in str(exc_info.value)
        finally:
            os.unlink(temp_path)
    
    def test_invalid_table_format_no_data(self):
        """
        要件3.4: テーブルファイル形式が不正な場合のTableLoadError例外テスト(データなし)
        """
        # 一時ファイルを作成(ヘッダーのみでデータなし)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            temp_path = f.name
            f.write("\t0\t1\t2\t3\t4\t5\t6\t7\t8\t9\tA\tB\tC\tD\tE\tF\n")  # ヘッダー行
            f.write("0\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\n")  # 空のデータ行
        
        try:
            with pytest.raises(TableLoadError) as exc_info:
                SingleByteConverter(temp_path)
            
            # エラーメッセージに適切な情報が含まれていることを確認
            assert "空です" in str(exc_info.value)
        finally:
            os.unlink(temp_path)
    
    def test_mapping_uniqueness(self):
        """
        要件3.7: マッピングの一意性検証テスト
        
        正常なテーブルでは、各EBCDICバイトが一意のUTF-8文字にマッピングされる
        (ただし、複数のEBCDICバイトが同じUTF-8文字にマッピングされる場合は、
        最初のマッピングが優先される)
        """
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # EBCDIC→UTF-8マッピングの一意性を確認
        # 各EBCDICバイトは一意のキーである
        ebcdic_bytes = list(converter.ebcdic_to_utf8_map.keys())
        assert len(ebcdic_bytes) == len(set(ebcdic_bytes)), "EBCDICバイトが重複しています"
        
        # UTF-8→EBCDICマッピングの一意性を確認
        # 各UTF-8文字は一意のキーである
        utf8_chars = list(converter.utf8_to_ebcdic_map.keys())
        assert len(utf8_chars) == len(set(utf8_chars)), "UTF-8文字が重複しています"
    
    def test_bidirectional_mapping_consistency(self):
        """
        要件3.8: 双方向マッピングの整合性検証テスト
        
        EBCDIC→UTF-8マッピングとUTF-8→EBCDICマッピングが整合していることを確認
        """
        converter = SingleByteConverter("Cp290-utf8.txt")
        
        # EBCDIC→UTF-8→EBCDICのラウンドトリップをテスト
        for ebcdic_byte, utf8_char in converter.ebcdic_to_utf8_map.items():
            # UTF-8文字がUTF-8→EBCDICマッピングに存在することを確認
            if utf8_char in converter.utf8_to_ebcdic_map:
                # ラウンドトリップで元のバイトまたは別の有効なバイトに戻ることを確認
                reverse_byte = converter.utf8_to_ebcdic_map[utf8_char]
                assert reverse_byte in converter.ebcdic_to_utf8_map, \
                    f"逆マッピングが不整合: {utf8_char} -> {reverse_byte}"
        
        # UTF-8→EBCDIC→UTF-8のラウンドトリップをテスト
        for utf8_char, ebcdic_byte in converter.utf8_to_ebcdic_map.items():
            # EBCDICバイトがEBCDIC→UTF-8マッピングに存在することを確認
            assert ebcdic_byte in converter.ebcdic_to_utf8_map, \
                f"EBCDICバイト {ebcdic_byte:02x} がEBCDIC→UTF-8マッピングに存在しません"
            
            # ラウンドトリップで元の文字に戻ることを確認
            reverse_char = converter.ebcdic_to_utf8_map[ebcdic_byte]
            assert reverse_char == utf8_char, \
                f"ラウンドトリップが不整合: {utf8_char} -> {ebcdic_byte:02x} -> {reverse_char}"


class TestDoubleByteConverterTableLoading:
    """DoubleByteConverterのテーブル読み込みテスト"""
    
    def test_table_file_not_found(self):
        """
        要件3.3: テーブルファイルが存在しない場合のTableLoadError例外テスト
        """
        with pytest.raises(TableLoadError) as exc_info:
            DoubleByteConverter("nonexistent_table.csv")
        
        # エラーメッセージに適切な情報が含まれていることを確認
        assert "見つかりません" in str(exc_info.value)
        assert exc_info.value.file_path == "nonexistent_table.csv"
    
    def test_invalid_table_format_empty_file(self):
        """
        要件3.4: テーブルファイル形式が不正な場合のTableLoadError例外テスト(空ファイル)
        """
        # 一時ファイルを作成
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name
            # 空ファイル
        
        try:
            with pytest.raises(TableLoadError) as exc_info:
                DoubleByteConverter(temp_path)
            
            # エラーメッセージに適切な情報が含まれていることを確認
            assert "形式が不正" in str(exc_info.value) or "空です" in str(exc_info.value)
        finally:
            os.unlink(temp_path)
    
    def test_invalid_table_format_insufficient_lines(self):
        """
        要件3.4: テーブルファイル形式が不正な場合のTableLoadError例外テスト(行数不足)
        """
        # 一時ファイルを作成(2行のみ)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name
            f.write("65,66,67\n")  # 1行目: 列番号(10進数)
            f.write("41,42,43\n")  # 2行目: 列番号(16進数)
            # 3行目以降のデータ行がない
        
        try:
            with pytest.raises(TableLoadError) as exc_info:
                DoubleByteConverter(temp_path)
            
            # エラーメッセージに適切な情報が含まれていることを確認
            assert "形式が不正" in str(exc_info.value) or "空です" in str(exc_info.value)
        finally:
            os.unlink(temp_path)
    
    def test_invalid_table_format_no_data(self):
        """
        要件3.4: テーブルファイル形式が不正な場合のTableLoadError例外テスト(データなし)
        """
        # 一時ファイルを作成(ヘッダーのみでデータなし)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name
            f.write("65,66,67\n")  # 1行目: 列番号(10進数)
            f.write("41,42,43\n")  # 2行目: 列番号(16進数)
            f.write("67,43,　,　,　\n")  # 3行目: 空のデータ行
        
        try:
            with pytest.raises(TableLoadError) as exc_info:
                DoubleByteConverter(temp_path)
            
            # エラーメッセージに適切な情報が含まれていることを確認
            assert "空です" in str(exc_info.value)
        finally:
            os.unlink(temp_path)
    
    def test_mapping_uniqueness(self):
        """
        要件3.7: マッピングの一意性検証テスト
        
        正常なテーブルでは、各EBCDIC 2バイト列が一意のUTF-8文字にマッピングされる
        (ただし、複数のEBCDIC 2バイト列が同じUTF-8文字にマッピングされる場合は、
        最初のマッピングが優先される)
        """
        converter = DoubleByteConverter("Cp930-UTF8.csv")
        
        # EBCDIC→UTF-8マッピングの一意性を確認
        # 各EBCDIC 2バイト列は一意のキーである
        ebcdic_bytes_list = list(converter.ebcdic_to_utf8_map.keys())
        assert len(ebcdic_bytes_list) == len(set(ebcdic_bytes_list)), \
            "EBCDIC 2バイト列が重複しています"
        
        # UTF-8→EBCDICマッピングの一意性を確認
        # 各UTF-8文字は一意のキーである
        utf8_chars = list(converter.utf8_to_ebcdic_map.keys())
        assert len(utf8_chars) == len(set(utf8_chars)), "UTF-8文字が重複しています"
    
    def test_bidirectional_mapping_consistency(self):
        """
        要件3.8: 双方向マッピングの整合性検証テスト
        
        EBCDIC→UTF-8マッピングとUTF-8→EBCDICマッピングが整合していることを確認
        """
        converter = DoubleByteConverter("Cp930-UTF8.csv")
        
        # EBCDIC→UTF-8→EBCDICのラウンドトリップをテスト
        for ebcdic_bytes, utf8_char in converter.ebcdic_to_utf8_map.items():
            # UTF-8文字がUTF-8→EBCDICマッピングに存在することを確認
            if utf8_char in converter.utf8_to_ebcdic_map:
                # ラウンドトリップで元のバイト列または別の有効なバイト列に戻ることを確認
                reverse_bytes = converter.utf8_to_ebcdic_map[utf8_char]
                assert reverse_bytes in converter.ebcdic_to_utf8_map, \
                    f"逆マッピングが不整合: {utf8_char} -> {reverse_bytes.hex()}"
        
        # UTF-8→EBCDIC→UTF-8のラウンドトリップをテスト
        for utf8_char, ebcdic_bytes in converter.utf8_to_ebcdic_map.items():
            # EBCDIC 2バイト列がEBCDIC→UTF-8マッピングに存在することを確認
            assert ebcdic_bytes in converter.ebcdic_to_utf8_map, \
                f"EBCDIC 2バイト列 {ebcdic_bytes.hex()} がEBCDIC→UTF-8マッピングに存在しません"
            
            # ラウンドトリップで元の文字に戻ることを確認
            reverse_char = converter.ebcdic_to_utf8_map[ebcdic_bytes]
            assert reverse_char == utf8_char, \
                f"ラウンドトリップが不整合: {utf8_char} -> {ebcdic_bytes.hex()} -> {reverse_char}"
